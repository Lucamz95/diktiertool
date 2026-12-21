"""Zwischenablage unter macOS (NSPasteboard) und Einfügen mit Cmd+V."""
from __future__ import annotations

import logging
import time

import AppKit
import Quartz

log = logging.getLogger("diktat")

_KEY_V = 9  # kVK_ANSI_V


def _pb():
    return AppKit.NSPasteboard.generalPasteboard()


def set_text(text: str) -> None:
    pb = _pb()
    pb.clearContents()
    pb.setString_forType_(text, AppKit.NSPasteboardTypeString)


def get_text() -> str:
    return str(_pb().stringForType_(AppKit.NSPasteboardTypeString) or "")


def snapshot() -> list[dict]:
    """Sichert den aktuellen Inhalt (alle Typen aller Einträge)."""
    saved = []
    try:
        for item in _pb().pasteboardItems() or []:
            entry = {}
            for typ in item.types():
                data = item.dataForType_(typ)
                if data is not None:
                    entry[str(typ)] = data
            if entry:
                saved.append(entry)
    except Exception:
        log.exception("Zwischenablage konnte nicht gesichert werden")
    return saved


def restore(saved: list[dict]) -> None:
    try:
        pb = _pb()
        pb.clearContents()
        items = []
        for entry in saved:
            item = AppKit.NSPasteboardItem.alloc().init()
            for typ, data in entry.items():
                item.setData_forType_(data, typ)
            items.append(item)
        if items:
            pb.writeObjects_(items)
    except Exception:
        log.exception("Zwischenablage konnte nicht wiederhergestellt werden")


def _press_cmd_v():
    src = Quartz.CGEventSourceCreate(Quartz.kCGEventSourceStateCombinedSessionState)
    for down in (True, False):
        ev = Quartz.CGEventCreateKeyboardEvent(src, _KEY_V, down)
        Quartz.CGEventSetFlags(ev, Quartz.kCGEventFlagMaskCommand)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
        time.sleep(0.01)


def paste_text(text: str, restore_after: bool = True) -> None:
    saved = snapshot() if restore_after else None
    set_text(text)
    time.sleep(0.05)
    _press_cmd_v()
    if saved is not None:
        time.sleep(0.6)
        restore(saved)
