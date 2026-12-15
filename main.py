"""JejakData — aplikasi Android (Kivy) v0.1.0.

Cek jejak data DIRI SENDIRI: email, nomor HP, username, plus panduan
SLIK OJK / lapor penyalahgunaan data. Bukan database pinjol, bukan
data bocoran, bukan data orang lain.

Pelajaran Kivy yang dipatuhi di sini:
- background_down adalah StringProperty (jalur gambar): isi "" saja,
  jangan tuple warna (crash v0.1.1 Sosmed Scanner).
- Tombol memakai background_normal="".
- State tidak pernah disimpan di self.x / self.y / self.center
  (properti Widget).
- Tanpa emoji/glyph eksotis: font HP kelas bawah menampilkannya
  sebagai kotak kosong.
"""

import threading
import webbrowser

from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

from engine import GUIDE, check_email, check_phone, check_username

TEAL = (0.0, 0.55, 0.50, 1)
GREEN = (0.13, 0.47, 0.24, 1)
ROW_GREY = (0.17, 0.17, 0.19, 1)
ROW_RED = (0.48, 0.16, 0.12, 1)
TEXT_WHITE = (1, 1, 1, 1)
TEXT_DIM = (0.72, 0.72, 0.76, 1)

LEVEL_MARK = {"ok": "[OK]", "warn": "[!]", "bad": "[X]", "info": "[-]"}

LINKS = [
    ("Buka SLIK OJK (idebku.ojk.go.id)", "https://idebku.ojk.go.id/"),
    ("Buka aduankonten.id (Kominfo)", "https://aduankonten.id/"),
]


def _btn(text, color=TEAL, height="52dp"):
    return Button(
        text=text, font_size="17sp", bold=True, color=TEXT_WHITE,
        background_normal="", background_down="", background_color=color,
        size_hint_y=None, height=height,
    )


def _result_label():
    label = Label(text="", font_size="16sp", color=TEXT_WHITE,
                  size_hint_y=None, halign="left", valign="top")
    label.bind(
        width=lambda _i, w: setattr(label, "text_size", (w - 16, None)),
        texture_size=lambda _i, s: setattr(label, "height", s[1] + 16),
    )
    return label


def _scroll(label):
    panel = BoxLayout(orientation="vertical", padding=8, size_hint_y=None)
    panel.bind(minimum_height=panel.setter("height"))
    panel.add_widget(label)
    scroll = ScrollView()
    scroll.add_widget(panel)
    return scroll


def format_report(report):
    lines = [f"{report.target}", f"Skor: {report.score}/100", ""]
    for finding in report.findings:
        lines.append(f"{LEVEL_MARK.get(finding.level, '[-]')} {finding.message}")
    if report.advice:
        lines += ["", report.advice]
    return "\n".join(lines)


class JejakDataApp(App):
    title = "JejakData"

    def build(self):
        self.current_tab = "email"
        root = BoxLayout(orientation="vertical", padding=16, spacing=10)
        root.add_widget(Label(text="JejakData", font_size="26sp", bold=True,
                              color=TEXT_WHITE, size_hint_y=None, height="42dp"))
        root.add_widget(Label(
            text="Cek jejak data milikmu sendiri + panduan SLIK OJK",
            font_size="14sp", color=TEXT_DIM, size_hint_y=None, height="24dp"))

        nav = BoxLayout(orientation="horizontal", spacing=6,
                        size_hint_y=None, height="48dp")
        self.nav_buttons = {}
        for key, text in [("email", "Email"), ("hp", "Nomor HP"),
                          ("username", "Username"), ("panduan", "Panduan")]:
            button = _btn(text, ROW_GREY, "48dp")
            button.bind(on_release=lambda _b, k=key: self._show_tab(k))
            self.nav_buttons[key] = button
            nav.add_widget(button)
        root.add_widget(nav)

        self.screens = {}
        self.screens["email"] = self._check_screen(
            "Masukkan email milikmu", self._on_check_email)
        self.screens["hp"] = self._check_screen(
            "Masukkan nomor HP milikmu (08...)", self._on_check_hp)
        self.screens["username"] = self._check_screen(
            "Masukkan username milikmu", self._on_check_username)
        self.screens["panduan"] = self._guide_screen()

        self.screen_holder = BoxLayout(orientation="vertical")
        root.add_widget(self.screen_holder)
        root.add_widget(Label(
            text="Hanya untuk data sendiri. Bukan database pinjol/bocoran.",
            font_size="12sp", color=TEXT_DIM, size_hint_y=None, height="20dp"))
        self._show_tab("email")
        return root

    def _check_screen(self, hint, handler):
        box = BoxLayout(orientation="vertical", spacing=10)
        entry = TextInput(hint_text=hint, multiline=False, font_size="18sp",
                          size_hint_y=None, height="52dp")
        button = _btn("Cek", TEAL, "56dp")
        result = _result_label()
        button.bind(on_release=lambda _b: handler(entry, result, button))
        box.add_widget(entry)
        box.add_widget(button)
        box.add_widget(_scroll(result))
        box.entry, box.result, box.button = entry, result, button
        return box

    def _guide_screen(self):
        box = BoxLayout(orientation="vertical", spacing=10)
        label = _result_label()
        label.text = GUIDE["id"]
        box.add_widget(_scroll(label))
        for text, url in LINKS:
            button = _btn(text, ROW_GREY, "48dp")
            button.bind(on_release=lambda _b, u=url: webbrowser.open(u))
            box.add_widget(button)
        box.result = label
        return box

    def _show_tab(self, key):
        self.current_tab = key
        self.screen_holder.clear_widgets()
        self.screen_holder.add_widget(self.screens[key])
        for name, button in self.nav_buttons.items():
            button.background_color = TEAL if name == key else ROW_GREY

    # --- handlers -----------------------------------------------------
    def _on_check_email(self, entry, result, _button):
        value = entry.text.strip()
        if not value:
            result.text = "Isi dulu emailnya ya."
            return
        result.text = format_report(check_email(value, lang="id"))

    def _on_check_hp(self, entry, result, _button):
        value = entry.text.strip()
        if not value:
            result.text = "Isi dulu nomor HP-nya ya."
            return
        result.text = format_report(check_phone(value, lang="id"))

    def _on_check_username(self, entry, result, button):
        value = entry.text.strip()
        if not value:
            result.text = "Isi dulu username-nya ya."
            return
        button.disabled = True
        result.text = "Mengecek 10 platform, tunggu sebentar..."

        def work():
            report = check_username(value, lang="id")
            Clock.schedule_once(lambda _dt: self._username_done(report, result, button))

        threading.Thread(target=work, daemon=True).start()

    def _username_done(self, report, result, button):
        result.text = format_report(report)
        button.disabled = False


if __name__ == "__main__":
    JejakDataApp().run()
