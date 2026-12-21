"""Einstellungsfenster (läuft als eigenes kleines Fenster, schreibt einstellungen.yaml).

Mehrsprachig (Deutsch, Englisch, Persisch); bei Persisch wird das Fenster von rechts nach links aufgebaut.
"""
from __future__ import annotations

import ctypes
import tkinter as tk
from tkinter import messagebox, ttk

from . import config, i18n, osdep
from .audio import input_devices
from .hotkey import VK_NAMES
from .i18n import t as _t


def t(_k, **kw):
    """Text für Tk; bei Persisch mit Rechts-nach-links-Markierungen, damit Satzzeichen richtig stehen."""
    s = _t(_k, **kw)
    return f"\u200f{s}\u200f" if i18n.is_rtl() else s
from .llm import Ollama


def run():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    saved = config.load_settings()
    modes = config.load_modes()
    mics = input_devices()
    llms = Ollama(saved["ollama_url"], saved["sprachmodell"]).installed_models()
    wmodels = config.list_whisper_models() or [saved["whisper_modell"]]

    root = tk.Tk()
    root.resizable(False, False)
    try:
        root.iconbitmap(str(config.ASSETS_DIR / "diktiertool.ico"))
    except Exception:
        pass
    try:
        ttk.Style().theme_use("vista")
    except Exception:
        pass

    holder = {"frame": None}

    def build(state: dict):
        i18n.set_lang(state.get("oberflaeche", "de"))
        rtl = i18n.is_rtl()
        root.title(t("s_title"))
        if holder["frame"] is not None:
            holder["frame"].destroy()
        frm = ttk.Frame(root, padding=16)
        frm.grid()
        holder["frame"] = frm
        lab_col, wid_col = (1, 0) if rtl else (0, 1)
        side_a, side_b = ("right", "left") if rtl else ("left", "right")
        align = "e" if rtl else "w"
        row = 0
        getters = {}

        def label(text, hint=None):
            ttk.Label(frm, text=text).grid(row=row, column=lab_col, sticky=align, pady=5, padx=12)
            if hint:
                ttk.Label(frm, text=hint, foreground="#666").grid(row=row + 1, column=wid_col, sticky=align, pady=(0, 4))

        def choice(key, text, options: dict, width=34, hint=None, on_change=None):
            """Auswahlliste: options = {gespeicherter_wert: anzeigename}."""
            nonlocal row
            label(text, hint)
            values = list(options.values())
            var = tk.StringVar(value=options.get(state.get(key), values[0]))
            cb = ttk.Combobox(frm, textvariable=var, values=values, state="readonly", width=width,
                              justify="right" if rtl else "left")
            cb.grid(row=row, column=wid_col, sticky=align)
            if on_change:
                cb.bind("<<ComboboxSelected>>", lambda e: on_change())
            getters[key] = lambda: list(options)[values.index(var.get())]
            row += 2 if hint else 1
            return cb

        def check(key, text):
            nonlocal row
            var = tk.BooleanVar(value=bool(state.get(key)))
            ttk.Checkbutton(frm, text=text, variable=var).grid(row=row, column=0, columnspan=2, sticky=align, pady=2)
            getters[key] = var.get
            row += 1

        def separator():
            nonlocal row
            ttk.Separator(frm).grid(row=row, column=0, columnspan=2, sticky="ew", pady=10)
            row += 1

        def collect() -> dict:
            new = dict(state)
            for k, g in getters.items():
                new[k] = g()
            return new

        # Oberflächensprache: beim Wechsel Fenster sofort in der neuen Sprache neu aufbauen
        choice("oberflaeche", t("s_ui_lang"), dict(i18n.UI_LANGUAGES), on_change=lambda: build(collect()))
        separator()

        # Taste
        label(t("s_key"), t("s_key_hint"))
        key_options = {k: i18n.key_name(k) for k in config.ALLOWED_KEYS}
        key_var = tk.StringVar(value=key_options.get(state["taste"], "F9"))
        kf = ttk.Frame(frm)
        kf.grid(row=row, column=wid_col, sticky=align)
        ttk.Combobox(kf, textvariable=key_var, values=list(key_options.values()), state="readonly",
                     width=16).pack(side=side_a)
        getters["taste"] = lambda: list(key_options)[list(key_options.values()).index(key_var.get())]

        def capture():
            btn.config(text=t("s_press_key"))
            root.focus_force()

            def on_key(ev):
                if osdep.IS_MAC:
                    name = {"Control_R": "Strg rechts", "Option_R": "Option rechts", "Alt_R": "Option rechts",
                            "Meta_R": "Cmd rechts", "Command_R": "Cmd rechts"}.get(ev.keysym, ev.keysym)
                else:
                    name = {"Control_R": "Strg rechts", "Alt_R": "Alt Gr"}.get(ev.keysym) or VK_NAMES.get(ev.keycode)
                if name in config.ALLOWED_KEYS:
                    key_var.set(key_options[name])
                    btn.config(text=t("s_capture"))
                    root.unbind("<KeyPress>")
                else:
                    btn.config(text=t("s_key_bad"))
            root.bind("<KeyPress>", on_key)

        btn = ttk.Button(kf, text=t("s_capture"), command=capture)
        btn.pack(side=side_a, padx=8)
        row += 2

        choice("modus", t("s_mode"), {k: i18n.mode_name(m) for k, m in modes.items()})
        choice("sprache", t("s_lang"), {"auto": t("s_lang_auto"), **{c: i18n.lang_name(c) for c in config.LANG_NAMES}})
        choice("zielsprache", t("s_target"), {c: i18n.lang_name(c) for c in config.LANG_NAMES})
        choice("mikrofon", t("s_mic"), {"": t("s_mic_default"), **{m: m for m in mics}}, width=42)
        separator()

        choice("whisper_modell", t("s_whisper"), {m: m for m in wmodels}, width=42, hint=t("s_whisper_hint"))
        choice("geraet", t("s_device"), {"auto": t("dev_auto"), "GPU": t("dev_gpu"), "CPU": t("dev_cpu")}, width=42)

        label(t("s_llm"), t("s_llm_hint"))
        llm_var = tk.StringVar(value=state["sprachmodell"])
        ttk.Combobox(frm, textvariable=llm_var, values=llms, width=42).grid(row=row, column=wid_col, sticky=align)
        getters["sprachmodell"] = lambda: llm_var.get().strip() or config.DEFAULTS["sprachmodell"]
        row += 2
        if not osdep.IS_MAC:  # macOS: Ollama nutzt die Grafikeinheit ohnehin
            check("ollama_gpu", t("s_llm_gpu"))
        separator()

        check("auto_einfuegen", t("s_autopaste"))
        check("toene", t("s_tones"))
        check("autostart", t("s_autostart"))

        bf = ttk.Frame(frm)
        bf.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(14, 0))

        def save():
            new = collect()
            m = new["sprachmodell"]
            if llms and m not in llms and f"{m}:latest" not in llms:
                if not messagebox.askyesno(t("app"), t("s_llm_missing_q", model=m)):
                    return
            config.save_settings(new)
            root.destroy()

        ttk.Button(bf, text=t("s_edit_modes"),
                   command=lambda: osdep.open_text_editor(config.MODES_FILE)).pack(side=side_a)
        ttk.Button(bf, text=t("s_open_folder"), command=lambda: osdep.open_path(config.ROOT)).pack(side=side_a, padx=6)
        ttk.Button(bf, text=t("s_cancel"), command=root.destroy).pack(side=side_b)
        ttk.Button(bf, text=t("s_save"), command=save).pack(side=side_b, padx=6)

    build(dict(saved))
    try:
        root.eval("tk::PlaceWindow . center")
    except Exception:
        pass
    root.lift()
    root.attributes("-topmost", True)
    root.after(300, lambda: root.attributes("-topmost", False))
    root.mainloop()
