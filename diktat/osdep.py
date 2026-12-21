"""Betriebssystem-spezifische Kleinigkeiten (Windows und macOS) an einer Stelle."""
from __future__ import annotations

import logging
import os
import subprocess
import sys
from pathlib import Path

log = logging.getLogger("diktat")

IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

_NO_WINDOW = 0x08000000 if IS_WIN else 0  # CREATE_NO_WINDOW


def popen_hidden(args, **kw):
    """Startet ein Programm ohne Konsolenfenster."""
    if IS_WIN:
        kw.setdefault("creationflags", _NO_WINDOW)
    return subprocess.Popen(args, **kw)


def gui_python() -> str:
    """Python-Programm für Fenster ohne Konsole (Windows: pythonw.exe)."""
    exe = Path(sys.executable)
    if IS_WIN and exe.name.lower() == "python.exe" and exe.with_name("pythonw.exe").exists():
        return str(exe.with_name("pythonw.exe"))
    return str(exe)


def open_path(path) -> None:
    """Datei oder Ordner mit dem Standardprogramm öffnen."""
    if IS_WIN:
        os.startfile(str(path))
    elif IS_MAC:
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


def open_text_editor(path) -> None:
    """Textdatei im einfachen Texteditor öffnen (Windows: Editor, macOS: TextEdit)."""
    if IS_WIN:
        subprocess.Popen(["notepad.exe", str(path)])
    elif IS_MAC:
        subprocess.Popen(["open", "-e", str(path)])
    else:
        open_path(path)


def _osa_quote(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def alert(message: str, title: str, error: bool = False, rtl: bool = False) -> None:
    """Meldungsfenster, das auch ohne laufende Oberfläche funktioniert."""
    try:
        if IS_WIN:
            import ctypes
            flags = (0x10 if error else 0x40) | (0x100000 | 0x80000 if rtl else 0)
            ctypes.windll.user32.MessageBoxW(None, message, title, flags)
        elif IS_MAC:
            icon = "stop" if error else "note"
            subprocess.run(["osascript", "-e",
                            f"display dialog {_osa_quote(message)} with title {_osa_quote(title)} "
                            f"buttons {{\"OK\"}} default button 1 with icon {icon}"], capture_output=True)
    except Exception:
        log.exception("Meldung konnte nicht angezeigt werden")


def notify(message: str, title: str) -> None:
    """Mitteilung über die Mitteilungszentrale (nur macOS; Windows nutzt das Tray-Symbol)."""
    if IS_MAC:
        try:
            subprocess.Popen(["osascript", "-e",
                              f"display notification {_osa_quote(message)} with title {_osa_quote(title)}"])
        except Exception:
            pass


def play_sound(path) -> None:
    try:
        if IS_WIN:
            import winsound
            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
        elif IS_MAC:
            subprocess.Popen(["afplay", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def on_main_thread(fn) -> None:
    """macOS erlaubt Änderungen an der Menüleiste nur aus dem Haupt-Thread."""
    if IS_MAC:
        try:
            from PyObjCTools import AppHelper
            AppHelper.callAfter(fn)
            return
        except Exception:
            pass
    fn()


_instance_handle = None


def acquire_single_instance(cache_dir: Path) -> bool:
    """True, wenn noch keine andere Instanz läuft."""
    global _instance_handle
    if IS_WIN:
        import win32api
        import win32event
        import winerror
        _instance_handle = win32event.CreateMutex(None, False, "Local\\Diktiertool_Mutex")
        return win32api.GetLastError() != winerror.ERROR_ALREADY_EXISTS
    import fcntl
    cache_dir.mkdir(exist_ok=True)
    f = open(cache_dir / "diktiertool.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return False
    _instance_handle = f
    return True
