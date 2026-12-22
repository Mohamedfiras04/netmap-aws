from flask import Flask, render_template, request, jsonify, redirect, session, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from datetime import datetime
import secrets
import sqlite3
import json
import os
import io
import zipfile

from datenbank import verbinde, erstelle_tabellen

app = Flask(__name__)

# Geheimer Schlüssel für die Session-Cookies.
# Auf dem Server: export SECRET_KEY="..." setzen, sonst wird bei jedem Neustart
# ein neuer erzeugt (dann sind alle ausgeloggt, aber es funktioniert).
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

erstelle_tabellen()


# ---------- Hilfsfunktion: Seite nur für eingeloggte Nutzer ----------

def login_noetig(funktion):
    @wraps(funktion)
    def wrapper(*args, **kwargs):
        if "nutzer_id" not in session:
            return redirect("/login")
        return funktion(*args, **kwargs)
    return wrapper


# ---------- Registrieren, Login, Logout ----------

@app.route("/register", methods=["GET", "POST"])
def register():
    fehler = None
    if request.method == "POST":
        name = request.form["name"]
        login = request.form["login"]
        passwort = request.form["passwort"]

        if len(passwort) < 8:
            fehler = "Das Passwort muss mindestens 8 Zeichen haben."
        else:
            passwort_hash = generate_password_hash(passwort)
            token = secrets.token_hex(32)
            conn = verbinde()
            try:
                conn.execute(
                    "INSERT INTO nutzer (name, login, passwort, token) VALUES (?, ?, ?, ?)",
                    (name, login, passwort_hash, token))
                conn.commit()
                return redirect("/login")
            except sqlite3.IntegrityError:
                # login ist UNIQUE: den Namen gibt es schon
                fehler = "Diesen Login gibt es schon."
            finally:
                conn.close()

    return render_template("register.html", fehler=fehler)


@app.route("/login", methods=["GET", "POST"])
def login():
    fehler = None
    if request.method == "POST":
        login = request.form["login"]
        passwort = request.form["passwort"]

        conn = verbinde()
        nutzer = conn.execute("SELECT * FROM nutzer WHERE login = ?", (login,)).fetchone()
        conn.close()

        if nutzer and check_password_hash(nutzer["passwort"], passwort):
            session.clear()
            session["nutzer_id"] = nutzer["id"]
            session["name"] = nutzer["name"]
            return redirect("/")
        # Absichtlich dieselbe Meldung: Angreifer sollen nicht erfahren,
        # ob es den Login gibt.
        fehler = "Login oder Passwort falsch."

    return render_template("login.html", fehler=fehler)


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------- Dashboard ----------

def lade_geraete(nutzer_id):
    conn = verbinde()
    zeilen = conn.execute(
        "SELECT ip, name, ports, zuletzt_gesehen FROM geraete WHERE nutzer_id = ? ORDER BY ip",
        (nutzer_id,)).fetchall()
    conn.close()

    geraete = []
    for z in zeilen:
        geraete.append({
            "ip": z["ip"],
            "name": z["name"],
            "ports": json.loads(z["ports"] or "[]"),
            "zuletzt_gesehen": z["zuletzt_gesehen"],
        })
    return geraete


@app.route("/")
@login_noetig
def home():
    geraete = lade_geraete(session["nutzer_id"])
    return render_template("index.html", geraete=geraete, name=session["name"])


@app.route("/portscann/<ip>")
@login_noetig
def portscan(ip):
    portsinfo = []
    for geraet in lade_geraete(session["nutzer_id"]):
        if geraet["ip"] == ip:
            portsinfo = geraet["ports"]
            break
    return render_template("port_scann.html", ip=ip, gefonnet_port=portsinfo)


# ---------- API für den Agent ----------

@app.route("/api/upload", methods=["POST"])
def upload():
    # Der Agent schickt seinen Token im Header "X-Token"
    token = request.headers.get("X-Token", "")
    conn = verbinde()
    nutzer = conn.execute("SELECT id FROM nutzer WHERE token = ?", (token,)).fetchone()

    if not token or not nutzer:
        conn.close()
        return jsonify({"status": "fehler", "grund": "ungültiger Token"}), 401

    daten = request.get_json(silent=True)
    if not isinstance(daten, list):
        conn.close()
        return jsonify({"status": "fehler", "grund": "Liste erwartet"}), 400

    jetzt = datetime.now().strftime("%Y-%m-%d %H:%M")

    # Alte Geräte dieses Nutzers löschen und den neuen Scan speichern.
    # Andere Nutzer werden NICHT angefasst.
    conn.execute("DELETE FROM geraete WHERE nutzer_id = ?", (nutzer["id"],))
    for g in daten:
        conn.execute(
            "INSERT INTO geraete (nutzer_id, ip, name, ports, zuletzt_gesehen) VALUES (?, ?, ?, ?, ?)",
            (nutzer["id"], str(g.get("ip", "")), str(g.get("name", "Unknown")),
             json.dumps(g.get("ports", [])), jetzt))
    conn.commit()
    conn.close()

    return jsonify({"status": "ok", "anzahl": len(daten)})


