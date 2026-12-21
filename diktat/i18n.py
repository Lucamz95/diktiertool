"""Oberflächensprache: Deutsch, Englisch, Persisch."""
from __future__ import annotations

import sys

UI_LANGUAGES = {"de": "Deutsch", "en": "English", "fa": "فارسی"}

_lang = "de"
_IS_MAC = sys.platform == "darwin"  # einige Texte haben eine eigene macOS-Fassung (Schlüssel + "_mac")


def set_lang(code: str) -> None:
    global _lang
    _lang = code if code in UI_LANGUAGES else "de"


def get_lang() -> str:
    return _lang


def is_rtl() -> bool:
    return _lang == "fa"


def t(_k: str, **kw) -> str:
    entry = (_IS_MAC and STRINGS.get(_k + "_mac")) or STRINGS.get(_k)
    if entry is None:
        return _k
    text = entry.get(_lang) or entry["de"]
    return text.format(**kw) if kw else text


def lang_name(code: str) -> str:
    """Name einer Sprache in der Oberflächensprache."""
    if _lang == "de":
        from .config import LANG_NAMES
        return LANG_NAMES.get(code, code)
    return LANG_NAMES_UI[_lang].get(code, code)


def key_name(name: str) -> str:
    """Anzeigename einer Taste (gespeichert wird immer der deutsche Name)."""
    return KEY_NAMES.get(_lang, {}).get(name, name)


def mode_name(mode: dict) -> str:
    return mode.get(f"name_{_lang}") or mode["name"]


KEY_NAMES = {
    "en": {"Rollen": "Scroll Lock", "Einfg": "Insert", "Menü": "Menu", "Strg rechts": "Right Ctrl", "Alt Gr": "Alt Gr",
           "Option rechts": "Right Option", "Cmd rechts": "Right Command"},
    "fa": {"Rollen": "Scroll Lock", "Einfg": "Insert", "Menü": "Menu", "Strg rechts": "Ctrl راست", "Alt Gr": "Alt Gr",
           "Option rechts": "Option راست", "Cmd rechts": "Command راست"},
}

LANG_NAMES_UI = {
    "en": {
        "de": "German", "en": "English", "fr": "French", "es": "Spanish", "it": "Italian", "pt": "Portuguese",
        "nl": "Dutch", "pl": "Polish", "tr": "Turkish", "fa": "Persian", "ar": "Arabic", "ru": "Russian",
        "uk": "Ukrainian", "cs": "Czech", "sk": "Slovak", "hr": "Croatian", "sr": "Serbian", "ro": "Romanian",
        "hu": "Hungarian", "el": "Greek", "sv": "Swedish", "da": "Danish", "no": "Norwegian", "fi": "Finnish",
        "he": "Hebrew", "hi": "Hindi", "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "vi": "Vietnamese",
    },
    "fa": {
        "de": "آلمانی", "en": "انگلیسی", "fr": "فرانسوی", "es": "اسپانیایی", "it": "ایتالیایی", "pt": "پرتغالی",
        "nl": "هلندی", "pl": "لهستانی", "tr": "ترکی", "fa": "فارسی", "ar": "عربی", "ru": "روسی",
        "uk": "اوکراینی", "cs": "چکی", "sk": "اسلواکی", "hr": "کرواتی", "sr": "صربی", "ro": "رومانیایی",
        "hu": "مجاری", "el": "یونانی", "sv": "سوئدی", "da": "دانمارکی", "no": "نروژی", "fi": "فنلاندی",
        "he": "عبری", "hi": "هندی", "zh": "چینی", "ja": "ژاپنی", "ko": "کره‌ای", "vi": "ویتنامی",
    },
}

