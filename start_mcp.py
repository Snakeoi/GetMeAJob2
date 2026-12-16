"""Start the project MCP server with its own virtual environment."""
import os
import subprocess
from pathlib import Path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not python.is_file():
        raise SystemExit("Brak .venv w katalogu GetMeAJob. Wykonaj instalację z README.md.")
    raise SystemExit(subprocess.call([str(python), "-m", "getmeajob", "--mcp"], cwd=root))
