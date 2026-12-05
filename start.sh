#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -f .env ]; then echo "Run ./setup.sh first."; exit 1; fi
command -v ttyd >/dev/null && command -v tmux >/dev/null || { echo "Missing ttyd/tmux. Run ./setup.sh."; exit 1; }
set -a
. ./.env
set +a
if [ -z "$GT_USER" ] || [ -z "$GT_PASSWORD" ]; then echo "Credentials missing in .env"; exit 1; fi
exec python server.py
