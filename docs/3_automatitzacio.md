---
title: Automatització del procés de clonació
---

# 1. Programació del procés de clonació i gestió de màquines virtuals

## 1.1. Preparació de l'entorn

Caldrà definir una sèrie de paràmetres previs per a que l'script d'automatització funcione correctament. Aquest paràmetres deuen de situar-se a un arxiu `.env` en el mateix directori on es troben els scripts.



```bash
PROXMOX_HOST='172.29.34.246'
PROXMOX_PORT='8006'
PROXMOX_USER='root@pam'
PROXMOX_PASSWORD=XXXX
PROXMOX_VERIFY_SSL=False
PROXMOX_BASE_TEMPLATE_NODE='eljust3'
PROXMOX_BASE_TEMPLATE_VMID='120'
PROXMOX_BASE_TEMPLATE_NAME='ExamensJG-Base'
CEPH_STORAGE_ID = 'CEPH-ElJust'
```

On:

- `PROXMOX_HOST`: Adreça IP o nom del servidor Proxmox.
- `PROXMOX_PORT`: Port d'accés a l'API de Proxmox.
- `PROXMOX_USER`: Usuari amb permisos d'administració a Proxmox.
- `PROXMOX_PASSWORD`: Contrasenya de l'usuari anterior.
- `PROXMOX_VERIFY_SSL`: Si es vol verificar el certificat SSL (True/False).
- `PROXMOX_BASE_TEMPLATE_NODE`: Nom del node on es troba la plantilla base.
- `PROXMOX_BASE_TEMPLATE_VMID`: ID de la màquina virtual que s'ha convertit en plantilla. Aquesta és la base per a les noves màquines virtuals.
- `PROXMOX_BASE_TEMPLATE_NAME`: Nom de la plantilla base. Podrà ser el nom de l'examen o prova a realitzar.
- `CEPH_STORAGE_ID`: Identificador de l'storage Ceph on es troben les màquines virtuals. 

## 1.2. Conversió i adaptació de dades d'usuari

Des de la plataforma Aules, podem exportar un fitxer CSV amb les dades dels alumnes inscrits a un curs. Aquest fitxer conté informació com el nom d'usuari, nom complet i correu electrònic.

Podem convertir aquest fitxer CSV en un format més fàcil d'utilitzar per al nostre script d'automatització, com ara JSON. El json

```json
[{
    "nom": "Filemon",
    "cognoms": "Pi",
    "adreaelectrnica": "filpi@tia.com",
    "grups": "1CFS.DAM"
},{
    "nom": "Mortadelo",
    "cognoms": "Perez",
    "adreaelectrnica": "morper@tia.com",
    "grups": "1CFS.DAM"
}
...
]
```

Necessitem generar-li a cada usuari un nom d'usuari, password i altres dades que considerem necessàries per a la creació de la màquina virtual. Per a cada usuari hem d'obtenir un JSON com segueix

```json
  {
    "name": "PEPE-LOPEZ-GOMEZ",
    "username": "peplopgom",
    "password": "RHmukeu7",
    "VMID": 1002,
    "vm_name": "1DAMExJava-PEPE-LOPEZ-GOMEZ",
    "url": "https://172.29.34.246:8006/?console=kvm&novnc=1&vmid=1002&vmname=1DAMExJava-PEPE-LOPEZ-GOMEZ&node=eljust3&resize=on",
    "url_base": "https://172.29.34.246:8006",
    "email": "estebangarciaespana33@gmail.com"
  }
```

On:

- `name`: Nom complet en majúscules i amb guions.
- `username`: Nom d'usuari generat a partir del nom i cognoms.
- `password`: Contrasenya generada aleatòriament.
- `VMID`: Identificador únic de la màquina virtual. Ací el programa comença a comptar des de 1001 i va assignant un número incrementat per a cada nova màquina.
- `vm_name`: Nom de la màquina virtual.
- `url`: Enllaç directe a la consola de la màquina virtual pròpia de cada alumne a Proxmox
- `url_base`: URL directa del a la màquina servidor Proxmox.
- `email`: Correu electrònic de l'usuari.

Fixar-se que el JSON resultant és una combinació de les dades d'entorn (`.env`), i el json extret d'aules amb les dades de l'usuari.

El script [creaPlantilla.py](creaPlantilla.py) s'encarrega de realitzar aquesta tasca.

## 1.3. Clonació i creació de màquines virtuals

El següent script [clonaMaquines.py](./scripts/clonaMaquines.py) s'encarrega de realitzar la clonació de les màquines virtuals a partir de la plantilla base creada anteriorment. 

Aquest script carrega el JSON amb tota la informació de cada usuari, i per a cada usuari realitza les següents accions:

