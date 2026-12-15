"""Uji asap headless UI JejakData. Jalankan: xvfb-run -a python tests/smoke_ui.py

WAJIB lolos sebelum rilis: py_compile tidak menangkap kesalahan tipe
properti Kivy (background_down StringProperty dll).
"""
import os
import sys
import traceback

sys.path.insert(0, os.getcwd())
from kivy.config import Config
Config.set("graphics", "headless", "1")
Config.set("graphics", "width", "420")
Config.set("graphics", "height", "800")

try:
    import main as m
    app = m.JejakDataApp()
    root = app.build()
    print("BUILD OK")

    # Email
    scr = app.screens["email"]
    scr.entry.text = "contoh@gmail.com"
    app._on_check_email(scr.entry, scr.result, scr.button)
    assert "Skor:" in scr.result.text, scr.result.text
    assert "co***@gmail.com" in scr.result.text, scr.result.text
    print("EMAIL OK:", scr.result.text.splitlines()[1])

    # HP
    app._show_tab("hp")
    scr = app.screens["hp"]
    scr.entry.text = "0812-3456-7890"
    app._on_check_hp(scr.entry, scr.result, scr.button)
    assert "Telkomsel" in scr.result.text, scr.result.text
    assert "+6281***890" in scr.result.text, scr.result.text
    print("HP OK:", scr.result.text.splitlines()[1])

    # Username (fetcher palsu lewat engine langsung + format hasil)
    app._show_tab("username")
    from engine import check_username
    report = check_username("contohuser", lang="id",
                            fetcher=lambda url: 200 if "github" in url else 404)
    text = m.format_report(report)
    assert "GitHub" in text and "Skor:" in text, text
    app.screens["username"].result.text = text
    print("USERNAME OK:", text.splitlines()[1])

    # Panduan
    app._show_tab("panduan")
    assert "SLIK OJK" in app.screens["panduan"].result.text
    print("PANDUAN OK")

    # Input kosong tidak crash
    app._show_tab("email")
    scr = app.screens["email"]
    scr.entry.text = "   "
    app._on_check_email(scr.entry, scr.result, scr.button)
    assert "Isi dulu" in scr.result.text
    print("KOSONG OK")

    # Screenshot headless untuk verifikasi layout (tab HP berisi hasil)
    app._show_tab("hp")
    from kivy.base import EventLoop
    from kivy.core.window import Window
    Window.add_widget(root)
    for _ in range(10):
        EventLoop.idle()
    Window.screenshot(name="screenshot-headless.png")
    print("SCREENSHOT OK")
except Exception:
    traceback.print_exc()
    print("SMOKE FAIL")
    sys.exit(1)
print("SMOKE OK")
