#!/data/data/com.termux/files/usr/bin/bash
set -eo pipefail
PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

if ! command -v pkg >/dev/null 2>&1; then
  echo "This script must be run inside Termux."
  exit 1
fi

echo "[1/3] Installing Termux packages..."
pkg update -y
pkg install -y python tmux ttyd

echo "[2/3] Installing Python requirements..."
# Termux manages pip through its package manager. Do not upgrade pip with pip.
python -m pip install -r requirements.txt

echo "[3/3] Passwordless setup; no credentials required."
mkdir -p sessions
chmod 700 sessions
echo "Setup complete. Start with ./start.sh"
