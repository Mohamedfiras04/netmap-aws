from flask import Flask, render_template
from scan.scann import scan_to_list
from scan.scann_port import prüfe_ports

app = Flask(__name__)


@app.route("/")
def home():
    
    geraete = scan_to_list("192.168.0.0/24")
    print(f"FIRAS{geraete}")
    
    return render_template("index.html", geraete=geraete)




@app.route("/portscann/<ip>")
def portscan(ip):
    gefonnet_port=prüfe_ports(ip)
    return render_template("port_scann.html", ip=ip, gefonnet_port=gefonnet_port)    

if __name__ == "__main__":
    app.run(debug=True)