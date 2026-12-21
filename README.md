# Diktiertool – local push-to-talk dictation for Windows and macOS

> **Deutsch:** Taste gedrückt halten, sprechen, loslassen – der Text landet in der Zwischenablage.
> Alles läuft lokal (Whisper + Ollama), ohne Cloud, ohne API-Key, nach der Einrichtung ohne Internet.
> Einrichtung: Windows → `Setup-Windows.bat` doppelklicken, Mac → `Setup-Mac.command` doppelklicken.
> Bedienung: [ANLEITUNG.md](ANLEITUNG.md) · English: [GUIDE_EN.md](GUIDE_EN.md) · فارسی: [GUIDE_FA.md](GUIDE_FA.md)

Hold a key, speak, release. A moment later the text is in your clipboard (or pasted at the cursor).
Everything runs on your own computer: speech recognition with **Whisper large-v3-turbo**, optional
clean-up with a local language model in **Ollama** (Gemma 4). No cloud, no account, no API key, and no
internet once the models are downloaded.

| | Windows 10/11 | macOS 13+ (Apple Silicon) |
|---|---|---|
| Status | tested | **untested** (written without access to a Mac) |
| Speech recognition | OpenVINO (Intel GPU or any CPU), faster-whisper (NVIDIA) | MLX on the Mac's GPU (Intel Macs: faster-whisper on CPU) |
| Language model | Ollama, own GPU-accelerated instance (Vulkan) | Ollama (Metal) |
| Icon | system tray | menu bar |
| Default key | F9 | Right Option (⌥) |

**Modes:** Verbatim · Smoothed (default: removes filler words, fixes grammar) · Formal · Bullet points ·
Translate (into a chosen target language) · Email. All prompts live in [`modi.yaml`](modi.yaml) and can be edited.
**Interface languages:** German, English, Persian (right-to-left).

## Requirements

- **Windows:** Windows 10 or 11, 16 GB RAM recommended, ~13 GB free disk (Python packages ~1.5 GB, Whisper ~1 GB, Gemma 4 ~10 GB).
- **macOS:** Apple Silicon (M1 or newer) recommended, 16 GB RAM or more, ~12 GB free disk.
  With less than 24 GB RAM the setup picks the smaller `gemma4:e2b` (~7 GB) so the Mac stays responsive.
- Internet only during setup.

## Installation

### Windows

1. Download the repository (green **Code** button > *Download ZIP*, then unzip; or `git clone`). Put it in a
   permanent place, e.g. `Documents\Diktiertool` – the tool runs from this folder.
2. Double-click **`Setup-Windows.bat`**. It
   - finds Python 3.10+ (or offers to install Python 3.13 with winget),
   - creates a private Python environment in `.venv` and installs the packages,
   - offers to install **Ollama** with winget if it is missing,
   - downloads the Whisper model and the language model (one time),
   - creates a **Diktiertool** shortcut on the desktop and runs a self-test.
3. Start **Diktiertool** from the desktop. A microphone icon appears in the tray (maybe behind the **^** arrow).
   Hold **F9**, speak, release, paste with **Ctrl+V**.

If Windows SmartScreen warns about the `.bat` file: *More info > Run anyway* (it only runs the PowerShell script
`scripts\setup_windows.ps1`, which you can read first).

### macOS

1. Get the repository into a permanent place, e.g. `~/Diktiertool`. Prefer `git clone` (or let Claude do it).
   If you downloaded a ZIP instead, run the setup from Terminal as shown below, because Finder may block
   double-clicking downloaded scripts.
