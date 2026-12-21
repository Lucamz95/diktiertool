"""Zwischenablage setzen, sichern, wiederherstellen und Text einfügen."""
from __future__ import annotations

import logging
import time

import win32clipboard as wcb
import win32con

log = logging.getLogger("diktat")


def _open(retries: int = 20):
    for _ in range(retries):
        try:
            wcb.OpenClipboard()
            return
        except Exception:
            time.sleep(0.05)
    raise RuntimeError("Die Zwischenablage ist gerade von einem anderen Programm belegt.")


def _close():
    try:
        wcb.CloseClipboard()
    except Exception:
        pass


def set_text(text: str) -> None:
    _open()
    try:
        wcb.EmptyClipboard()
        wcb.SetClipboardData(win32con.CF_UNICODETEXT, text)
    finally:
        _close()


def get_text() -> str:
    _open()
    try:
        if wcb.IsClipboardFormatAvailable(win32con.CF_UNICODETEXT):
            return wcb.GetClipboardData(win32con.CF_UNICODETEXT)
        return ""
    finally:
        _close()


# Formate, die nur Handles sind oder von Windows automatisch erzeugt werden
_SKIP = {win32con.CF_BITMAP, win32con.CF_METAFILEPICT, win32con.CF_ENHMETAFILE, win32con.CF_PALETTE,
         win32con.CF_OEMTEXT, win32con.CF_TEXT, win32con.CF_LOCALE, win32con.CF_DIBV5,
         win32con.CF_OWNERDISPLAY, win32con.CF_DSPBITMAP, win32con.CF_DSPMETAFILEPICT, win32con.CF_DSPENHMETAFILE}


def snapshot() -> list[tuple[int, object]]:
    """Sichert den aktuellen Inhalt der Zwischenablage (Text, Bilder, HTML, Dateien ...)."""
    saved = []
    try:
        _open()
    except RuntimeError:
        return saved
    try:
        fmt = wcb.EnumClipboardFormats(0)
        while fmt:
            if fmt not in _SKIP:
                try:
                    saved.append((fmt, wcb.GetClipboardData(fmt)))
                except Exception:
                    pass
            fmt = wcb.EnumClipboardFormats(fmt)
    finally:
        _close()
    return saved


def restore(saved: list[tuple[int, object]]) -> None:
    try:
        _open()
    except RuntimeError:
        return
    try:
        wcb.EmptyClipboard()
        for fmt, data in saved:
            try:
                wcb.SetClipboardData(fmt, data)
            except Exception:
                pass
    finally:
        _close()


def paste_text(text: str, restore_after: bool = True) -> None:
    """Legt Text in die Zwischenablage, drückt Strg+V und stellt den alten Inhalt wieder her."""
    from pynput.keyboard import Controller, Key

    saved = snapshot() if restore_after else None
    set_text(text)
    time.sleep(0.05)
    kb = Controller()
    with kb.pressed(Key.ctrl):
        kb.press("v")
        kb.release("v")
    if saved is not None:
        time.sleep(0.6)  # dem Zielprogramm Zeit zum Einfügen geben
        restore(saved)
