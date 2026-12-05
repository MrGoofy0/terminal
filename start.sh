#!/data/data/com.termux/files/usr/bin/bash
set -eo pipefail

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$PROJECT_DIR"

if [ ! -f .env ]; then
  echo "Credentials are not configured. Run ./setup.sh first."
  exit 1
fi

for command in python tmux ttyd; do
  if ! command -v "$command" >/dev/null 2>&1; then
    echo "Missing $command. Run ./setup.sh."
    exit 1
  fi
done

set -a
. ./.env
set +a

if [ -z "$GT_USER" ] || [ -z "$GT_PASSWORD" ]; then
  echo "GT_USER or GT_PASSWORD is missing from .env. Run ./setup.sh."
  exit 1
fi

exec python server.py
