"""Verknüpfungen und Autostart (Windows: .lnk-Dateien, macOS: kleine App + LaunchAgent)."""
from __future__ import annotations

import os
import plistlib
import stat
import subprocess
from pathlib import Path

from .config import ASSETS_DIR, ROOT
from .osdep import IS_MAC

APP_NAME = "Diktiertool"
MAC_BUNDLE_ID = "local.diktiertool"


# ------------------------------------------------------------------ Windows
def _pythonw() -> Path:
    return ROOT / ".venv" / "Scripts" / "pythonw.exe"


def create_shortcut(lnk_path: Path, args: str = "") -> None:
    import win32com.client

    shell = win32com.client.Dispatch("WScript.Shell")
    sc = shell.CreateShortCut(str(lnk_path))
    sc.TargetPath = str(_pythonw())
    sc.Arguments = f'"{ROOT / "Diktiertool.pyw"}" {args}'.strip()
    sc.WorkingDirectory = str(ROOT)
    sc.IconLocation = str(ASSETS_DIR / "diktiertool.ico")
    sc.Description = "Lokales Diktier-Tool (Taste halten und sprechen)"
    sc.Save()


def startup_link() -> Path:
    return Path(os.environ["APPDATA"]) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / f"{APP_NAME}.lnk"


# ------------------------------------------------------------------ macOS
def mac_app_path() -> Path:
    return Path.home() / "Applications" / f"{APP_NAME}.app"


def create_mac_app() -> Path:
    """Erzeugt ~/Applications/Diktiertool.app, ein kleines Startprogramm für das Tool.

    Über die App fragt macOS nach Mikrofon und Bedienungshilfen und zeigt dabei den Namen "Diktiertool".
    """
    app = mac_app_path()
    contents = app / "Contents"
    (contents / "MacOS").mkdir(parents=True, exist_ok=True)
    (contents / "Resources").mkdir(exist_ok=True)
    info = {
        "CFBundleName": APP_NAME,
        "CFBundleDisplayName": APP_NAME,
        "CFBundleIdentifier": MAC_BUNDLE_ID,
        "CFBundleExecutable": APP_NAME,
        "CFBundlePackageType": "APPL",
        "CFBundleShortVersionString": "1.0",
        "CFBundleVersion": "1",
        "CFBundleIconFile": "diktiertool.icns",
        "LSUIElement": True,  # nur Menüleiste, kein Dock-Symbol
        "LSMinimumSystemVersion": "12.0",
        "NSMicrophoneUsageDescription": "Das Diktiertool nimmt deine Stimme auf, solange du die Taste hältst. "
                                        "Alles bleibt auf diesem Mac.",
        "NSAppleEventsUsageDescription": "Für Mitteilungen des Diktiertools.",
    }
    with open(contents / "Info.plist", "wb") as f:
        plistlib.dump(info, f)
    python = ROOT / ".venv" / "bin" / "python"
    launcher = contents / "MacOS" / APP_NAME
    launcher.write_text(
        "#!/bin/bash\n"
        f'cd "{ROOT}"\n'
        f'exec "{python}" "{ROOT / "Diktiertool.pyw"}" "$@"\n', encoding="utf-8")
    launcher.chmod(launcher.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    icns = ASSETS_DIR / "diktiertool.icns"
    if icns.exists():
        (contents / "Resources" / "diktiertool.icns").write_bytes(icns.read_bytes())
    # lokal signieren, damit macOS die Berechtigungen der App zuordnen kann
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)], capture_output=True)
    return app


def _launch_agent() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{MAC_BUNDLE_ID}.plist"


# ------------------------------------------------------------------ gemeinsam
def set_autostart(enabled: bool) -> None:
    if IS_MAC:
        agent = _launch_agent()
        if enabled:
            app = mac_app_path()
            if not app.exists():
                create_mac_app()
            agent.parent.mkdir(parents=True, exist_ok=True)
            with open(agent, "wb") as f:
                plistlib.dump({"Label": MAC_BUNDLE_ID, "ProgramArguments": ["/usr/bin/open", "-a", str(app)],
                               "RunAtLoad": True}, f)
        elif agent.exists():
            agent.unlink()
        return
    link = startup_link()
    if enabled:
        create_shortcut(link)
    elif link.exists():
        link.unlink()


def autostart_enabled() -> bool:
    return _launch_agent().exists() if IS_MAC else startup_link().exists()
