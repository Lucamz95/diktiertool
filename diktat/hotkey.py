"""Push-to-Talk-Taste: wählt die Umsetzung für das Betriebssystem."""
from .osdep import IS_MAC

if IS_MAC:
    from .hotkey_mac import MODIFIER_KEYS, VK, VK_NAMES, PushToTalk, accessibility_ok  # noqa: F401
else:
    from .hotkey_win import MODIFIER_KEYS, VK, VK_NAMES, PushToTalk  # noqa: F401

    def accessibility_ok(prompt: bool = False) -> bool:  # noqa: ARG001
        return True
