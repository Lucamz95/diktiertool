"""Testet Auto-Einfügen in ein eigenes Textfenster: Text landet am Cursor, alte Zwischenablage bleibt."""
import os
import shutil
import sys
import threading
import time
import tkinter as tk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from pynput.keyboard import Controller, Key  # noqa: E402

from diktat import clipboard, config  # noqa: E402

original = config.load_settings()
s = dict(original); s["modus"] = "geglaettet"; s["auto_einfuegen"] = True
config.save_settings(s)
result = {}

root = tk.Tk(); root.title("Diktat-Einfuegetest"); root.geometry("700x200+200+200")
txt = tk.Text(root); txt.pack(fill="both", expand=True); txt.insert("1.0", "Vorher: ")


def run():
    time.sleep(2.5)
    clipboard.set_text("ALTER INHALT")
    shutil.copy(os.path.join(ROOT, "tests", "live_de16.wav"), config.CACHE_DIR / "testaudio.wav")
    kb = Controller()
    kb.press(Key.f9); time.sleep(0.6); kb.release(Key.f9)
    time.sleep(6)
    result["clip"] = clipboard.get_text()
    root.after(0, lambda: (result.setdefault("text", txt.get("1.0", "end").strip()), root.destroy()))


root.after(300, lambda: (root.lift(), root.attributes("-topmost", True), root.focus_force(), txt.focus_set(), txt.mark_set("insert", "end")))
threading.Thread(target=run, daemon=True).start()
root.mainloop()
config.save_settings(original)
print("Fensterinhalt:", result.get("text"))
print("Zwischenablage danach:", result.get("clip"))