STRINGS = {
    # ---------------------------------------------------------------- allgemein / Status
    "app": {"de": "Diktiertool", "en": "Dictation Tool", "fa": "ابزار دیکته"},
    "st_laden": {"de": "lädt Spracherkennung …", "en": "loading speech recognition …", "fa": "در حال بارگذاری تشخیص گفتار …"},
    "st_bereit": {"de": "bereit – {key} halten und sprechen", "en": "ready – hold {key} and speak",
                  "fa": "آماده – {key} را نگه دارید و صحبت کنید"},
    "st_aufnahme": {"de": "nimmt auf …", "en": "recording …", "fa": "در حال ضبط …"},
    "st_verarbeitung": {"de": "verarbeitet …", "en": "processing …", "fa": "در حال پردازش …"},
    "st_fehler": {"de": "Fehler – siehe Hinweis", "en": "error – see notification", "fa": "خطا – اعلان را ببینید"},
    "tip_mode": {"de": "Modus: {mode}", "en": "Mode: {mode}", "fa": "حالت: {mode}"},
    # ---------------------------------------------------------------- Menü
    "m_status": {"de": "Status: {status}", "en": "Status: {status}", "fa": "وضعیت: {status}"},
    "m_mode": {"de": "Modus", "en": "Mode", "fa": "حالت"},
    "m_target": {"de": "Zielsprache (Übersetzen)", "en": "Target language (Translate)", "fa": "زبان مقصد (ترجمه)"},
    "m_autopaste": {"de": "Direkt einfügen (Auto-Einfügen)", "en": "Paste automatically", "fa": "درج خودکار"},
    "m_copy_last": {"de": "Letzten Text erneut kopieren", "en": "Copy last text again", "fa": "کپی دوباره آخرین متن"},
    "m_ui_lang": {"de": "Sprache der Oberfläche", "en": "Interface language", "fa": "زبان رابط کاربری"},
    "m_settings": {"de": "Einstellungen …", "en": "Settings …", "fa": "تنظیمات …"},
    "m_edit_modes": {"de": "Modi bearbeiten …", "en": "Edit modes …", "fa": "ویرایش حالت‌ها …"},
    "m_manual": {"de": "Anleitung", "en": "User guide", "fa": "راهنما"},
    "m_quit": {"de": "Beenden", "en": "Quit", "fa": "خروج"},
    # ---------------------------------------------------------------- Hinweise
    "n_loading_wait": {"de": "Die Spracherkennung wird noch geladen. Bitte einen Moment warten.",
                       "en": "Speech recognition is still loading. Please wait a moment.",
                       "fa": "تشخیص گفتار هنوز در حال بارگذاری است. لطفاً کمی صبر کنید."},
    "mic_title": {"de": "Mikrofon-Problem", "en": "Microphone problem", "fa": "مشکل میکروفون"},
    "n_short_press": {"de": "Halte die Taste {key} gedrückt, solange du sprichst, und lass sie danach los.",
                      "en": "Hold the {key} key while you speak, then release it.",
                      "fa": "کلید {key} را تا وقتی صحبت می‌کنید نگه دارید و بعد رها کنید."},
    "n_no_signal": {"de": "Das Mikrofon liefert keinen Ton. Prüfe in den Windows-Einstellungen unter Datenschutz und "
                          "Sicherheit > Mikrofon, ob Desktop-Apps auf das Mikrofon zugreifen dürfen, und ob das "
                          "Mikrofon stummgeschaltet ist.",
                    "en": "The microphone delivers no sound. In Windows Settings > Privacy & security > Microphone, "
                          "check that desktop apps may use the microphone and that it is not muted.",
                    "fa": "میکروفون صدایی دریافت نمی‌کند. در تنظیمات ویندوز، بخش حریم خصوصی و امنیت > میکروفون، "
                          "بررسی کنید که برنامه‌های دسکتاپ اجازه دسترسی دارند و میکروفون بی‌صدا نیست."},
    "n_too_quiet": {"de": "Es war nichts zu hören. Sprich bitte etwas lauter oder näher am Mikrofon.",
                    "en": "Nothing could be heard. Please speak a little louder or closer to the microphone.",
                    "fa": "صدایی شنیده نشد. لطفاً کمی بلندتر یا نزدیک‌تر به میکروفون صحبت کنید."},
    "n_nothing": {"de": "Ich habe leider nichts verstanden. Bitte versuche es noch einmal.",
                  "en": "Sorry, I didn't understand anything. Please try again.",
                  "fa": "متأسفانه چیزی متوجه نشدم. لطفاً دوباره امتحان کنید."},
    "llm_title": {"de": "Sprachmodell nicht erreichbar", "en": "Language model unavailable", "fa": "مدل زبانی در دسترس نیست"},
    "n_llm_fallback": {"de": "{reason} Du bekommst den wortgetreuen Text.",
                       "en": "{reason} You get the verbatim text instead.",
                       "fa": "{reason} متن کلمه‌به‌کلمه برای شما ارسال شد."},
    "n_process_error": {"de": "Bei der Verarbeitung ist ein Fehler aufgetreten: {err}",
                        "en": "An error occurred during processing: {err}",
                        "fa": "هنگام پردازش خطایی رخ داد: {err}"},
    "n_asr_load_error": {"de": "Die Spracherkennung konnte nicht geladen werden: {err}",
                         "en": "Speech recognition could not be loaded: {err}",
                         "fa": "تشخیص گفتار بارگذاری نشد: {err}"},
    "n_ollama_down": {"de": "Ollama läuft nicht. Die Modi mit Sprachmodell liefern deshalb vorerst den wortgetreuen "
                            "Text. Starte Ollama, dann klappt es wieder.",
                      "en": "Ollama is not running, so modes that use the language model return the verbatim text "
                            "for now. Start Ollama and it will work again.",
                      "fa": "Ollama اجرا نمی‌شود؛ بنابراین حالت‌هایی که از مدل زبانی استفاده می‌کنند فعلاً متن "
                            "کلمه‌به‌کلمه را برمی‌گردانند. Ollama را اجرا کنید تا دوباره کار کند."},
    "n_model_missing": {"de": 'Das Sprachmodell "{model}" ist in Ollama nicht installiert. Installiere es mit: ollama pull {model}',
                        "en": 'The language model "{model}" is not installed in Ollama. Install it with: ollama pull {model}',
                        "fa": 'مدل زبانی "{model}" در Ollama نصب نیست. با این دستور نصب کنید: ollama pull {model}'},
    "n_key_unsupported": {"de": 'Die Taste "{key}" wird nicht unterstützt. Ich nutze {fallback}.',
                          "en": 'The key "{key}" is not supported. Using {fallback}.',
                          "fa": 'کلید "{key}" پشتیبانی نمی‌شود. از {fallback} استفاده می‌شود.'},
    # ---------------------------------------------------------------- nur macOS
    "n_mac_accessibility": {
        "de": "Bitte erlaube dem Diktiertool unter Systemeinstellungen > Datenschutz & Sicherheit > Bedienungshilfen "
              "den Zugriff. Erst dann erkennt es die Taste und kann Text einfügen.",
        "en": "Please allow the Dictation Tool under System Settings > Privacy & Security > Accessibility. "
              "Only then can it detect the key and paste text.",
        "fa": "لطفاً در System Settings > Privacy & Security > Accessibility به ابزار دیکته اجازه دسترسی بدهید. "
              "فقط در این صورت کلید را تشخیص می‌دهد و می‌تواند متن را درج کند."},
    "n_mac_accessibility_ok": {"de": "Danke! Halte jetzt {key} gedrückt und sprich.",
                               "en": "Thanks! Now hold {key} and speak.",
                               "fa": "ممنون! حالا {key} را نگه دارید و صحبت کنید."},
    "n_no_signal_mac": {"de": "Das Mikrofon liefert keinen Ton. Prüfe unter Systemeinstellungen > Datenschutz & "
                              "Sicherheit > Mikrofon, ob das Diktiertool zugreifen darf, und ob das Mikrofon "
                              "stummgeschaltet ist.",
                        "en": "The microphone delivers no sound. Check System Settings > Privacy & Security > "
                              "Microphone: the Dictation Tool must be allowed, and the microphone must not be muted.",
                        "fa": "میکروفون صدایی دریافت نمی‌کند. در System Settings > Privacy & Security > Microphone "
                              "بررسی کنید که ابزار دیکته اجازه دارد و میکروفون بی‌صدا نیست."},
    "n_already_running_mac": {"de": "Das Diktiertool läuft bereits. Du findest es als Mikrofon-Symbol oben rechts "
                                    "in der Menüleiste.",
                              "en": "The Dictation Tool is already running. You'll find it as a microphone icon "
                                    "at the top right of the menu bar.",
                              "fa": "ابزار دیکته از قبل در حال اجراست. آیکون میکروفون را بالا سمت راست در نوار منو "
                                    "پیدا می‌کنید."},
    "mic_no_default_mac": {"de": "Kein Standardmikrofon eingestellt. Bitte wähle unter Systemeinstellungen > Ton > "
                                 "Eingang ein Mikrofon aus.",
                           "en": "No default microphone is set. Please choose one under System Settings > Sound > Input.",
                           "fa": "میکروفون پیش‌فرض تنظیم نشده است. لطفاً در System Settings > Sound > Input یک "
                                 "میکروفون انتخاب کنید."},
    "s_mic_default_mac": {"de": "Standardmikrofon des Mac", "en": "Mac default microphone",
                          "fa": "میکروفون پیش‌فرض مک"},
    "s_autostart_mac": {"de": "Beim Anmelden starten", "en": "Start at login", "fa": "اجرا هنگام ورود به سیستم"},
    "n_autostart_error": {"de": "Autostart konnte nicht geändert werden: {err}",
                          "en": "Could not change autostart: {err}", "fa": "اجرای خودکار تغییر نکرد: {err}"},
    "n_copied_again": {"de": "Der letzte Text liegt wieder in der Zwischenablage.",
                       "en": "The last text is in the clipboard again.", "fa": "آخرین متن دوباره در کلیپ‌بورد است."},
    "n_no_text_yet": {"de": "Es gibt noch keinen Text.", "en": "There is no text yet.", "fa": "هنوز متنی وجود ندارد."},
    "n_max_length": {"de": "Die Aufnahme wurde nach {min} Minuten automatisch beendet.",
                     "en": "Recording was stopped automatically after {min} minutes.",
                     "fa": "ضبط پس از {min} دقیقه به‌طور خودکار متوقف شد."},
    "n_already_running": {"de": "Das Diktiertool läuft bereits. Du findest es als Mikrofon-Symbol im Infobereich der "
                                "Taskleiste (ggf. über den kleinen Pfeil ^ einblenden).",
                          "en": "The Dictation Tool is already running. You'll find it as a microphone icon in the "
                                "taskbar notification area (click the small arrow ^ if needed).",
                          "fa": "ابزار دیکته از قبل در حال اجراست. آیکون میکروفون را در ناحیه اعلان نوار وظیفه "
                                "پیدا می‌کنید (در صورت نیاز روی فلش کوچک ^ کلیک کنید)."},
    "n_crash": {"de": "Das Diktiertool wurde wegen eines Fehlers beendet:\n\n{err}\n\nDetails stehen in logs\\diktiertool.log.",
                "en": "The Dictation Tool stopped because of an error:\n\n{err}\n\nDetails are in logs\\diktiertool.log.",
                "fa": "ابزار دیکته به دلیل خطا بسته شد:\n\n{err}\n\nجزئیات در logs\\diktiertool.log است."},
    # ---------------------------------------------------------------- Fehler aus Modulen
    "mic_none": {"de": "Kein Mikrofon gefunden. Bitte schließe ein Mikrofon an und versuche es erneut.",
                 "en": "No microphone found. Please connect a microphone and try again.",
                 "fa": "میکروفونی پیدا نشد. لطفاً یک میکروفون وصل کنید و دوباره امتحان کنید."},
    "mic_no_default": {"de": "Kein Standardmikrofon eingestellt. Bitte wähle in den Windows-Soundeinstellungen ein Mikrofon aus.",
                       "en": "No default microphone is set. Please choose a microphone in the Windows sound settings.",
                       "fa": "میکروفون پیش‌فرض تنظیم نشده است. لطفاً در تنظیمات صدای ویندوز یک میکروفون انتخاب کنید."},
    "mic_open": {"de": "Das Mikrofon konnte nicht geöffnet werden. Ist es von einem anderen Programm belegt? ({err})",
                 "en": "The microphone could not be opened. Is another program using it? ({err})",
                 "fa": "میکروفون باز نشد. آیا برنامه دیگری از آن استفاده می‌کند؟ ({err})"},
    "llm_unreachable": {"de": "Ollama ist nicht erreichbar.", "en": "Ollama is not reachable.", "fa": "Ollama در دسترس نیست."},
    "llm_model_missing": {"de": 'Das Sprachmodell "{model}" ist in Ollama nicht installiert.',
                          "en": 'The language model "{model}" is not installed in Ollama.',
                          "fa": 'مدل زبانی "{model}" در Ollama نصب نیست.'},
    "llm_error": {"de": "Ollama meldet einen Fehler ({code}).", "en": "Ollama reported an error ({code}).",
                  "fa": "Ollama خطا گزارش داد ({code})."},
    "llm_empty": {"de": "Das Sprachmodell hat keinen Text geliefert.", "en": "The language model returned no text.",
                  "fa": "مدل زبانی متنی برنگرداند."},
    "asr_not_loaded": {"de": "Die Spracherkennung ist noch nicht geladen.", "en": "Speech recognition is not loaded yet.",
                       "fa": "تشخیص گفتار هنوز بارگذاری نشده است."},
    "asr_missing": {"de": 'Das Whisper-Modell "{name}" wurde im Ordner "models" nicht gefunden.',
                    "en": 'The Whisper model "{name}" was not found in the "models" folder.',
                    "fa": 'مدل Whisper با نام "{name}" در پوشه "models" پیدا نشد.'},
    "asr_invalid": {"de": 'Der Ordner "{name}" enthält kein gültiges Whisper-Modell.',
                    "en": 'The folder "{name}" does not contain a valid Whisper model.',
                    "fa": 'پوشه "{name}" مدل Whisper معتبری ندارد.'},
    "asr_failed": {"de": "Das Whisper-Modell konnte nicht geladen werden ({err}).",
                   "en": "The Whisper model could not be loaded ({err}).", "fa": "مدل Whisper بارگذاری نشد ({err})."},
    # ---------------------------------------------------------------- Einstellungsfenster
    "s_title": {"de": "Diktiertool – Einstellungen", "en": "Dictation Tool – Settings", "fa": "ابزار دیکته – تنظیمات"},
    "s_ui_lang": {"de": "Sprache der Oberfläche:", "en": "Interface language:", "fa": "زبان رابط کاربری:"},
    "s_key": {"de": "Push-to-Talk-Taste:", "en": "Push-to-talk key:", "fa": "کلید ضبط:"},
    "s_key_hint": {"de": "Taste gedrückt halten, sprechen, loslassen.", "en": "Hold the key, speak, release.",
                   "fa": "کلید را نگه دارید، صحبت کنید، رها کنید."},
    "s_capture": {"de": "Taste aufnehmen", "en": "Record key", "fa": "انتخاب با فشردن کلید"},
    "s_press_key": {"de": "Taste drücken …", "en": "Press a key …", "fa": "یک کلید را فشار دهید …"},
    "s_key_bad": {"de": "Nicht erlaubt – andere Taste", "en": "Not allowed – try another key", "fa": "مجاز نیست – کلید دیگری"},
    "s_mode": {"de": "Modus:", "en": "Mode:", "fa": "حالت:"},
    "s_lang": {"de": "Sprache (Spracherkennung):", "en": "Spoken language:", "fa": "زبان گفتار:"},
    "s_lang_auto": {"de": "Automatisch erkennen", "en": "Detect automatically", "fa": "تشخیص خودکار"},
    "s_target": {"de": "Zielsprache (Übersetzen):", "en": "Target language (Translate):", "fa": "زبان مقصد برای ترجمه:"},
    "s_mic": {"de": "Mikrofon:", "en": "Microphone:", "fa": "میکروفون:"},
    "s_mic_default": {"de": "Windows-Standardmikrofon", "en": "Windows default microphone", "fa": "میکروفون پیش‌فرض ویندوز"},
    "s_whisper": {"de": "Spracherkennung (Whisper):", "en": "Speech recognition (Whisper):", "fa": "تشخیص گفتار – Whisper:"},
    "s_whisper_hint": {"de": 'Weitere Modelle in den Ordner "models" legen.', "en": 'Put more models into the "models" folder.',
                       "fa": 'مدل‌های بیشتر را در پوشه "models" قرار دهید.'},
    "s_device": {"de": "Rechengerät:", "en": "Compute device:", "fa": "پردازنده:"},
    "dev_auto": {"de": "Automatisch (Grafikkarte, sonst CPU)", "en": "Automatic (graphics card, else CPU)",
                 "fa": "خودکار – کارت گرافیک، در غیر این صورت CPU"},
    "dev_gpu": {"de": "Grafikkarte", "en": "Graphics card", "fa": "کارت گرافیک"},
    "dev_cpu": {"de": "Prozessor (CPU)", "en": "Processor (CPU)", "fa": "پردازنده – CPU"},
    "s_llm": {"de": "Sprachmodell (Ollama):", "en": "Language model (Ollama):", "fa": "مدل زبانی – Ollama:"},
    "s_llm_hint": {"de": "Für alle Modi außer Wortgetreu.", "en": "Used by all modes except Verbatim.",
                   "fa": "برای همه حالت‌ها به جز کلمه‌به‌کلمه."},
    "s_llm_gpu": {"de": "Sprachmodell auf der Grafikkarte ausführen (eigener Ollama-Dienst, schneller)",
                  "en": "Run the language model on the graphics card (own Ollama service, faster)",
                  "fa": "اجرای مدل زبانی روی کارت گرافیک – سریع‌تر"},
    "s_autopaste": {"de": "Text direkt an der Cursorposition einfügen (alte Zwischenablage wird wiederhergestellt)",
                    "en": "Paste text at the cursor automatically (previous clipboard is restored)",
                    "fa": "درج خودکار متن در محل مکان‌نما – محتوای قبلی کلیپ‌بورد بازگردانده می‌شود"},
    "s_tones": {"de": "Ton bei Start und Ende der Aufnahme", "en": "Sound at start and end of recording",
                "fa": "پخش صدا در شروع و پایان ضبط"},
    "s_autostart": {"de": "Mit Windows starten", "en": "Start with Windows", "fa": "اجرا همراه با ویندوز"},
    "s_edit_modes": {"de": "Modi bearbeiten …", "en": "Edit modes …", "fa": "ویرایش حالت‌ها …"},
    "s_open_folder": {"de": "Ordner öffnen", "en": "Open folder", "fa": "باز کردن پوشه"},
    "s_cancel": {"de": "Abbrechen", "en": "Cancel", "fa": "انصراف"},
    "s_save": {"de": "Speichern", "en": "Save", "fa": "ذخیره"},
    "s_llm_missing_q": {"de": 'Das Sprachmodell "{model}" ist in Ollama nicht installiert. Trotzdem speichern?',
                        "en": 'The language model "{model}" is not installed in Ollama. Save anyway?',
                        "fa": 'مدل زبانی "{model}" در Ollama نصب نیست. با این حال ذخیره شود؟'},
}
