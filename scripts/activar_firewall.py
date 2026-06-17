#!/usr/bin/env python3
import subprocess
import socket
import sys

# --- CONFIGURACIÓ ---
# Afegeix aquí els dominis que descobreixis que falten
DOMINIS_PERMESOS = [
    "aules.edu.gva.es",
    "portal.edu.gva.es",
    "matomo.gva.es",
    "fonts.googleapis.com", # Exemple comú
    "fonts.gstatic.com",     # Exemple comú
    "prg-eljust.github.io",
    "cdn.jsdelivr.net",
    "www.googletagmanager.com",
    "download.oracle.com",
    "download-cdn.jetbrains.com",
    "download.jetbrains.com",
    "repo1.maven.org",
    "mvnrepository.com",
    "cdn.cloudfare.com"
]

PUERTO_DNS = "53"
REGLES_FIREWALL="regles_firewall.txt"

fitxer_firewall= open(REGLES_FIREWALL, "wt")



def run_command(command_list):
    fitxer_firewall.write(" ".join(command_list) + "\n")
    try:
        #subprocess.run(command_list, check=True, stderr=subprocess.DEVNULL)
        pass
    except subprocess.CalledProcessError:
        # Ignorem errors de neteja si no hi ha regles prèvies
        pass

def obtenir_totes_ips(llista_dominis):
    ips_totals = set()
    print("[*] Resolent dominis...")
    for dom in llista_dominis:
        try:
            data = socket.gethostbyname_ex(dom)
            # data[2] conté la llista d'IPs
            for ip in data[2]:
                ips_totals.add(ip)
            print(f"    OK: {dom} -> {data[2]}")
        except socket.gaierror:
            print(f"    ERROR: No s'ha trobat IP per a {dom}")
    return list(ips_totals)

def aplicar_firewall():
    # Verificar root
    if subprocess.run("id -u", shell=True, stdout=subprocess.PIPE).stdout.decode().strip() != "0":
        print("[!] Necessites ser root (sudo).")
        sys.exit(1)

    # 1. Resoldre IPs abans de bloquejar
    ips_desti = obtenir_totes_ips(DOMINIS_PERMESOS)
    if not ips_desti:
        print("[!] No s'ha resolt cap IP. Avortant per seguretat.")
        sys.exit(1)

    print("\n[*] Aplicant regles IPTables...")

    # 2. Neteja
    run_command(["iptables", "-F"])
    run_command(["iptables", "-X"])

    # 3. Polítiques per defecte
    run_command(["iptables", "-P", "INPUT", "DROP"])
    run_command(["iptables", "-P", "OUTPUT", "DROP"])
    run_command(["iptables", "-P", "FORWARD", "DROP"])

    # 4. Loopback i DNS (Essencial)
    run_command(["iptables", "-A", "INPUT", "-i", "lo", "-j", "ACCEPT"])
    run_command(["iptables", "-A", "OUTPUT", "-o", "lo", "-j", "ACCEPT"])
    run_command(["iptables", "-A", "OUTPUT", "-p", "udp", "--dport", PUERTO_DNS, "-j", "ACCEPT"])
    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "--dport", PUERTO_DNS, "-j", "ACCEPT"])

    # 5. Web (HTTP/HTTPS) per a la llista d'IPs
   
    for ip in ips_desti:
        run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", ip, "--dport", "80", "-j", "ACCEPT"])
        run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", ip, "--dport", "443", "-j", "ACCEPT"])

    print("Afegim els dominis")
    for nom in DOMINIS_PERMESOS:
        print(f"Afegint {nom}")
        run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", nom, "--dport", "80", "-j", "ACCEPT"])
        run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", nom, "--dport", "443", "-j", "ACCEPT"])

#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "fonts.gstatic.com", "--dport", "443", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "fonts.gstatic.com", "--dport", "80", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "fonts.googleapis.com", "--dport", "443", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "fonts.googleapis.com", "--dport", "80", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "portal.edu.gva.es", "--dport", "80", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "portal.edu.gva.es", "--dport", "80", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "matomo.gva.es", "--dport", "80", "-j", "ACCEPT"])
#    run_command(["iptables", "-A", "OUTPUT", "-p", "tcp", "-d", "matomo.gva.es", "--dport", "443", "-j", "ACCEPT"])


    # 6. Retorn de connexió
    run_command(["iptables", "-A", "INPUT", "-m", "state", "--state", "ESTABLISHED,RELATED", "-j", "ACCEPT"])

    # 7. LOGGING (NOU!)
    # Tot el que arribi aquí serà bloquejat, així que primer ho registrem al log del sistema.
    # El prefix ens ajudarà a trobar-ho fàcilment.
    print("[*] Activant logs per a trànsit bloquejat (prefix: 'BLOQUEJAT-FW:')")
    run_command(["iptables", "-A", "OUTPUT", "-j", "LOG", "--log-prefix", "BLOQUEJAT-FW: ", "--log-level", "4"])

    print("[OK] Firewall llest.")

if __name__ == "__main__":
    aplicar_firewall()