---
title: Identificador de la màquina (machine-id)
---


# 1. El problema del DHCP als clons de les màquines virtuals

## 1.1. Problema trobat

Si arranquem els clons, ens trobarem una sorpresa desagradable: No obtenen adreça IP via DHCP o pitjor encara , l'adreça IP que obtenen és la mateixa per a totes les màquines virtuals.

Tot i que al procés de clonació canvia l'adreça MAC de la targeta de xarxa, i habitualment pensem que el servidor DHCP assignarà una adreça diferent, això no sempre és així. Alguns servidors DHCP poden associar l'adreça MAC amb una adreça IP específica. El problema és que en la petició DHCP (DHCP_REQUEST) la màquina virtual envia el seu **machine-id** (identificador únic de la màquina) i si aquest és el mateix en totes les màquines, el servidor DHCP pot interpretar que són la mateixa màquina i assignar-los la mateixa adreça IP.

Com podràs observar, el fitxer `/etc/machine-id` conté un identificador únic per a cada màquina. Aquest identificador és generat durant la instal·lació del sistema operatiu i és utilitzat per diverses aplicacions i serveis per identificar de manera única la màquina.

L'objectiu és canviar aquest identificador en cada clon de la màquina virtual per assegurar que cada una tingui un **machine-id** únic. Podriem entrar en cada maquina virtual i executar la comanda següent per generar un nou **machine-id**:

```bash
sudo rm /etc/machine-id
sudo systemd-machine-id-setup
``` 

També podriem esborrar-lo directament (escriure zeros) i reiniciar la màquina virtual per regenera-lo:

```bash
sudo truncate -s 0 /etc/machine-id
sudo rm -f /var/lib/dbus/machine-id
sudo rm -f /etc/ssh/ssh_host_*
sudo reboot
```

Però això és poc pràctic si tenim moltes màquines virtuals. Per això, podem automatitzar aquest procés utilitzant un script que s'executi en el primer arrencada de la màquina virtual clonada.

## 1.2. Automatització del canvi de machine-id amb `cloud-init`

Podem utilitzar **cloud-init** per automatitzar el procés de canvi del **machine-id** en el primer arrencada de la màquina virtual clonada. Cloud-init és una eina que permet la configuració automàtica de màquines virtuals durant el seu primer arrencada. Aquesta és la forma "professional" i estàndard de la indústria per gestionar la personalització de VMs (no només en Proxmox, sinó també en AWS, Azure, Google Cloud, etc.). Resol automàticament el problema del `machine-id` i les claus SSH en cada clon.

En lloc de netejar manualment els IDs *després* de clonar (reactiu), `cloud-init` prepara la plantilla perquè **genere nous IDs automàticament** en el *primer arrencada* de cada clon (proactiu).

El procés té 3 fases:

1.  **Fase 1:** Instal·lar i netejar `cloud-init` dins de la VM plantilla.
2.  **Fase 2:** Configurar la VM a Proxmox perquè *utilitzi* `cloud-init`.
3.  **Fase 3:** Convertir en plantilla i clonar.

-----

### 1.2.1. Fase 1: Preparar la Plantilla (Dins de la VM)

L'objectiu és tenir `cloud-init` instal·lat i "net", llest per executar-se en el proper arrencada.

1.  **Inicia la teva VM** que servirà com a plantilla.

2.  **Instal·la `cloud-init`** (si no ho està ja, moltes "cloud images" d'Ubuntu ja la porten):

    ```bash
    sudo apt update
    sudo apt install cloud-init
    ```

3. Neteja la plantilla perquè no quedi rastre de la configuració actual. `cloud-init` té una comanda específica per a això.

    ```bash
    # Aquesta comanda esborra logs, el machine-id, claus SSH, etc.
    sudo cloud-init clean --logs --seed
    ```

4.  Com a doble verificació (encara que `cloud-init clean` hauria de fer-ho), buida el `machine-id` manualment.

    ```bash
    sudo truncate -s 0 /etc/machine-id
    sudo rm -f /var/lib/dbus/machine-id
    ```

5.  **Apaga la VM** des de dins:

    ```bash
    sudo shutdown now
    ```

La teva plantilla ja està "neta" a nivell de sistema operatiu.


### 1.2.2. Fase 2: Configurar la Plantilla (A Proxmox)

Ara li diem a Proxmox que aquesta VM està preparada per `cloud-init`.

1.  A la interfície de Proxmox, selecciona la VM que acabes d'apagar.
2.  Vés a la pestanya **Hardware**.
3.  Fes clic a **`Afegir`** i selecciona **`Cloud-Init Drive`**.
      * Proxmox et demanarà que triiis un *storage* per guardar la configuració (un disc d'1MB). Tria'n un que sigui de tipus bloc (com `local-lvm`) o `ceph`.
      * Això afegeix un disc virtual que la VM usarà per llegir la seva configuració en arrancar. **Aquest és el "detonador"** que activa `cloud-init` a l'inici.
4.  Vés a la pestanya **Cloud-Init**.
      * Aquí pots (opcionalment) configurar un munt de coses: un usuari per defecte, una contrasenya, la teva clau SSH, o la configuració de xarxa.
      * **Per al teu cas (només regenerar IDs)**: No necessites tocar gairebé res. Simplement assegura't que la configuració de xarxa (pestanya `IP Config`) estigui en **DHCP**, o deixa-la com està. El simple fet de tenir el *drive* farà que `cloud-init` s'executi i regeneri els IDs.

### 1.2.3. Fase 3: Convertir a Plantilla i Clonar

Aquest és el flux de treball final.

1.  **Fes clic dret** sobre la VM preparada (amb `cloud-init` net i el `Cloud-Init Drive` afegit) i selecciona **`Convertir en plantilla`**.
2.  **\!Llest\!** Ara, cada vegada que clonis aquesta plantilla (ja sigui un clon complet o un **clon enllaçat**), ocorrerà el següent:
    1.  Proxmox crea la nova VM.
    2.  La VM arranca per primera vegada.
    3.  El servei `cloud-init` dins de la VM es desperta.
    4.  Detecta el `Cloud-Init Drive` i veu que és el "primer arrencada".
    5.  Automàticament **genera un nou `machine-id`** únic.
    6.  Automàticament **genera noves claus de host SSH** úniques.
    7.  El client DHCP usa el *nou* `machine-id` per demanar una IP, i el servidor DHCP li assigna una IP única.



