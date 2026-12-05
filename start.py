
#!/data/data/com.termux/files/usr/bin/python

import os
import subprocess
import sys
from pathlib import Path

PROJECT_DIR = Path("/storage/emulated/0/terminal")
ENV_FILE = PROJECT_DIR / ".env"

if not ENV_FILE.is_file():
    sys.exit("Run setup.sh first. Missing .env")

for command in ("ttyd", "tmux"):
    if subprocess.run(
        ["which", command],
        capture_output=True
    ).returncode != 0:
        sys.exit(f"Missing {command}. Run setup.sh.")

# Load .env
for line in ENV_FILE.read_text().splitlines():
    line = line.strip()
    if not line or line.startswith("#") or "=" not in line:
        continue

    key, value = line.split("=", 1)
    os.environ[key.strip()] = value.strip().strip('"').strip("'")

if not os.environ.get("GT_USER") or not os.environ.get("GT_PASSWORD"):
    sys.exit("Credentials missing in .env")

os.chdir(PROJECT_DIR)
os.execv(
    sys.executable,
    [sys.executable, str(PROJECT_DIR / "server.py")]
)
