import subprocess
import ipaddress
import socket
import platform
from concurrent.futures import ThreadPoolExecutor
def prüfe_ports(ip):
    ip=str(ip)
    open_ports=[]
    def check_ports(port):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.3)
        if sock.connect_ex((ip,port)) == 0  :

            try:
                name=socket.getservbyport(port)
            except:
                name="Unknown"
            open_ports.append({"port":port , "name":name})
        sock.close()
  
    with ThreadPoolExecutor(max_workers=200)as pull:
        for p in range (1,1400):
            pull.submit( check_ports,p)
       
    return open_ports

        s
        
if __name__ == "__main__":
    print(prüfe_ports("192.168.0.166"))        

        
    


