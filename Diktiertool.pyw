"""Diktiertool – lokales Push-to-Talk-Diktat für Windows und macOS."""
import os
import sys

# Nach der Einrichtung nie etwas aus dem Internet laden
os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["OPENVINO_TELEMETRY"] = "0"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    if "--einstellungen" in sys.argv:
        from diktat.settings_ui import run
        run()
    else:
        from diktat.app import main
        main()
