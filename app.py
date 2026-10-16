from flask import Flask, render_template, request, jsonify 
from werkzeug.security import generate_password_hash
import secrets
import sqlite3
import json
import os

app = Flask(__name__)
DATEI="daten.json"
def speichere_daten(daten):
    with open (DATEI, "w") as f :
        json.dump(daten,f)
def lade_daten ():
    if os.path.exists(DATEI):
        with open (DATEI,"r") as f :
            return json.load(f)
    return[]

@app.route("/register"methods=["GET","POST"])
def register():
    if request.methode=="POST":
        name=request.from["name"]
        login= request.from["login"]
        passwort=request.from["passwort"]
        passwort_hash = generate_password_hash(passwort)
        token = secrets.token_hex(16)

@app.route("/")
def home():
    geraete=lade_daten()
    return render_template("index.html", geraete=geraete)




@app.route("/portscann/<ip>")
def portscan(ip):
    ipsinfo = lade_daten()
    portsinfo=[]
    for ipinfo in ipsinfo : 
        if ipinfo["ip"] == ip :
            portsinfo=ipinfo.get("ports",[])
            break

         


    return render_template("port_scann.html", ip=ip, gefonnet_port=portsinfo)  
  
@app.route("/api/upload", methods=["POST"])
def upload ():
    daten=request.get_json()
    speichere_daten(daten)
    return jsonify({"status": "ok", "anzahl": len(daten)})

if __name__ == "__main__":
    app.run(debug=True)