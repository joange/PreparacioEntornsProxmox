---
title: Anàlisi de les regles del tallafoc
---

Aquest script de configuració de **iptables** estableix un tallafoc molt restrictiu basat en una estratègia de **"Llista Blanca" (Whitelisting)**.

En resum: **Bloqueja absolutament tot el tràfic d'entrada i sortida**, i a continuació obre permisos específics només per a certs llocs web i serveis necessaris (principalment relacionats amb educació de la Generalitat Valenciana i desenvolupament de programari Java).

Ací tens el desglossament pas a pas:

### 1. Neteja i polítiques per defecte (El "Tancament")

```bash
iptables -F
iptables -X
iptables -P INPUT DROP
iptables -P OUTPUT DROP
iptables -P FORWARD DROP
```

  * **Neteja (`-F`, `-X`):** Esborra totes les regles anteriors i cadenes personalitzades. Comença des de zero.
  * **Polítiques (`-P ... DROP`):** Canvia el comportament per defecte. Si un paquet de xarxa no compleix cap regla específica de les que venen a continuació, **s'elimina (DROP)**.
      * Ningú pot entrar (`INPUT`).
      * El servidor no pot sortir a internet (`OUTPUT`).
      * El servidor no pot reenviar tràfic (`FORWARD`).

### 2. Habilitar el tràfic local (Loopback)

```bash
iptables -A INPUT -i lo -j ACCEPT
iptables -A OUTPUT -o lo -j ACCEPT
```

  * Permet que l'ordinador parle amb si mateix (interfície `lo` o localhost). Això és crucial per al funcionament dels processos del sistema operatiu.

### 3. Habilitar la resolució de noms (DNS)

```bash
iptables -A OUTPUT -p udp --dport 53 -j ACCEPT
iptables -A OUTPUT -p tcp --dport 53 -j ACCEPT
```

  * Permet sortir cap al port **53** (DNS). Sense això, el servidor no podria traduir noms com `google.com` a adreces IP.

### 4. La "Llista Blanca" de sortida (webs permeses)

El bloc gran de regles `iptables -A OUTPUT ...` permet sortir a internet a adreces específiques, però **només** per a navegació web normal (port 80/http) i segura (port 443/https).

Analitzant les IPs i dominis, aquest equip té permís per connectar amb:

  * **Infraestructura Educativa (GVA):**
      * `aules.edu.gva.es`, `portal.edu.gva.es`, `matomo.gva.es`: Plataformes educatives i de gestió de la Generalitat Valenciana.
      * Diverses IPs de l'script pertanyen a la infraestructura de la GVA.
  * **Eines de desenvolupament (Java/Programació):**
      * `download.oracle.com`: Descàrrega de Java.
      * `jetbrains.com`: Eines com IntelliJ IDEA.
      * `maven.org`, `mvnrepository.com`: Repositoris de llibreries de codi Java.
      * `prg-eljust.github.io`: Pàgina de GitHub Pages del projecte o assignatura.
  * **Recursos web comuns (CDNs i Google):**
      * `fonts.googleapis.com`, `gstatic.com`: Fonts de Google.
      * `cdn.jsdelivr.net`, `cdn.cloudflare.com`: Servidors per carregar llibreries JavaScript/CSS ràpides.
      * `googletagmanager.com`: Analítica web.

**Nota tècnica:** En usar noms de domini (ex. `aules.edu.gva.es`) en iptables, el sistema resol la IP en el moment d'executar el script. Si eixa web canvia d'IP demà, la regla deixarà de funcionar fins que recarregues l'script.

### 5. Permetre el tràfic de retorn (La regla vital)

```bash
iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
```

  * Aquesta és la regla més important de `INPUT`.
  * Encara que la política per defecte és `DROP` (bloquejar entrada), aquesta regla diu: *"Si jo (el servidor) he demanat alguna cosa cap a fora (OUTPUT permès), deixa entrar la resposta"*.
  * Sense aquesta línia, el servidor podria enviar peticions a Google, però el tallafoc bloquejaría la resposta de Google en intentar entrar.

### 6. Registre de blocatges (Logging)

```bash
iptables -A OUTPUT -j LOG --log-prefix BLOQUEJAT-FW:  --log-level 4
```

  * Qualsevol paquet de sortida que **no** haja coincidit amb les regles anteriors (és a dir, tràfic cap a una web no permesa) arribarà a aquesta última línia.
  * Abans de ser eliminat per la política per defecte (`DROP`), es guarda un registre als logs del sistema (`/var/log/syslog` o `/var/log/messages`) amb el text "BLOQUEJAT-FW:". Això serveix per auditar quin tràfic s'està intentant fer sense permís.

### Conclusió del propòsit

Aquest script configura un entorn de treball segur per a un **alumne, aula d'informàtica o servidor de desenvolupament a la Comunitat Valenciana**. Està dissenyat per permetre descarregar eines de programació (Java, Maven, JetBrains) i accedir a Aules/GVA, mentre bloqueja l'accés a qualsevol altre lloc d'Internet (xarxes socials, jocs, webs no autoritzades).
