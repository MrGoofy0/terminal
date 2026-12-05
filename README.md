# GoofyTerminal

Termux browser terminal dashboard for a trusted private Wi-Fi network.

Install: clone this repository, enter its folder, run chmod +x setup.sh start.sh, then ./setup.sh.
Start with ./start.sh and open the LAN address printed in Termux (port 8266).

Starts with one tmux-backed terminal tab; maximum 10. Browser refresh does not end tmux sessions. Closing a tab ends that session. Device restart ends all active sessions. Credentials are stored locally in .env, which is ignored by Git. Do not expose this service using a public tunnel or router port forwarding. Keep Termux running; Android battery management may stop background processes.
