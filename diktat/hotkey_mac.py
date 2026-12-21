"""Globale Push-to-Talk-Taste für macOS (Quartz Event Tap).

Benötigt die Berechtigung "Bedienungshilfen" (Systemeinstellungen > Datenschutz & Sicherheit >
Bedienungshilfen) für das Diktiertool. Wie unter Windows tut der Tap selbst fast nichts: Er reicht
nur Ereignisse an einen eigenen Thread weiter.
"""
from __future__ import annotations

import logging
import queue
import threading
import time

import Quartz

log = logging.getLogger("diktat")

# macOS-Tastencodes (kVK_*)
VK = {
    "F1": 122, "F2": 120, "F3": 99, "F4": 118, "F5": 96, "F6": 97, "F7": 98, "F8": 100, "F9": 101,
    "F10": 109, "F11": 103, "F12": 111, "F13": 105, "F14": 107, "F15": 113, "F16": 106, "F17": 64,
    "F18": 79, "F19": 80, "F20": 90,
    "Option rechts": 61, "Cmd rechts": 54, "Strg rechts": 62, "Fn": 63,
}
VK_NAMES = {v: k for k, v in VK.items()}
MODIFIER_KEYS = {61, 54, 62, 63}
HOLD_DELAY = 0.25

# Geräteabhängige Bits der Modifikator-Flags (IOKit NX_DEVICE*KEYMASK); Fn hat ein eigenes Flag
_MOD_MASK = {61: 0x40, 54: 0x10, 62: 0x2000, 63: Quartz.kCGEventFlagMaskSecondaryFn}
_OTHER_MODS = Quartz.kCGEventFlagMaskCommand | Quartz.kCGEventFlagMaskControl | Quartz.kCGEventFlagMaskAlternate


def accessibility_ok(prompt: bool = False) -> bool:
    """Prüft (und erfragt auf Wunsch) die Berechtigung "Bedienungshilfen"."""
    try:
        from ApplicationServices import AXIsProcessTrustedWithOptions, kAXTrustedCheckOptionPrompt
        return bool(AXIsProcessTrustedWithOptions({kAXTrustedCheckOptionPrompt: prompt}))
    except Exception:
        return True


def _key_physically_down(code: int) -> bool:
    return bool(Quartz.CGEventSourceKeyState(Quartz.kCGEventSourceStateHIDSystemState, code))


