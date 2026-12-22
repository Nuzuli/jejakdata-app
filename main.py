"""JejakData — aplikasi Android (Kivy) v0.1.1.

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

from engine import GUIDE, check_email, check_phone, check_username, combined_score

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


def _btn(text, color=TEAL, height="52dp", font_size="17sp"):
    return Button(
        text=text, font_size=font_size, bold=True, color=TEXT_WHITE,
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


def _fmt_num(value):
    return f"{value:.1f}".replace(".", ",")


def format_combined(combined):
    if combined.score is None:
        return ("Skor Gabungan\n\n"
                "Belum ada pemeriksaan yang dijalankan.\n"
                "Cek dulu email, nomor HP, atau username milikmu di tab "
                "sebelahnya, lalu kembali ke sini dan tekan tombol "
                "Hitung Skor Gabungan.")
    lines = [f"Skor Gabungan: {combined.score}/100",
             f"Kategori: {combined.category}", ""]
    if combined.checked < combined.total:
        lines.append(f"Ini hasil SEMENTARA: baru {combined.checked} dari "
                     f"{combined.total} pemeriksaan.")
        lines.append("Belum dicek: " + ", ".join(combined.missing) + ".")
        lines.append("Skor bisa berubah setelah sisanya dicek.")
    else:
        lines.append(f"Berdasarkan {combined.checked} dari {combined.total} "
                     "pemeriksaan (lengkap).")
    lines += ["", "Rincian faktor penyumbang:"]
    for f in combined.factors:
        lines.append(f"- {f.label}: {f.score}/100 "
                     f"(bobot {f.weight}%, dipakai {_fmt_num(f.effective_weight)}%) "
                     f"menyumbang {_fmt_num(f.contribution)} poin")
    if combined.weakest:
        lines += ["", f"Yang paling lemah: {combined.weakest}. "
                      "Lihat saran di tab pemeriksaan itu dulu."]
    lines += ["",
              "Cara hitung: email berbobot 40%, nomor HP 30%, username 30%. "
              "Yang belum dicek tidak ditebak nilainya; bobot yang sudah "
              "dicek dinormalisasi ulang.",
              "",
              "Catatan jujur: ini hanya ringkasan hasil cek di aplikasi ini. "
              "Bukan skor kredit, bukan SLIK OJK, bukan database pinjol "
              "atau data bocoran. Skor tinggi tidak menjamin data aman; "
              "untuk riwayat kredit resmi, cek SLIK OJK di tab Panduan."]
    return "\n".join(lines)


class JejakDataApp(App):
    title = "JejakData"

    def build(self):
        self.current_tab = "email"
        self.last_reports = {}
        root = BoxLayout(orientation="vertical", padding=16, spacing=10)
        root.add_widget(Label(text="JejakData", font_size="26sp", bold=True,
                              color=TEXT_WHITE, size_hint_y=None, height="42dp"))
        root.add_widget(Label(
            text="v0.1.1 - Cek jejak data sendiri + panduan SLIK OJK",
            font_size="14sp", color=TEXT_DIM, size_hint_y=None, height="24dp"))

        nav = BoxLayout(orientation="horizontal", spacing=6,
                        size_hint_y=None, height="48dp")
        self.nav_buttons = {}
        for key, text in [("email", "Email"), ("hp", "HP"),
                          ("username", "Username"), ("skor", "Skor"),
                          ("panduan", "Panduan")]:
            button = _btn(text, ROW_GREY, "48dp", "14sp")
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
        self.screens["skor"] = self._score_screen()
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

    def _score_screen(self):
        box = BoxLayout(orientation="vertical", spacing=10)
        intro = _result_label()
        intro.text = ("Gabungan hasil cek email (40%), nomor HP (30%), "
                      "dan username (30%) yang sudah kamu jalankan. "
                      "Tekan tombol di bawah untuk menghitung.")
        button = _btn("Hitung Skor Gabungan", TEAL, "56dp")
        result = _result_label()
        button.bind(on_release=lambda _b: self._on_combined(result))
        box.add_widget(intro)
        box.add_widget(button)
        box.add_widget(_scroll(result))
        box.result, box.button = result, button
        return box

    def _on_combined(self, result):
        try:
            result.text = format_combined(combined_score(self.last_reports))
        except Exception as exc:  # tampilkan, jangan gagal diam-diam
            result.text = f"Skor gabungan gagal dihitung: {exc}"

    def _guide_screen(self):
        box = BoxLayout(orientation="vertical", spacing=10)
        label = _result_label()
        label.text = GUIDE["id"]
        box.add_widget(_scroll(label))
        for text, url in LINKS:
            button = _btn(text, ROW_GREY, "48dp", "14sp")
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
        if key == "skor":
            self._on_combined(self.screens["skor"].result)

    # --- handlers -----------------------------------------------------
    def _on_check_email(self, entry, result, _button):
        value = entry.text.strip()
        if not value:
            result.text = "Isi dulu emailnya ya."
            return
        report = check_email(value, lang="id")
        self.last_reports["email"] = report
        result.text = format_report(report)

    def _on_check_hp(self, entry, result, _button):
        value = entry.text.strip()
        if not value:
            result.text = "Isi dulu nomor HP-nya ya."
            return
        report = check_phone(value, lang="id")
        self.last_reports["hp"] = report
        result.text = format_report(report)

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
        self.last_reports["username"] = report
        result.text = format_report(report)
        button.disabled = False


if __name__ == "__main__":
    JejakDataApp().run()
