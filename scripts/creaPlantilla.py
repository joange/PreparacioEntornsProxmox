
import dotenv
import os
import json

def generaPWD(length=8) -> str:
    """Genera una contrasenya aleatòria de longitud especificada."""
    import random
    import string

    characters = string.ascii_letters + string.digits + ".!_-"
    pwd = ''.join(random.choice(characters) for i in range(length))
    return pwd

def fromJSONtoCSV(jsonfile:str, csvfile:str) -> None:
    """
    Converteix un fitxer JSON amb una llista de diccionaris a un fitxer CSV.
    """
    import csv

    with open(jsonfile, 'r') as jf:
        data = json.load(jf)

    if not data:
        print("El fitxer JSON està buit o no conté dades vàlides.")
        return

    keys = data[0].keys()

    with open(csvfile, 'w', newline='') as cf:
        dict_writer = csv.DictWriter(cf, fieldnames=keys)
        dict_writer.writeheader()
        dict_writer.writerows(data)

    print(f"Dades convertides de {jsonfile} a {csvfile} correctament.")

def crea_diccionari_urls_alumnes(alumnes:list,nom_prova:str) -> dict:
    dictalumnes=[]
    vmid=1001                               # Primer VMID per a les màquines dels alumnes
    vm_prefix=nom_prova                         # Prefix del nom de les màquines    


    host=os.getenv("PROXMOX_HOST")
    port=os.getenv("PROXMOX_PORT")
    node=os.getenv("PROXMOX_BASE_TEMPLATE_NODE")


    for alumne in alumnes:

        nom=alumne["nom"]+"-"+alumne["cognoms"]
        nom=nom.replace(" ","-").replace("ç","c").replace("Ç","C").replace("à","a").replace("À","A").replace("è","e").replace("È","E").replace("é","e").replace("É","E").replace("í","i").replace("Í","I").replace("ò","o").replace("Ò","O").replace("ó","o").replace("Ó","O").replace("ú","u").replace("Ú","U").replace("Ñ","N").replace("ñ","n")
        
        parts=nom.split("-")
        username=""
        for part in parts:
            username+=part.lower()[:3]


        email=alumne["adreaelectrnica"]
        vm_name=vm_prefix+"-"+nom
        dictalumne={
            "name":nom,
            "username":username,
            "password":generaPWD(),
            "VMID":vmid,
            "vm_name":vm_name
        }
        
        url=f"https://{host}:{port}/?console=kvm&novnc=1&vmid={vmid}&vmname={vm_name}&node={node}&resize=on"
        dictalumne["url"]=url
        url_base=f"https://{host}:{port}"
        dictalumne["url_base"]=url_base 
        
        dictalumne["email"]=email
        dictalumnes.append(dictalumne)
        vmid+=1

    print(json.dumps(dictalumnes,indent=2))

    savefile="urls_examens.json"
    with open (savefile,"w") as f:
        json.dump(dictalumnes,f,indent=2)
    
    fromJSONtoCSV("urls_examens.json", "urls_examens.csv")
    
    return dictalumnes


if __name__ == "__main__":
    
    dotenv.load_dotenv()

    nom_prova=input("Introdueix el nom de la prova/examen (sense espais): ")
    alumnes=json.load(open("alumnes.json"))
    dict_urls=crea_diccionari_urls_alumnes(alumnes, nom_prova)

    print(json.dumps(dict_urls,indent=2))

