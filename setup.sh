#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")"
pkg update -y
pkg install -y python tmux ttyd iproute2
python -m pip install -r requirements.txt
if [ ! -f .env ]; then
  read -r -p "Dashboard username [admin]: " GT_USER
  if [ -z "$GT_USER" ]; then GT_USER=admin; fi
  while true; do
    read -r -s -p "Create a strong password (minimum 12 characters): " GT_PASSWORD
    echo
    PASS_LEN=$(printf %s "$GT_PASSWORD" | wc -c)
    if [ "$PASS_LEN" -ge 12 ]; then break; fi
    echo "Password must be at least 12 characters."
  done
  umask 077
  printf 'GT_USER=%q\nGT_PASSWORD=%q\n' "$GT_USER" "$GT_PASSWORD" > .env
  chmod 600 .env
else
  echo ".env already exists; keeping current credentials."
fi
echo "Setup complete. Run ./start.sh"
