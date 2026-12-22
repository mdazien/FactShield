import os
import subprocess
import sys
import time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "backend" if (ROOT / "backend" / "main.py").exists() else ROOT
APP_PATH = ROOT / "frontend" / "app.py" if (ROOT / "frontend" / "app.py").exists() else ROOT / "app.py"

if not (BACKEND_DIR / "main.py").exists():
    sys.exit(f"ERROR: Could not find main.py in '{ROOT}' or '{ROOT / 'backend'}'.")
if not APP_PATH.exists():
    sys.exit(f"ERROR: Could not find app.py in '{ROOT}' or '{ROOT / 'frontend'}'.")

port = os.getenv("PORT", "8501")

backend = subprocess.Popen(
    [sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "8000"],
    cwd=str(BACKEND_DIR),
)

for _ in range(30):
    if backend.poll() is not None:
        sys.exit(f"ERROR: Backend exited early with code {backend.returncode}.")
    try:
        if requests.get("http://127.0.0.1:8000/api/v1/health", timeout=0.5).status_code == 200:
            break
    except requests.RequestException:
        time.sleep(0.5)

frontend = subprocess.Popen(
    [
        sys.executable, "-m", "streamlit", "run", str(APP_PATH),
        "--server.port", port,
        "--server.address", "0.0.0.0",
        "--server.headless", "true",
    ],
    cwd=str(APP_PATH.parent),
)

try:
    while True:
        if backend.poll() is not None:
            frontend.terminate()
            sys.exit(backend.returncode or 1)
        if frontend.poll() is not None:
            backend.terminate()
            sys.exit(frontend.returncode or 1)
        time.sleep(1)
except KeyboardInterrupt:
    frontend.terminate()
    backend.terminate()