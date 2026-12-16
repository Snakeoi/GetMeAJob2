import os
import platform
import shutil
import subprocess
from pathlib import Path


def _store_cli() -> Path | None:
    """Ask Windows for the current package instead of hardcoding its version."""
    try:
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command",
             "[Console]::OutputEncoding = [Text.Encoding]::UTF8; "
             "(Get-AppxPackage -Name OpenAI.Codex).InstallLocation"],
            capture_output=True, encoding="utf-8-sig", errors="replace", timeout=5,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    location = result.stdout.strip()
    if result.returncode == 0 and location:
        return Path(location) / "app/resources/codex.exe"
    return None


def find_codex() -> str:
    if override := os.environ.get("GETMEAJOB_CODEX_EXECUTABLE"):
        return override
    system = platform.system()
    if system == "Darwin":
        for relative in ("codex-cli/CodexCLI.app/Contents/MacOS/codex", "codex"):
            for app in ("ChatGPT", "Codex"):
                path = Path(f"/Applications/{app}.app/Contents/Resources") / relative
                if path.is_file() and os.access(path, os.X_OK):
                    return str(path)
    elif system == "Windows":
        runtime = os.environ.get("CODEX_APP_RUNTIME_CLI_PATH")
        if runtime and Path(runtime).is_file():
            return runtime
        if cli := shutil.which("codex.exe"):
            return cli
        bundled = _store_cli()
        if bundled and bundled.is_file():
            return str(bundled)
        if shim := shutil.which("codex.cmd"):
            return shim
    return "codex"
