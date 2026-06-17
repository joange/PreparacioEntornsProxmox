
---
title: Tallafoc amb iptables
---

# IPTables

Una primera alternativa per a gestionar el tallafoc va ser utilitzar `iptables` per a restringir l'accés de les màquines virtuals clonades a només els recursos necessaris. Aquesta solució és vàlida però té algunes limitacions i inconvenients, com ara la necessitat de mantenir i actualitzar les regles del tallafoc manualment en cada màquina, o en el seu defecte en la plantilla.

> Recordem que modificar la plantilla després de crear les màquines virtuals no afecta a aquestes, per la qual cosa qualsevol canvi en les regles del tallafocs hauria de ser aplicat manualment a cada màquina virtual clonada.
> De manera alternativa podem _degradar_ la plantilla a màquina virtual normal, aplicar els canvis i tornar-la a convertir en plantilla, però això és poc pràctic i propens a errors.

Deixem ací la solució per documentar-ho, però el fet de tenir-ho centralitzat amb **pfSense** ens facilita molt la feina i és l'opció recomanada.


# Configuració del tallafocs.

S'han aplicat regles amb el firewall `iptables` per a denegar i restringir el trànsit de la màquina virtual. L'objectiu és donar accès solament a certs recursos, bloquejant l'accès a tot el contrari.

El script ha quedat com segueix. El podem anomenr `activar_firewall.sh`

```bash
#!/bin/bash

sudo iptables -F
sudo iptables -X

# Aquesta regla per als llocs que volem permetre l'accés
sudo iptables -A OUTPUT -p tcp -d aules.edu.gva.es --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d portal.edu.gva.es --dport 443 -j ACCEPT

# Aules requereix de llibreries de google 
sudo iptables -A OUTPUT -p tcp -d fonts.googleapis.com --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d www.googletagmanager.com --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d www.google-analytics.com --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d cdnjs.cloudflare.com --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d fonts.gstatic.com --dport 443 -j ACCEPT
sudo iptables -A OUTPUT -p tcp -d gva.es --dport 443 -j ACCEPT


# manternir les connexions establertes
sudo iptables -A OUTPUT -m conntrack --ctstate ESTABLISHED,RELATED -j ACCEPT

# finalmnet, bloquejar tot el demés
sudo iptables -P INPUT DROP
sudo iptables -P FORWARD DROP
sudo iptables -P OUTPUT DROP
```

Per a llançar el script aquest és recomanable:

- Donar permisos d'execució: `chmod +x activar_firewall.sh`.
  - Això fa que es puga executar directament.
- Fer-lo propietat de root: `sudo chown root:root activar_firewall.sh`
  - Canviem el propietari, ja que el script utilitza `sudo` per a executar ordres amb privilegis elevats.
- Fer que puga ser executat per tot-hom, activant el `sticky bit`: `sudo chmod +s activar_firewall.sh`
  - Això fa que quan algu l'executa, s'executa amb els privilegis del propietari (root en aquest cas).


Aquest script s'ha d'executar cada vegada que s'inicia la sessió de la màquina virtual en l'usuari `alumne`. Un problema és que aquest usuari `alumne` no té permisos de superusuari per a executar les ordres `iptables`. 

La solució és utilitzar `sudo` sense contrasenya per a aquestes ordres específiques, es pot fer editant el fitxer `/etc/sudoers` amb l'editor `visudo` i afegint la següent línia:

```sh
alumne ALL=(ALL:ALL) NOPASSWD: /sbin/iptables
alumne ALL=(ALL:ALL) NOPASSWD: /etc/activar_firewall.sh
```

Ara només ens resta indicar en l'inici de sessió de l'usuari `alumne` que s'executa aquest script. Això es pot fer afegint la següent línia al fitxer `~/.bashrc` de l'usuari `alumne`:

```bash
sudo /etc/activar_firewall.sh
```

També pot fer-se en l'inici de l'entorn gràfic, depenent de l'utilitzat (GNOME, KDE, XFCE, etc.) i fent servir l'estandar `autostart` o l'eina pròpia de l'entorn d'escriptori per a afegir aplicacions d'inici.

```sh
mkdir -p ~/.config/autostart
nano ~/.config/autostart/el-meu-script.desktop
```

amb el següent contingut l'arxiu `el-meu-script.desktop`:

```sh
[Desktop Entry]
Type=Application
Name=El Meu Script
Comment=Executa el meu script a l'inici
Exec=/etc/activar_firewall.sh
Terminal=false
```

Amb tot això ja tenim la màquina virtual preparada per a ser clonada i utilitzada com a plantilla per a futures màquines virtuals dels alumnes.

Recorda de que el password d'administrador de la màquina virtual **NO HA DE SER CONEGUT** pels alumnes i de llançar les actualitzacions de seguretat abans de clonar-la.

# Retornar la connexió

Per a tornar la connexió a la màquina virtual a l'estat inicial, només cal eliminar les regles del tallafocs i establir les polítiques per defecte a ACCEPT. Això es pot fer amb el següent script:

```bash
#!/bin/bash

sudo iptables -F
sudo iptables -X
sudo iptables -P INPUT ACCEPT
sudo iptables -P FORWARD ACCEPT
sudo iptables -P OUTPUT ACCEPT
```

Això ens deixarà la màquina virtual sense cap restricció de connexió.
