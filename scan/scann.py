import subprocess
import ipaddress
import socket
import platform
from concurrent.futures import ThreadPoolExecutor

def scan_to_list(NetworkIp):
    print("test")
    

    net = ipaddress.ip_network(NetworkIp)
    geraete = []
    print ("Scaning network ")

    def pruefe(ip):
        ip = str(ip)
        system = "-n" if platform.system() == "Windows" else "-c"
        test = subprocess.run(["ping", system, "1", ip],
            capture_output=True, text=True,
            encoding="utf-8", errors="ignore")
        if "TTL" in test.stdout:
            try:
                name = socket.gethostbyaddr(ip)[0]
            except socket.herror:
                name = "Unknown"
            geraete.append({"ip": ip, "name": name})

    with ThreadPoolExecutor(max_workers=100) as pool:
        for ip in net.hosts():
            pool.submit(pruefe, ip)
    print(geraete)

    return geraete
