#!/bin/bash
# Doppelklick im Finder: richtet das Diktiertool ein / Double-click in Finder: sets up the dictation tool
# Im Terminal:  ./Setup-Mac.command [--yes] [--kein-test]
set -euo pipefail
cd "$(dirname "$0")"
ROOT="$(pwd)"

YES=0; INSTALL_ARGS=()
for a in "$@"; do
  case "$a" in
    --yes|-y) YES=1 ;;
    --kein-test|--no-test) INSTALL_ARGS+=(--kein-test) ;;
  esac
done

say() { printf '\n\033[36m==> %s\033[0m\n    %s\n' "$1" "${2:-}"; }
ask() { [ "$YES" = 1 ] && return 0; read -r -p "$1 [J/n] (Y/n) " r; [[ -z "$r" || "$r" =~ ^[jJyY] ]]; }

if [ "$(uname -s)" != "Darwin" ]; then echo "Dieses Skript ist nur für macOS."; exit 1; fi
ARCH="$(uname -m)"
if [ "$ARCH" != "arm64" ]; then
  say "Hinweis: Intel-Mac erkannt. Die Spracherkennung läuft dann auf dem Prozessor und ist langsamer." \
      "Note: Intel Mac detected; speech recognition will run on the CPU and be slower."
fi

# ------------------------------------------------------------------ uv (Python-Verwaltung)
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! command -v uv >/dev/null 2>&1; then
  say "Installiere uv (lädt Python und Pakete) von astral.sh ..." "Installing uv (fetches Python and packages) ..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

# ------------------------------------------------------------------ Python-Umgebung
if [ ! -x .venv/bin/python ]; then
  say "Lege die Python-Umgebung an (Python 3.12) ..." "Creating the Python environment (Python 3.12) ..."
  uv venv --python 3.12 .venv
fi
say "Installiere die Python-Pakete (einmalig, einige Minuten) ..." "Installing Python packages (one time, a few minutes) ..."
uv pip install --python .venv/bin/python -r requirements-mac.txt

# ------------------------------------------------------------------ Ollama
has_ollama() {
  [ -d /Applications/Ollama.app ] || [ -d "$HOME/Applications/Ollama.app" ] || command -v ollama >/dev/null 2>&1
}
if ! has_ollama; then
  say "Ollama (lokale Sprachmodelle) ist nicht installiert." "Ollama (local language models) is not installed."
  if ask "Ollama jetzt installieren? / Install Ollama now?"; then
    if command -v brew >/dev/null 2>&1; then
      brew install --cask ollama
    else
      TMP="$(mktemp -d)"
      curl -L -o "$TMP/Ollama.zip" https://ollama.com/download/Ollama-darwin.zip
      DEST=/Applications; [ -w "$DEST" ] || { DEST="$HOME/Applications"; mkdir -p "$DEST"; }
      ditto -x -k "$TMP/Ollama.zip" "$DEST"
      rm -rf "$TMP"
    fi
  else
    echo "Ohne Ollama funktioniert nur der Modus Wortgetreu. Download: https://ollama.com/download"
  fi
fi
if has_ollama && ! curl -s -m 2 http://127.0.0.1:11434/api/version >/dev/null; then
  open -a Ollama 2>/dev/null || true
  for _ in $(seq 1 30); do curl -s -m 1 http://127.0.0.1:11434/api/version >/dev/null && break; sleep 1; done
fi

# ------------------------------------------------------------------ Modelle, Einstellungen, App
.venv/bin/python install.py ${INSTALL_ARGS[@]+"${INSTALL_ARGS[@]}"}

if ask "Diktiertool jetzt starten? / Start the dictation tool now?"; then
  open "$HOME/Applications/Diktiertool.app"
fi
