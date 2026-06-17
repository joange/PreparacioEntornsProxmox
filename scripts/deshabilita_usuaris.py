import dotenv
import os
import json
from proxmoxer import ProxmoxAPI
from colorama import Fore, Style
import time

dotenv.load_dotenv()

def modifica_usuaris(llista_usuaris,habilitat=True):

    proxmox = ProxmoxAPI(
        host=os.getenv("PROXMOX_HOST"),
        user=os.getenv("PROXMOX_USER"),
        password=os.getenv("PROXMOX_PASSWORD"),
        port=os.getenv("PROXMOX_PORT"),
        verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
    )

    """
    Deshabilita una llista d'usuaris al Proxmox.
    """
    for usuari in llista_usuaris:
        userid = f"{usuari["username"]}@pve"
        print(f"\t Deshabilitant usuari: {userid} ...")
        if habilitat:
            nou_estat=1
        else:
            nou_estat=0
        try:
            proxmox.access.users(userid).put(enable=nou_estat)
            print(Fore.YELLOW + f"⚠️  Usuari {userid} modificar habilitat a {habilitat}." + Style.RESET_ALL)
        except Exception as e:
            print(Fore.RED + f"❌ Error deshabilitant usuari {userid}: {e}" + Style.RESET_ALL)

if __name__ == "__main__":

    alumnes = json.load(open("urls_examens.json"))

    print(Fore.GREEN + f"✅ Carregats un total de {len(alumnes)} alumnes" + Style.RESET_ALL)

    habilitats=input("Vols habilitar (h) o deshabilitar (d) els usuaris? [h/d]: ").strip().lower()
    if habilitats=="h":
        modifica_usuaris(alumnes,habilitat=True)
    elif habilitats=="d":
        modifica_usuaris(alumnes,habilitat=False)
    else:
        print("Opció no vàlida. Sortint.")
        exit(1)
