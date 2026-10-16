import requests
from scan.scann import scan_to_list
from scan.scann_port import prüfe_ports
import time

URL = "http://18.156.165.20:5000/api/upload"


def sende_daten():
    scaninfo = scan_to_list("192.168.0.0/24")
    for ip in scaninfo:
        ip["ports"]=prüfe_ports(ip["ip"])
    daten=requests.post(URL,json=scaninfo)
    print(daten)
           
if __name__ == "__main__":
    while True :
     sende_daten()
     print ("kommt nach 60 sec")
     time.sleep(60)