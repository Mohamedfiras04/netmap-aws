import json
import socket
import time
import ipaddress
import requests

from scan.scann import scan_to_list
from scan.scann_port import prüfe_ports


def lade_config():
    with open("config.json", "r", encoding="utf-8") as f:
        return json.load(f)


def finde_mein_netz():
    """Findet die eigene IP und macht daraus ein /24-Netz, z. B. 192.168.178.0/24.
    Der UDP-'connect' schickt keine Daten, er fragt nur das System, welche
    Netzwerkkarte es für das Internet benutzen würde."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        meine_ip = s.getsockname()[0]
    finally:
        s.close()
    return str(ipaddress.ip_network(meine_ip + "/24", strict=False))


def sende_daten(config, netz):
    scaninfo = scan_to_list(netz)
    for geraet in scaninfo:
        geraet["ports"] = prüfe_ports(geraet["ip"])

    antwort = requests.post(
        config["server"] + "/api/upload",
        json=scaninfo,
        headers={"X-Token": config["token"]},
        timeout=30,
    )
    if antwort.status_code == 401:
        print("Token ungültig. Lade den Agent neu von deinem Dashboard herunter.")
    else:
        print("Gesendet:", antwort.json())


if __name__ == "__main__":
    config = lade_config()
    netz = finde_mein_netz() if config.get("netz", "auto") == "auto" else config["netz"]
    intervall = int(config.get("intervall_sekunden", 60))
    print("Scanne Netz:", netz)

    while True:
        try:
            sende_daten(config, netz)
        except requests.RequestException as fehler:
            print("Server nicht erreichbar:", fehler)
        print(f"Nächster Scan in {intervall} Sekunden")
        time.sleep(intervall)