1. Clona la màquina virtual a partir de la plantilla base:
   1. Li assigna un VMID únic, que és el de l'alumne
   2. Li assigna un nom a la màquina virtual segons el format establert.
2. Crea un usuari a Proxmox amb el nom d'usuari i contrasenya generada.
3. Assigna els permisos necessaris a l'usuari per a que puga accedir a la consola de la seva màquina virtual.

Vegem algunes parts del codi:

```python
# carrega les dades d'entorn
load_dotenv()

node =os.getenv("PROXMOX_BASE_TEMPLATE_NODE")
template_vmid=os.getenv("PROXMOX_BASE_TEMPLATE_VMID")

proxmox = ProxmoxAPI(
    host=os.getenv("PROXMOX_HOST"),
    user=os.getenv("PROXMOX_USER"),
    password=os.getenv("PROXMOX_PASSWORD"),
    port=os.getenv("PROXMOX_PORT"),
    verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
)
```

A continuació podem veure com crea una màquina per a cada alumne:

```python
for alumne in dictalumnes:
    vm_name=alumne["vm_name"]
    new_vmid=alumne["VMID"]
    print(f"\t Creant màquina {vm_name} amb VMID {new_vmid}...")

    res=proxmox.nodes(node).qemu(template_vmid).clone.post(
        newid=new_vmid,
        name=vm_name,
        full=0
    )
```

## 1.4. Millora del rendiment.

Es va detectar que el rendiment era una mica roïn. Analitzant el perquè ens va induïr a pensar en que:

1. Totes les màquines es creeen en el mateix node del cluster on estava la plantilla. Per tant la càrrega d'execució la te la màquina, no el datacente.
2. Al haver fet la clonació enllaçada possiblement es carregue molt les opcions de lectura al disc enllaçat.

Per tant hem modificat el script per a:

1. Distribuïr les noves màquines per tots els nodes del datacenter
2. Preguntar a l'usuari si es vol fer una clonació enllaçada o completa.

### 1.4.1. Còpia completa vs enllaçada

```python
copiaCompleta=-1
while copiaCompleta not in [0,1]:
    copiaCompleta=int(input(f"""
                Vols crear les màquines enllaçades --> 0
                Vols crear les màquines completes --> 1
                """))
print(Fore.GREEN + f"✅ Es crearan les màquines: {'Completes' if copiaCompleta == 1 else 'Enllaçades'}" + Style.RESET_ALL)
```

La variable `copiaCompleta` valdrà 0 o 1, el que realment és un booleà que indica còpia enllaçada o total.

### 1.4.2. Còpies al node o distribuides

Primer el que fem és recuperar els nodes del datacenter i preguntar a l'usuari:

```python
# recuperem els nodes disponibles al cluster
nodes = proxmox.nodes.get()
print("Nodes disponibles al cluster:")
for idx, node_info in enumerate(nodes):
    print(f"{idx}: {node_info['node']}")

diversos_nodes = input(f"Vols distribuir  les màquines en distints nodes? (s/n): ").lower() == 's'   
num_màquines=[0]*len(nodes)
```

Desprès, dins del bucle que itera sobre els alumens, preguntem el següent:

```python
for idx,alumne in enumerate(dictalumnes):
    # algunes preparacions
    if diversos_nodes:
        num=idx % len(nodes)  # Distribució circular
        destination_node = nodes[num]['node']
        num_màquines[num]+=1
    else:
        destination_node = source_node

    # Creació del clon
    upid=proxmox.nodes(source_node).qemu(template_vmid).clone.post(
            newid=new_vmid,
            name=vm_name,
            target=destination_node,
            full=copiaCompleta
        )
```

Com es pot veure ara detalladament:

- La plantilla `template_vmid` la carreguem del node on està guardada `source_node`. Eixa la clonem.
- `newid=new_vmid` El nou ID que li assignem
- `name=vm_name` El nom de la nova màquina
- `target=destination_node` **IMPORTANT**: El node de destí de la màquina
- `full=copiaCompleta` **IMPORTANT**: Si la còpia és enllaçada o completa

## 1.5. Ara sembla tot bé. Passem el link als alumnes i Error 401

Els links que s'han generat per a cada alumne són correctes:
```json
{
 "url": "https://172.29.34.246:8006/?console=kvm&novnc=1&vmid=1002&vmname=1DAMExJava-PEPE-LOPEZ-GOMEZ&node=eljust3&resize=on"
}
```

Si fem clic en aquest link s'obrira la consola de dita màquina per a posar-la en marxa:

![alt text](image-3.png)

Però quan l'alumne intenta accedir a la consola de la seva màquina virtual, rep un error 401 (No Autorizat).

![alt text](image-4.png)

L'error 401 (No Autoritzat) és el comportament esperat i és una mesura de seguretat fonamental de Proxmox. L'enllaç que generem **no és un enllaç de convidat**. És un enllaç per a usuaris que **ja estan autenticats** a la interfície de Proxmox.

