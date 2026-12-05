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

echo "[3/3] Setting up dashboard credentials..."
if [ ! -f .env ]; then
  read -r -p "Dashboard username [admin]: " GT_USER
  if [ -z "$GT_USER" ]; then GT_USER="admin"; fi
  while true; do
    read -r -s -p "Create a password (at least 1 character; no maximum): " GT_PASSWORD
    echo
    PASS_LEN=$(printf %s "$GT_PASSWORD" | python -c 'import sys; print(len(sys.stdin.read()))')
    if [ "$PASS_LEN" -ge 1 ]; then break; fi
    echo "Password must contain at least 1 character."
  done
  umask 077
  printf 'GT_USER=%q\nGT_PASSWORD=%q\n' "$GT_USER" "$GT_PASSWORD" > .env
  chmod 600 .env
else
  echo ".env already exists; existing credentials were kept."
fi

mkdir -p sessions
chmod 700 sessions
echo "Setup complete. Start with ./start.sh"
