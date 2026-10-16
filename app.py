from flask import Flask, render_template, request, jsonify , redirect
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

@app.route("/register",methods=["GET","POST"])
def register():
    if request.method=="POST":
        name=request.form["name"]
        login= request.form["login"]
        passwort=request.form["passwort"]
        passwort_hash = generate_password_hash(passwort)
        token = secrets.token_hex(16)
        conn=sqlite3.connect("daten.db")
        cursor=conn.cursor()
        cursor.execute("INSERT INTO nutzer (name, login, passwort, token) VALUES (?, ?, ?, ?)",
            (name, login, passwort_hash, token))
        conn.commit()
        conn.close()
        return redirect("/login")
    return render_template("register.html")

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
    app.run(host="0.0.0.0",port =5000,debug=True)