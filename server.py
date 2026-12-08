#!/usr/bin/env python3
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import threading
import time
import uuid
from pathlib import Path

from flask import Flask, jsonify, render_template, request

BASE = Path(__file__).resolve().parent
CFG = json.loads((BASE / "config.json").read_text(encoding="utf-8"))
for executable in ("tmux", "ttyd"):
    if not shutil.which(executable):
        raise SystemExit(executable + " is missing. Run ./setup.sh.")

MAX_TABS = min(max(int(CFG.get("max_tabs", 10)), 1), 10)
DEFAULT_TABS = min(max(int(CFG.get("default_tabs", 1)), 1), MAX_TABS)
DASH_PORT = int(CFG.get("dashboard_port", 8266))
TERM_PORT = int(CFG.get("terminal_port_start", 8270))
LOCK = threading.RLock()
TABS = {}
PORTS = set()


def detect_host():
    configured = CFG.get("host", "auto")
    if configured != "auto":
        return configured
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


HOST = detect_host()
app = Flask(__name__)
CSRF_TOKEN = secrets.token_urlsafe(32)


def safe_title(value):
    title = re.sub(r"[^A-Za-z0-9 _.-]", "", str(value or "Terminal")).strip()
    return (title or "Terminal")[:28]


def public_tab(tab):
    return {
        "id": tab["id"],
        "title": tab["title"],
        "url": "http://%s:%s" % (HOST, tab["port"]),
    }


def csrf_valid():
    supplied = request.headers.get("X-CSRF-Token", "")
    return secrets.compare_digest(supplied, CSRF_TOKEN)


def stop_process(process):
    if process.poll() is not None:
        return
    try:
        process.terminate()
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        try:
            process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
    except OSError:
        pass


def create_tab(title="Terminal"):
    with LOCK:
        if len(TABS) >= MAX_TABS:
            raise ValueError("Maximum number of tabs reached.")
        port = next((p for p in range(TERM_PORT, TERM_PORT + MAX_TABS) if p not in PORTS), None)
        if port is None:
            raise ValueError("No terminal port is available.")
        tab_id = uuid.uuid4().hex[:10]
        tmux_name = "goofy_" + tab_id
        command = [
            "ttyd", "-i", HOST, "-p", str(port),
            "-W", "tmux", "new-session", "-A", "-s", tmux_name,
        ]
        try:
            process = subprocess.Popen(
                command, cwd=str(BASE), stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError as exc:
            raise RuntimeError("Could not start ttyd: " + str(exc)) from exc

        deadline = time.monotonic() + 8.0
        ready = False
        while time.monotonic() < deadline:
            if process.poll() is not None:
                raise RuntimeError("ttyd exited during startup. Check that the terminal port is free.")
            try:
                with socket.create_connection((HOST, port), timeout=0.2):
                    ready = True
                    break
            except OSError:
                time.sleep(0.1)
        if not ready:
            stop_process(process)
            raise RuntimeError("ttyd did not become ready. Check the port and Termux installation.")

        PORTS.add(port)
        TABS[tab_id] = {
            "id": tab_id, "title": safe_title(title), "port": port,
            "tmux": tmux_name, "process": process,
        }
        return public_tab(TABS[tab_id])


def close_tab(tab_id):
    with LOCK:
        tab = TABS.pop(tab_id, None)
        if not tab:
            return False
        try:
            subprocess.run(
                ["tmux", "kill-session", "-t", tab["tmux"]],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3,
            )
        except (OSError, subprocess.SubprocessError):
            pass
        stop_process(tab["process"])
        PORTS.discard(tab["port"])
        return True


@app.after_request
def security_headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def home():
    return render_template("index.html", csrf_token=CSRF_TOKEN, max_tabs=MAX_TABS)


@app.before_request
def protect_api():
    if request.path.startswith("/api/") and request.method in ("POST", "PATCH", "DELETE"):
        if not csrf_valid():
            return jsonify(error="Invalid request token. Reload the dashboard."), 403


@app.get("/api/tabs")
def list_tabs():
    with LOCK:
        return jsonify(tabs=[public_tab(tab) for tab in TABS.values()], max_tabs=MAX_TABS)


@app.post("/api/tabs")
def add_tab():
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(tab=create_tab(data.get("title", "Terminal"))), 201
    except (ValueError, OSError, RuntimeError) as exc:
        return jsonify(error=str(exc)), 400


@app.patch("/api/tabs/<tab_id>")
def rename_tab(tab_id):
    data = request.get_json(silent=True) or {}
    with LOCK:
        tab = TABS.get(tab_id)
        if not tab:
            return jsonify(error="Terminal tab not found."), 404
        tab["title"] = safe_title(data.get("title"))
        return jsonify(tab=public_tab(tab))


@app.delete("/api/tabs/<tab_id>")
def delete_tab(tab_id):
    with LOCK:
        if tab_id not in TABS:
            return jsonify(error="Terminal tab not found."), 404
        is_last_tab = len(TABS) == 1

    if not close_tab(tab_id):
        return jsonify(error="Terminal tab not found."), 404

    if is_last_tab:
        try:
            replacement = create_tab("Terminal")
        except (ValueError, OSError, RuntimeError) as exc:
            return jsonify(error="Terminal closed, but a replacement could not start: " + str(exc)), 500
        return jsonify(ok=True, replacement=replacement)

    return jsonify(ok=True)


def cleanup():
    for tab_id in list(TABS):
        close_tab(tab_id)


if __name__ == "__main__":
    try:
        for _ in range(DEFAULT_TABS):
            create_tab()
        print("\nGoofyTerminal dashboard: http://%s:%s" % (HOST, DASH_PORT))
        print("LAN use only. Terminal ports: %d-%d. Press Ctrl+C to stop.\n" %
              (TERM_PORT, TERM_PORT + MAX_TABS - 1))
        app.run(host=HOST, port=DASH_PORT, debug=False, threaded=True, use_reloader=False)
    except KeyboardInterrupt:
        pass
    finally:
        cleanup()
