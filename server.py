import json, os, re, secrets, socket, subprocess, threading, uuid
from pathlib import Path
from functools import wraps
from flask import Flask, jsonify, redirect, render_template, request, session, url_for

CFG = json.loads((Path(__file__).parent / "config.json").read_text())
USER, PASSWORD = os.environ.get("GT_USER", ""), os.environ.get("GT_PASSWORD", "")
if not USER or not PASSWORD:
    raise SystemExit("Run ./setup.sh to configure credentials.")
MAX_TABS = min(max(int(CFG.get("max_tabs", 10)), 1), 10)
DEFAULT_TABS = min(max(int(CFG.get("default_tabs", 1)), 1), MAX_TABS)
DASH_PORT, TERM_PORT = int(CFG.get("dashboard_port", 8266)), int(CFG.get("terminal_port_start", 8270))
app = Flask(__name__)
app.secret_key = os.environ.get("GT_SECRET_KEY") or secrets.token_hex(32)
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Strict")
tabs, ports, lock = {}, set(), threading.RLock()

def get_host():
    if CFG.get("host", "auto") != "auto": return CFG["host"]
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("1.1.1.1", 80))
        return s.getsockname()[0]
    except OSError: return "127.0.0.1"
    finally: s.close()
HOST = get_host()

def auth(fn):
    @wraps(fn)
    def wrapped(*a, **kw):
        if not session.get("ok"):
            return (jsonify(error="Login required"), 401) if request.path.startswith("/api/") else redirect(url_for("login"))
        return fn(*a, **kw)
    return wrapped

def title_clean(v):
    v = re.sub(r"[^A-Za-z0-9 _.-]", "", str(v or "Terminal")).strip()
    return (v or "Terminal")[:28]

def public(t):
    return {"id": t["id"], "title": t["title"], "url": "http://%s:%s" % (HOST, t["port"])}

def create_tab(name="Terminal"):
    with lock:
        if len(tabs) >= MAX_TABS: raise ValueError("Maximum tabs reached.")
        port = next((p for p in range(TERM_PORT, TERM_PORT + MAX_TABS) if p not in ports), None)
        if port is None: raise ValueError("No terminal port available.")
        tid = uuid.uuid4().hex[:10]
        tmux_name = "gt_" + tid
        cmd = ["ttyd", "-i", HOST, "-p", str(port), "-c", USER + ":" + PASSWORD,
               "-W", "tmux", "new-session", "-A", "-s", tmux_name]
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL, start_new_session=True)
        ports.add(port)
        tabs[tid] = {"id": tid, "title": title_clean(name), "port": port, "tmux": tmux_name, "proc": proc}
        return public(tabs[tid])

def close_tab(tid):
    with lock:
        t = tabs.pop(tid, None)
        if not t: return False
        try: subprocess.run(["tmux", "kill-session", "-t", t["tmux"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
        except (OSError, subprocess.SubprocessError): pass
        try: t["proc"].terminate()
        except OSError: pass
        ports.discard(t["port"])
        return True

def csrf_ok():
    return secrets.compare_digest(request.headers.get("X-CSRF-Token", ""), session.get("csrf", ""))

@app.get("/")
def home():
    return render_template("index.html", csrf=session.get("csrf", ""), max_tabs=MAX_TABS) if session.get("ok") else redirect(url_for("login"))

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if secrets.compare_digest(request.form.get("username", ""), USER) and secrets.compare_digest(request.form.get("password", ""), PASSWORD):
            session.clear()
            session["ok"], session["csrf"] = True, secrets.token_urlsafe(24)
            return redirect(url_for("home"))
        error = "Incorrect username or password."
    return render_template("login.html", error=error)

@app.post("/logout")
@auth
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.get("/api/tabs")
@auth
def list_tabs():
    with lock: return jsonify(tabs=[public(t) for t in tabs.values()], max_tabs=MAX_TABS)

@app.post("/api/tabs")
@auth
def add_tab():
    if not csrf_ok(): return jsonify(error="Invalid request token"), 403
    try: return jsonify(tab=create_tab((request.get_json(silent=True) or {}).get("title"))), 201
    except (ValueError, OSError) as e: return jsonify(error=str(e)), 400

@app.patch("/api/tabs/<tid>")
@auth
def rename_tab(tid):
    if not csrf_ok(): return jsonify(error="Invalid request token"), 403
    with lock:
        t = tabs.get(tid)
        if not t: return jsonify(error="Tab not found"), 404
        t["title"] = title_clean((request.get_json(silent=True) or {}).get("title"))
        return jsonify(tab=public(t))

@app.delete("/api/tabs/<tid>")
@auth
def remove_tab(tid):
    if not csrf_ok(): return jsonify(error="Invalid request token"), 403
    with lock:
        if len(tabs) <= 1: return jsonify(error="At least one tab must remain."), 400
    if not close_tab(tid): return jsonify(error="Tab not found"), 404
    return jsonify(ok=True)

if __name__ == "__main__":
    try:
        for _ in range(DEFAULT_TABS): create_tab()
        print("GoofyTerminal: http://%s:%s" % (HOST, DASH_PORT))
        print("Private Wi-Fi only. Maximum tabs: %d" % MAX_TABS)
        app.run(host=HOST, port=DASH_PORT, debug=False, threaded=True)
    finally:
        for tid in list(tabs): close_tab(tid)