1. **A la teva sessió d'administrador**, al fer proves quan obris la interfície de Proxmox introdueixes el teu usuari i la teva contrasenya. Proxmox crea una sessió d'autenticació al teu navegador (normalment, guardada en una cookie).
2. **Obertura de Consola**: En fer doble clic a la MV, Proxmox obri aquesta URL en una nova pestanya. El teu navegador envia automàticament la cookie de sessió juntament amb la petició, demostrant que eres un administrador autenticat. El servidor ho comprova, veu que tens permisos, i et mostra la consola.
3. **L'altre navegador**: Quan passes aquest enllaç a un altre navegador (o al PC d'un alumne), aquest navegador no té la cookie de sessió. El servidor Proxmox rep la petició, no veu cap prova d'autenticació, i respon correctament amb un error **401 No Autoritzat**.

**Conclusió**: No pots compartir aquest enllaç directament. L'enllaç només funciona si ja t'has autenticat a Proxmox en aquest mateix navegador.

## 1.8. Crear usuaris per als alumnes

Haurem de crear comptes d'usuari **limitats** per als teus alumnes. Només podran veure i utilitzar la consola de **la màquina virtual que els assignis**. Si ho ferem des de la interfície de proxmox, hauriem de fer, de manera repetida:

1. Crear els Usuaris (un per alumne): A Proxmox, vés a Datacenter -> Permisos -> Usuaris. Afegir.
2. Nom d'usuari: `alumne1` (o el nom que vulgues).
3. Realm: Proxmox VE authentication server.
4. Contrasenya
5. Afegir

Posteriorment, assignar els permisos a cada usuari:

1. A la secció de Datacenter -> Permisos.
2. Fes clic a Afegir -> Permís d'Usuari. Omplir:
   1. Ruta (Path): Escriure la ruta exacta a la VM de l'alumne. Per exemple: `/vms/10013`. (Si la teva VM té l'ID 10013).
   2. Usuari: Selecciona l'usuari que vas crear (ex. `alumne1@pve`).
   3. Rol: Selecciona el rol PVEVMUser. Aquest rol integrat és perfecte: permet veure la VM, obrir la consola i encendre-la/aturar-la, però res més.
   4. Afegir.

## 1.6. Què ha de fer l'alumne?

Tinguent l'alumne un usuari i contrasenya, i havent-li assignat els permisos a la seva màquina virtual, l'alumne podrà accedir a la consola de la seva màquina virtual seguint aquests passos:

1. Accedir a l'adreça principal de Proxmox: https://IP_SERVIDOR:8006/
2. S'autenticarà amb l'usuari i contrasenya que li has creat.
3. No veurà res del servidor, ni altres nodes, ni altres MVs. Només veurà la MV que li has assignat (la VM 10013) dins del node al que pertany la màquina virtual.
4. Farà doble clic sobre ella i la consola s'obrirà sense problemes.

Esta és la forma estàndard de gestionar l'accés a consoles a Proxmox per a diversos usuaris sense comprometre la seguretat del teu servidor.

## 1.7. Creació d'usuaris

Com ja és obvi, fer tot això manualment per a molts alumnes és inviable. Per això el script [clonaMaquines.py](./scripts/clonaMaquines.py) també s'encarrega de crear els usuaris i assignar-los els permisos necessaris.

Ací es presenta un bloc de codi que realitza aquesta tasca:

```python
# L'ID d'usuari complet HA D'INCLOURE el realm
userid = f"{username}@pve"

# La ruta del recurs (la VM específica)
vm_path = f"/vms/{vmid}"

# 1. Crear l'usuari
try:
    proxmox.access.users.create(
        userid=userid,
        password=password,
        enable=1, 
    )
    print(f"Usuari {userid} creat correctament assignat a {vmid}")
except Exception as e:
    # Útil si el script es re-executa
    if "user already exists" in str(e):
        print(f"AVÍS: L'usuari {userid} ja existeix. Saltant creació.")
    else:
        print(f"ERROR en crear l'usuari {userid}: {e}")
        return # No continuar si no s'ha pogut crear

# 2. Assignar permisos (Rol PVEVMUser a la VM)
try:
    # Usem .put() per establir l'ACL. És idempotent.
    proxmox.access.acl.put(
        path=vm_path,
        users=userid,
        roles='PVEVMUser'  # Rol perfecte per als alumnes
    )
    print(f"Permís assignat: {userid} -> {vm_path} (Rol: PVEVMUser)")
    
except Exception as e:
    print(f"ERROR en assignar permisos per a {userid} en {vm_path}: {e}")
```

Amb tot això ja tenim les màquines clonades, els usuaris creats i els permisos assignats a cada màquina