class PushToTalk:
    def __init__(self, key_name: str, on_press, on_release, on_cancel=None):
        if key_name not in VK:
            raise ValueError(f"Unbekannte Taste: {key_name}")
        self.code = VK[key_name]
        self.key_name = key_name
        self.is_modifier = self.code in MODIFIER_KEYS
        self.on_press, self.on_release, self.on_cancel = on_press, on_release, on_cancel
        self._events: queue.Queue = queue.Queue()
        self._down = False
        self._down_since = 0.0
        self._combo = False
        self._tap = None
        self._loop = None
        self._tap_thread = None
        self._dispatch_thread = None
        self._running = False
        self._failed = False

    # -------------------------------------------------------------- Tap (muss schnell sein!)
    def _callback(self, proxy, etype, event, refcon):
        try:
            if etype in (Quartz.kCGEventTapDisabledByTimeout, Quartz.kCGEventTapDisabledByUserInput):
                if self._tap is not None:
                    Quartz.CGEventTapEnable(self._tap, True)
                return event
            code = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
            if etype == Quartz.kCGEventFlagsChanged:
                if code == self.code:
                    pressed = bool(Quartz.CGEventGetFlags(event) & _MOD_MASK[self.code])
                    if pressed and not self._down:
                        self._down, self._combo, self._down_since = True, False, time.monotonic()
                        self._events.put("down")
                    elif not pressed and self._down:
                        self._down = False
                        self._events.put("up")
                elif self._down and self.is_modifier:
                    self._combo = True
                    self._events.put("combo")
                return event
            down = etype == Quartz.kCGEventKeyDown
            if code == self.code and not self.is_modifier:
                if down:
                    if not self._down:
                        if Quartz.CGEventGetFlags(event) & _OTHER_MODS:
                            return event  # z. B. Cmd+F9 bleibt ein normales Kürzel
                        self._down, self._down_since = True, time.monotonic()
                        self._events.put("down")
                elif self._down:
                    self._down = False
                    self._events.put("up")
                else:
                    return event  # Loslassen nach einem normalen Kürzel (z. B. Cmd+F9)
                return None  # Push-to-Talk-Taste nicht an Programme weitergeben
            if down and self._down and self.is_modifier:
                self._combo = True  # z. B. Option rechts + E für €: normales Kürzel
                self._events.put("combo")
        except Exception:
            pass
        return event

    def _tap_loop(self):
        mask = (Quartz.CGEventMaskBit(Quartz.kCGEventKeyDown) | Quartz.CGEventMaskBit(Quartz.kCGEventKeyUp)
                | Quartz.CGEventMaskBit(Quartz.kCGEventFlagsChanged))
        self._tap = Quartz.CGEventTapCreate(Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
                                            Quartz.kCGEventTapOptionDefault, mask, self._callback, None)
        if self._tap is None:
            log.error("Tastatur-Überwachung nicht möglich: Berechtigung 'Bedienungshilfen' fehlt")
            self._failed = True
            return
        source = Quartz.CFMachPortCreateRunLoopSource(None, self._tap, 0)
        self._loop = Quartz.CFRunLoopGetCurrent()
        Quartz.CFRunLoopAddSource(self._loop, source, Quartz.kCFRunLoopCommonModes)
        Quartz.CGEventTapEnable(self._tap, True)
        Quartz.CFRunLoopRun()
        self._tap = None

    # -------------------------------------------------------------- Auswertung (eigener Thread)
    def _dispatch_loop(self):
        recording = False
        last_check = 0.0
        while self._running:
            try:
                ev = self._events.get(timeout=0.05)
            except queue.Empty:
                ev = None
            if ev == "down" and not self.is_modifier:
                recording = True
                self._safe(self.on_press)
            elif ev == "up":
                if recording:
                    recording = False
                    self._safe(self.on_release)
            elif ev == "combo" and recording:
                recording = False
                self._safe(self.on_cancel)
            # Loslassen verpasst (z. B. Bildschirm gesperrt): tatsächlichen Tastenzustand abfragen
            now = time.monotonic()
            if recording and now - last_check > 0.5:
                last_check = now
                if not _key_physically_down(self.code):
                    log.warning("Loslassen der Taste nicht erkannt, beende Aufnahme")
                    self._down = False
                    recording = False
                    self._safe(self.on_release)
            if (self.is_modifier and not recording and self._down and not self._combo
                    and now - self._down_since >= HOLD_DELAY):
                recording = True
                self._safe(self.on_press)

    @staticmethod
    def _safe(fn):
        if fn is None:
            return
        try:
            fn()
        except Exception:
            log.exception("Fehler im Tasten-Handler")

    # -------------------------------------------------------------- Steuerung
    def start(self):
        self._running = True
        self._dispatch_thread = threading.Thread(target=self._dispatch_loop, daemon=True)
        self._dispatch_thread.start()
        self._tap_thread = threading.Thread(target=self._tap_loop, daemon=True)
        self._tap_thread.start()

    def stop(self):
        self._running = False
        if self._loop is not None:
            Quartz.CFRunLoopStop(self._loop)
        self._loop = None

    def alive(self) -> bool:
        # Fehlt die Berechtigung, nicht ständig neu starten (die App meldet es einmal)
        return self._failed or bool(self._tap_thread and self._tap_thread.is_alive())

    @property
    def failed(self) -> bool:
        return self._failed