# ---------- Download: Agent-Paket mit eigenem Token ----------

AGENT_DATEIEN = ["agent.py", "scan/__init__.py", "scan/scann.py", "scan/scann_port.py"]

# Python-Version, die bei Bedarf automatisch installiert wird
PY_VERSION = "3.12.7"
PY_LOCAL = "%LocalAppData%\\Programs\\Python\\Python312\\python.exe"

START_BAT = (
    "@echo off\r\n"
    "cd /d \"%~dp0\"\r\n"
    "\r\n"
    "rem --- 1) Ist Python schon da? ---\r\n"
    "where py >nul 2>nul && goto haspy\r\n"
    "if exist \"" + PY_LOCAL + "\" goto haslocal\r\n"
    "\r\n"
    "rem --- 2) Python fehlt -> automatisch installieren (einmalig) ---\r\n"
    "echo Python wurde nicht gefunden - es wird jetzt automatisch installiert.\r\n"
    "echo Das dauert einmalig ca. 1 Minute, bitte warten...\r\n"
    "powershell -NoProfile -Command \"Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/" + PY_VERSION + "/python-" + PY_VERSION + "-amd64.exe' -OutFile '%TEMP%\\python-netmap-setup.exe'\"\r\n"
    "if not exist \"%TEMP%\\python-netmap-setup.exe\" goto dlfail\r\n"
    "echo Installation laeuft...\r\n"
    "\"%TEMP%\\python-netmap-setup.exe\" /quiet InstallAllUsers=0 PrependPath=1 Include_pip=1\r\n"
    "if exist \"" + PY_LOCAL + "\" goto haslocal\r\n"
    "goto instfail\r\n"
    "\r\n"
    ":haspy\r\n"
    "set \"PY=py\"\r\n"
    "goto run\r\n"
    "\r\n"
    ":haslocal\r\n"
    "set \"PY=" + PY_LOCAL + "\"\r\n"
    "goto run\r\n"
    "\r\n"
    ":run\r\n"
    "\"%PY%\" -m pip install --quiet -r requirements.txt\r\n"
    "\"%PY%\" agent.py\r\n"
    "pause\r\n"
    "exit /b\r\n"
    "\r\n"
    ":dlfail\r\n"
    "echo Download fehlgeschlagen (keine Internetverbindung?). Bitte Python manuell von https://www.python.org installieren.\r\n"
    "pause\r\n"
    "exit /b\r\n"
    "\r\n"
    ":instfail\r\n"
    "echo Automatische Installation nicht moeglich. Bitte Python manuell von https://www.python.org installieren.\r\n"
    "pause\r\n"
    "exit /b\r\n"
)

ANLEITUNG = (
    "netmap Agent\r\n"
    "============\r\n\r\n"
    "1. ZIP entpacken (Rechtsklick -> Alle extrahieren).\r\n"
    "2. START-netmap.bat doppelklicken.\r\n"
    "   (Falls Python fehlt, wird es beim ersten Start automatisch\r\n"
    "    installiert - das dauert einmalig ca. 1 Minute.)\r\n"
    "3. Der Agent scannt dein Netz jede Minute und schickt die Geraete\r\n"
    "   an dein Dashboard. Fenster offen lassen.\r\n\r\n"
    "WICHTIG: Scanne nur dein eigenes Netz.\r\n"
    "config.json enthaelt deinen persoenlichen Token. Nicht weitergeben!\r\n"
)


@app.route("/download")
@login_noetig
def download():
    conn = verbinde()
    nutzer = conn.execute("SELECT token FROM nutzer WHERE id = ?", (session["nutzer_id"],)).fetchone()
    conn.close()

    config = {
        "server": request.host_url.rstrip("/"),
        "token": nutzer["token"],
        "netz": "auto",
        "intervall_sekunden": 60,
    }

    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for datei in AGENT_DATEIEN:
            if os.path.exists(datei):
                z.write(datei, "netmap-agent/" + datei)
        z.writestr("netmap-agent/config.json", json.dumps(config, indent=2))
        z.writestr("netmap-agent/requirements.txt", "requests\n")
        z.writestr("netmap-agent/START-netmap.bat", START_BAT)
        z.writestr("netmap-agent/ANLEITUNG.txt", ANLEITUNG)
    puffer.seek(0)

    return send_file(puffer, mimetype="application/zip",
                     as_attachment=True, download_name="netmap-agent.zip")


if __name__ == "__main__":
    # debug NIE auf dem Server einschalten. Lokal: set FLASK_DEBUG=1
    app.run(host="0.0.0.0", port=5000, debug=os.environ.get("FLASK_DEBUG") == "1")
