"""Globale Push-to-Talk-Taste (gedrückt halten = Aufnahme).

Eigener, minimaler Low-Level-Tastatur-Hook (ctypes). Der Hook selbst tut fast nichts: Er prüft nur
den Tastencode und gibt alle anderen Tasten sofort unverändert weiter. Die eigentliche Arbeit
(Mikrofon öffnen, Töne, ...) läuft in einem eigenen Thread, damit Windows-Eingaben nie ausgebremst werden.
"""
from __future__ import annotations

import ctypes
import logging
import queue
import threading
import time
from ctypes import wintypes

log = logging.getLogger("diktat")

VK = {f"F{i}": 0x6F + i for i in range(1, 25)}
VK.update({"Pause": 0x13, "Rollen": 0x91, "Einfg": 0x2D, "Menü": 0x5D, "Strg rechts": 0xA3, "Alt Gr": 0xA5})
VK_NAMES = {v: k for k, v in VK.items()}

# Modifikator-Tasten werden NIE abgefangen: Die Aufnahme startet erst, wenn die Taste kurz allein
# gehalten wird. Wird währenddessen eine andere Taste gedrückt (z. B. Alt Gr+Q für @), ist es ein
# normales Tastenkürzel und die Aufnahme wird verworfen.
MODIFIER_KEYS = {0xA3, 0xA5}
HOLD_DELAY = 0.25
STUCK_TIMEOUT = 2.0

_MODIFIERS = (0x11, 0x12, 0x5B, 0x5C)  # Strg, Alt, Win links/rechts
WH_KEYBOARD_LL = 13
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
WM_QUIT = 0x12
LLKHF_INJECTED = 0x10

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetAsyncKeyState.restype = ctypes.c_short
kernel32.GetModuleHandleW.restype = wintypes.HMODULE


def _modifier_down() -> bool:
    return any(user32.GetAsyncKeyState(m) & 0x8000 for m in _MODIFIERS)


class PushToTalk:
    def __init__(self, key_name: str, on_press, on_release, on_cancel=None):
        if key_name not in VK:
            raise ValueError(f"Unbekannte Taste: {key_name}")
        self.vk = VK[key_name]
        self.key_name = key_name
        self.is_modifier = self.vk in MODIFIER_KEYS
        self.on_press, self.on_release, self.on_cancel = on_press, on_release, on_cancel
        self._events: queue.Queue = queue.Queue()
        self._down = False         # Taste physisch gedrückt (für uns)
        self._down_since = 0.0
        self._last_down = 0.0      # letzter Tastendruck/Wiederholung (Halten erzeugt laufend Wiederholungen)
        self._combo = False        # während des Haltens wurde eine andere Taste gedrückt
        self._hook = None
        self._proc = HOOKPROC(self._hook_proc)  # Referenz halten!
        self._thread_id = 0
        self._hook_thread = None
        self._dispatch_thread = None
        self._running = False

    # -------------------------------------------------------------- Hook (muss schnell sein!)
    def _hook_proc(self, n_code, w_param, l_param):
        try:
            if n_code == 0:
                kb = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
                vk = kb.vkCode
                down = w_param in (WM_KEYDOWN, WM_SYSKEYDOWN)
                if vk == self.vk:
                    if down:
                        self._last_down = time.monotonic()
                        if not self._down:
                            if self.is_modifier or not _modifier_down():
                                self._down, self._combo, self._down_since = True, False, time.monotonic()
                                self._events.put("down")
                            else:
                                return user32.CallNextHookEx(None, n_code, w_param, l_param)  # z. B. Alt+F4
                    elif self._down:
                        self._down = False
                        self._events.put("up")
                    if not self.is_modifier:
                        return 1  # Push-to-Talk-Taste nicht an Programme weitergeben
                elif down and self._down and not (self.vk == 0xA5 and vk == 0xA2):
                    # andere Taste während des Haltens (Alt Gr erzeugt intern ein Strg links, das zählt nicht)
                    if self.is_modifier:
                        self._combo = True
                        self._events.put("combo")
        except Exception:
            pass
        return user32.CallNextHookEx(None, n_code, w_param, l_param)

    def _hook_loop(self):
        self._thread_id = kernel32.GetCurrentThreadId()
        self._hook = user32.SetWindowsHookExW(WH_KEYBOARD_LL, self._proc, kernel32.GetModuleHandleW(None), 0)
        if not self._hook:
            log.error("Tastatur-Hook konnte nicht installiert werden (Fehler %s)", ctypes.get_last_error())
            return
        msg = wintypes.MSG()
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        user32.UnhookWindowsHookEx(self._hook)
        self._hook = None

    # -------------------------------------------------------------- Auswertung (eigener Thread)
    def _dispatch_loop(self):
        recording = False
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
            # Loslassen verpasst (z. B. Sperrbildschirm mit Win+L): Beim Halten schickt Windows laufend
            # Tastenwiederholungen. Bleiben sie aus, gilt die Taste als losgelassen.
            if recording and self._down and time.monotonic() - self._last_down > STUCK_TIMEOUT:
                log.warning("Loslassen der Taste nicht erkannt, beende Aufnahme")
                self._down = False
                recording = False
                self._safe(self.on_release)
            # Modifikator-Taste: erst nach kurzem alleinigen Halten aufnehmen
            if (self.is_modifier and not recording and self._down and not self._combo
                    and time.monotonic() - self._down_since >= HOLD_DELAY):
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
        self._hook_thread = threading.Thread(target=self._hook_loop, daemon=True)
        self._hook_thread.start()

    def stop(self):
        self._running = False
        if self._thread_id:
            user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)
        self._thread_id = 0

    def alive(self) -> bool:
        return bool(self._hook_thread and self._hook_thread.is_alive())
