# GoofyTerminal

GoofyTerminal is a lightweight browser-based terminal dashboard for Termux. It uses Flask for the dashboard, tmux for persistent shell sessions, and ttyd to display each terminal in the browser.

## Features

- Login-protected dashboard.
- Independent terminal tabs backed by tmux.
- Add, switch, rename and close tabs.
- Starts with 1 tab; supports up to 10 tabs.
- Browser refresh/close does not terminate tmux sessions while the server is running.
- Active sessions are temporary and end when the Termux server/device restarts.
- Responsive dark interface.

## Requirements

- Android with Termux.
- A trusted Wi-Fi network shared by the Android device and the browser device.
- Internet access during initial package installation.

## Installation

Run these commands in Termux:

```bash
pkg update && pkg upgrade -y
pkg install git -y
git clone https://github.com/MrGoofy0/terminal.git
cd terminal
chmod +x setup.sh start.sh
./setup.sh
```

During setup, enter a dashboard username and create a password of at least 1 character. There is no configured maximum password length. Credentials are stored in the local `.env` file. That file is excluded from Git and must never be uploaded.

## Start

```bash
./start.sh
```

Termux prints the dashboard URL and local Wi-Fi address. Open the printed URL in a browser on a device connected to the same Wi-Fi network.

Press `Ctrl+C` in Termux to stop the server.

## Terminal authentication

Each ttyd terminal has its own HTTP Basic Authentication prompt. Use the same username and password created during setup when the browser asks for terminal credentials.

## Configuration

Edit `config.json`:

| Setting | Default | Meaning |
|---|---:|---|
| host | auto | Detect the device's Wi-Fi IPv4 address |
| dashboard_port | 8266 | Dashboard port |
| terminal_port_start | 8270 | First ttyd port |
| default_tabs | 1 | Number of tabs created at startup |
| max_tabs | 10 | Maximum simultaneous tabs |

Keep the maximum at 10 or lower on devices with limited memory.

## Security

- This project is designed for a trusted private Wi-Fi network only.
- Do not expose it to the public Internet, use a public tunnel, or configure router port forwarding.
- Anyone with dashboard and terminal credentials can execute commands as the Termux app user.
- HTTP traffic is not encrypted. Do not use this on public or untrusted Wi-Fi.
- Use a unique strong password and keep `.env` private.
- Keep Termux running. Android battery management may stop background processes.

## Troubleshooting

- **Missing ttyd/tmux:** run `./setup.sh` again.
- **Dashboard does not open:** check that both devices use the same Wi-Fi and use the exact IP/port printed in Termux.
- **Terminal asks for credentials:** enter the same username/password created during setup.
- **Terminal tab fails to load:** check that ports 8270–8279 are available on your local network.
- **Forgot password:** stop the server, remove the local `.env`, run `./setup.sh` again and create new credentials.
- **Login form expired:** reload the login page and submit the form again.
- **ttyd fails to start:** check that ports 8270–8279 are free and run `pkg install ttyd tmux -y`.

## Project structure

```text
GoofyTerminal/
├── setup.sh
├── start.sh
├── server.py
├── requirements.txt
├── config.json
├── templates/
│   └── index.html
├── static/
│   ├── style.css
│   └── app.js
└── sessions/
    └── .gitkeep
```

No license has been added yet.
