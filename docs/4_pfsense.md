---
title: pfSense
---

# 1. Xarxa interna i tallafocs amb pfSense a Proxmox VE

Aquesta és una configuració excel·lent i molt comuna en entorns educatius virtualitzats. En fer-ho així, creus una "bombolla" o laboratori aïllat. El que passa dins d'aquesta xarxa d'alumnes no toca la teva xarxa principal (ni la de casa/escola), i l'únic punt d'entrada/sortida és el pfSense.


## 1.1. El concepte clau: El "Pont Aïllat"

A Proxmox, els "switches virtuals" es diuen **Linux Bridges** (`vmbr`):

> Els noms dels ponts _bridges_ poden variar, però solen ser `vmbr0`, `vmbr1`, etc.

* **vmbr0 (La teva xarxa actual):** Té la teva targeta de xarxa física connectada. Dona internet a Proxmox i a la teva xarxa normal. **No assignarem aquesta per als alumnes.**
* **vmbr1 (La xarxa dels alumnes):** Crearem aquest pont **sense targeta física associada**. Serà un cable virtual que connecta les màquines dels alumnes *només* amb el pfSense.

## 1.2. Pas 1: Crear la Xarxa Privada (a Proxmox)

1.  Entra a la interfície web de Proxmox.
2.  Vés al teu node (servidor) > **System** > **Network**.
3.  Fes clic a **Create** > **Linux Bridge**.
4.  Configura-ho així:
    * **Name:** `vmbr1`
    * **IPv4/CIDR:** Deixa-ho buit (Proxmox no necessita IP aquí).
    * **Bridge ports:** **DEIXA-HO BUIT**. (Això és vital. En deixar-ho buit, assegures que cap cable físic connecta aquesta xarxa amb l'exterior. És totalment virtual).
    * **Comment:** "Xarxa_Alumnes".
5.  Fes clic a **Create** i després, molt important, al botó **Apply Configuration** a dalt.

## 1.3. Pas 2: Configurar la VM de pfSense

Quan crees (o edites) la màquina virtual per a pfSense, necessites assignar-li **dues targetes de xarxa** a la secció **Hardware**:

1.  **Targeta 1 (WAN - Internet):**
    * **Bridge:** `vmbr0`
    * **Model:** VirtIO (recomanat).
    * *Explicació:* Aquesta part del pont agafa internet del teu router real. Per al teu router, pfSense serà només un dispositiu més.
2.  **Targeta 2 (LAN - Alumnes):**
    * **Bridge:** `vmbr1` (La que acabem de crear).
    * **Model:** VirtIO.
    * *Explicació:* Aquesta part del pont serà la porta d'enllaç (Gateway) pels teus alumnes.

## 1.4. Pas 3: Configurar les VMs dels Alumnes

Per a cada màquina virtual d'un alumne (Windows, Linux, etc.):

1.  Vés a **Hardware** > **Network Device**.
2.  Edita la interfície i canvia el **Bridge** a `vmbr1`.
3.  *Resultat:* Ara aquestes màquines estan "desendollades" de la teva xarxa principal i "endollades" a la xarxa aïllada. Si encenguessis una ara, no tindria IP ni internet perquè pfSense encara no està llest.

## 1.5. Pas 4: Configuració dins de pfSense

Instal·la pfSense i arrenca la consola. Et preguntarà com assignar les interfícies:

1.  **Assign Interfaces:**
    * Et detectarà `vtnet0` i `vtnet1`.
    * Assigna **WAN** -> `vtnet0` (La que va a `vmbr0`).
    * Assigna **LAN** -> `vtnet1` (La que va a `vmbr1`).
2.  **Set Interface IP Addresses:**
    * **WAN:** Deixa-ho en DHCP (agafarà IP del teu router real) o posa-li una estàtica del teu rang real si ho prefereixes.
    * **LAN:** Aquí defines la xarxa dels alumnes. **IMPORTANT:** Usa un rang diferent al de la teva xarxa real.
        * *Exemple:* Si la teva xarxa real és `192.168.1.x`, posa a la LAN de pfSense `10.0.50.1` (màscara 24).
3.  **DHCP Server:**
    * pfSense et preguntarà si vols activar el servidor DHCP a la LAN. Diu-li que **SÍ**.
    * Rang: `10.0.50.100` a `10.0.50.200`.

# 2. Resultat Final

Tindràs aquesta topologia segura:

`Internet` -> `Router Físic` -> `Proxmox (vmbr0)` -> **(WAN) pfSense (LAN)** -> `vmbr1` -> `VM Alumne`

* **Interferència Zero:** El servidor DHCP de pfSense només "crida" per la interfície `vmbr1`. La teva xarxa de casa/escola (`vmbr0`) mai sentirà aquestes ofertes de IP.
* **Control Total:** Si vols tallar internet als alumnes, simplement bloqueges el tràfic a la LAN de pfSense, i tu continues tenint internet a Proxmox i a la resta d'equips.

**Un últim consell:** A la configuració web de pfSense, assegura't de desmarcar la casella "Block private networks" a la interfície WAN, o podries tenir problemes per accedir al panell d'administració de pfSense des del teu ordinador principal.

# 3. Accedir al tallafoc des de fora de la xarxa interna

pfSense està preconfigurat per a ser accessible a la interfície web des de dins de la xarxa interna. Per a habilitar l'accès des de fora, haurem d'entrar al shell de pfSense i executar:

```bash
pfSsh.php playback enablewebgui
```

Alternativament, des de la consola de pfSense (opció 8 - Shell), es pot executar:

```bash
easyrule pass wan tcp any any 443
```

!!! warning
    Habilitar l'accés des de la WAN pot representar un risc de seguretat. Assegura't de fer-ho només temporalment o de limitar les IPs d'origen que hi poden accedir.



# 4. Regles del tallafoc

Finalment hem d'afegir les regles al tallafoc. Ací és on comença la tasca d'investigació de quines pàgines calen i quines no per a la realització de l'examen.

Tindre en compte que al meu cas per exemple em calen sols dos pàgines:

- [aules.edu.gva.es](https://aules.edu.gva.es)
- [prg-eljust.github.io/prg](https://prg-eljust.github.io/prg)

El problema és que tant aules com github carreguen des d'altres pàgines: fonts, javascript, medidors etc.

Al meu cas he hagut d'afegir les següents pàgines per a que aules funcionara correctament:

```txt
aules.edu.gva.es
portal.edu.gva.es
matomo.gva.es
fonts.googleapis.com
fonts.gstatic.com
prg-eljust.github.io
cdn.jsdelivr.net
www.googletagmanager.com
download.oracle.com
download-cdn.jetbrains.com
download.jetbrains.com
repo1.maven.org
mvnrepository.com
cdn.cloudfare.com
```

Totes aquestes webs seràn un alias que després utilitzarem a les regles del tallafoc per a permetre l'accés.

Les regles del tallafoc seràn com les següents:

- Permetre accés a la xarxa local (LAN).
- Permetre accés a la xarxa del tallafoc (pfSense).
- Permetre l'accès a DNS (port 53).
- Permetre accés a les webs de la llista blanca (WHITE LIST).
- Bloquejar tot el demés.

# 5. Actualització

Com inicialment les màquines es clonaven dins del mateix node, totes accedien la `pfSense` sense problemes. Com s'ha modificat el script per repartir la càrrega el problema és que les màquines de distints nodes del pfSense no tenen accès al mateix, per tant, ni rebràn IP ni podràn ser filtrades

Consultats el especialista en Xarxes i Proxmox del centre, el que s'ha fet és crear un nou bridge (vmbr3) a tots els nodes, i posar-li un tag que serà el mateix en totes les màquines del cluster.

Això crea un VLAN interna compartida entre les distintes màquines del datacenter.