2. Double-click **`Setup-Mac.command`**, or in Terminal:
   ```bash
   cd ~/Diktiertool && chmod +x Setup-Mac.command && ./Setup-Mac.command
   ```
   It installs [uv](https://docs.astral.sh/uv/) (Python manager) if needed, creates `.venv` with Python 3.12,
   installs the packages (MLX Whisper, PyObjC, …), installs **Ollama** if missing (Homebrew or the official
   download), downloads the models, creates **`~/Applications/Diktiertool.app`** and runs a self-test.
3. Open **Diktiertool** from `~/Applications`. The microphone icon appears in the **menu bar**.
   - macOS asks for **microphone** access → *Allow*.
   - Then turn on **Diktiertool** under *System Settings > Privacy & Security > Accessibility*
     (needed to see the push-to-talk key and to paste). The tool notices it within a few seconds.
4. Hold **Right Option (⌥)** for a quarter second, speak, release, paste with **Cmd+V**.

## Usage

- **Hold the key → speak → release.** Short tones mark start and end. Icon colours: grey = loading,
  green = ready, red = recording, orange = processing.
- Right-click (Windows) / click (Mac) the icon for: mode, target language, auto-paste, copy last text,
  settings, edit modes, interface language, guide, quit.
- All settings are in one window (*Settings*) and stored in `einstellungen.yaml` (created on first start, not part
  of the repository). Changes apply immediately.
- Allowed keys: Windows F1–F24, Pause, Scroll Lock, Insert, Menu, Right Ctrl, Alt Gr ·
  macOS Right Option, Right Command, Right Control, Fn, F1–F20. Modifier keys start recording after a short hold,
  so normal shortcuts like Alt Gr+Q (@) or ⌥+E (€) keep working.

## Updating

```bash
git pull
```
then run the setup again (it skips everything that is already there). Your `einstellungen.yaml` and your edited
`modi.yaml` stay; if `git pull` complains about `modi.yaml`, keep a copy of your version first.

## Uninstall

Quit the tool (icon > Quit), turn off autostart in the settings, then delete the folder and the shortcut
(Windows: desktop shortcut · Mac: `~/Applications/Diktiertool.app`). Models downloaded by Ollama can be removed
with `ollama rm gemma4`.

## Privacy

- Audio and text never leave the computer. The log file (`logs/diktiertool.log`) records durations and errors,
  never the dictated text.
- After setup the tool sets the Hugging Face libraries to offline mode; on Windows the private Ollama instance
  is started with an unreachable proxy, so it cannot reach the internet either.
- Nothing personal is stored in this repository: settings, models, logs and caches are excluded by `.gitignore`.

## Project layout

```
Diktiertool.pyw          entry point (python Diktiertool.pyw; --einstellungen opens the settings window)
install.py               downloads models, writes settings, creates shortcut/app, self-test
Setup-Windows.bat        → scripts/setup_windows.ps1
Setup-Mac.command        macOS setup (bash)
requirements-*.txt       Python packages per platform
modi.yaml                modes and their prompts (editable)
diktat/                  the application
  app.py                 tray/menu-bar app, recording, processing
  asr.py                 Whisper (OpenVINO / faster-whisper / MLX)
  llm.py                 Ollama client and private GPU instance
  hotkey_win.py, hotkey_mac.py, clipboard_win.py, clipboard_mac.py, osdep.py   platform specifics
  settings_ui.py         settings window (Tk), i18n.py texts in de/en/fa
tests/                   test scripts (bring your own WAV files, see below)
```

## For Claude (or another assistant) setting this up for someone

Follow these steps on the user's machine and report back in the user's language.

1. **Clone** into a permanent folder the user agrees on, e.g. `~/Diktiertool` (Mac) or
   `%USERPROFILE%\Documents\Diktiertool` (Windows): `git clone <repo-url> <folder>`.
2. **Run the setup non-interactively** from that folder:
   - Windows (PowerShell): `powershell -ExecutionPolicy Bypass -File scripts\setup_windows.ps1 -Yes -NoStart`
   - macOS (bash): `./Setup-Mac.command --yes`
   `-Yes`/`--yes` answers the setup's own questions (install Python/Ollama) with yes – only use it after the user
   agreed to installing those. The downloads are large (Whisper ~1–1.6 GB, language model ~7–10 GB): tell the
   user before starting. The setup prints `==>` lines per step and ends with "Einrichtung fertig" / "Setup finished".
3. **Check the self-test output** near the end: `OK: Whisper läuft auf …` and `OK (… s): <smoothed sentence>`.
   If Ollama is missing or not running, the tool still works in *Verbatim* mode; tell the user.
4. **Start the tool:** Windows `explorer.exe Diktiertool.lnk` (in the folder) · macOS `open ~/Applications/Diktiertool.app`.
5. **macOS permissions need the user's hands:** ask them to allow the microphone prompt and to enable
   *Diktiertool* under *System Settings > Privacy & Security > Accessibility*. You cannot click these for them.
   If the key does nothing, this permission is missing; if recordings are silent, the microphone permission is.
6. **Verify:** ask the user to hold the key, say a sentence with filler words ("äh, also …"), release, and paste.
   `logs/diktiertool.log` should show lines like `Aufnahme: 3.2 s, Pegel 0.21`, `Erkannt (de, …)` and
   `Sprachmodell (gemma4) in 1.8 s`.
7. **Settings** are in `einstellungen.yaml` (commented, live-reloaded). Useful keys: `oberflaeche` (de/en/fa),
   `taste`, `modus`, `sprache` (auto or e.g. `fa` to force Persian recognition), `zielsprache`, `auto_einfuegen`.
8. Troubleshooting: Windows → `logs\diktiertool.log` and `logs\ollama-dienst.log`; macOS → `logs/diktiertool.log`,
   and run `.venv/bin/python Diktiertool.pyw` in Terminal to see errors directly (note: started this way,
   Terminal needs the microphone/Accessibility permissions instead of the app).

## Tests

`tests/` contains scripts used during development (Windows): `test_modi.py` runs every mode on a WAV file without
the tray app (`--ohne-ollama` simulates a missing language model), `e2e_test.py` drives the running app.
They expect German speech samples as 16 kHz mono WAV in `tests/` (e.g. `test_de.wav`), which are not included.
