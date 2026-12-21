"""Zwischenablage: wählt die Umsetzung für das Betriebssystem."""
from .osdep import IS_MAC

if IS_MAC:
    from .clipboard_mac import get_text, paste_text, restore, set_text, snapshot  # noqa: F401
else:
    from .clipboard_win import get_text, paste_text, restore, set_text, snapshot  # noqa: F401
