---
title: Objectiu del treball
---

# 1. Documentació per a la gestió de màquines virtuals a Proxmox

Aquest document és una guia de com preparar un conjunt de màquines virtuals per als alumnes, de manera que tinguen un entorn tancat d'execució de tasques i exàmens de manera segura i aïllada de la resta de la xarxa i d'internet.

## 1.1. Objectius

Es pretén que tinguen accès sols a certes plataformes educatives i a certs serveis, evitant l'ús de pàgines web, intel·ligència artificial i altres eines que puguen facilitar la realització de les tasques i exàmens.

## 1.2. Procés de creació i gestió de màquines virtuals

1. Es crearà una màquina virtual de base i es configurà en ella tot el necessari.
2. Aquesta màquina desenvolupada en proxmox serà clonada per tindre una còpia inicial de base.
3. Aquesta màquina serà **promocionada a plantilla (template)** per a que es puga utilitzar com a base per a futures màquines virtuals.
4. Es crearà un script que automatitze la clonació de màquines virtuals a partir de la plantilla creada.
5. Aquest script crearà també els usuaris dins del portal de proxmox i els assignarà els permisos necessaris per a que puguen accedir a la consola de les màquines virtuals creades. Sols podran accedir a la màquina virtual que se'ls ha assignat.
6. De la mateixa manera, aquest script podrà eliminar les màquines virtuals quan ja no siguen necessàries.

## 1.3. Tecnologies utilitzades

- **Proxmox VE**: Plataforma de virtualització que permet la gestió de màquines virtuals i contenidors.
- **Python**: Llenguatge de programació utilitzat per a desenvolupar l'script d'automatització. S'ha fet servir la api de proxmox per a gestionar les màquines virtuals i els usuaris. <https://pve.proxmox.com/pve-docs/api-viewer/index.html>
- Editors de codi: **Visual Studio Code**, PyCharm, IntelliJ IDEA, etc.
- Tallafocs en linux: Podem escollir entre UFW, iptables, firewalld, etc. Finalment hem optat per **pfSense** per a la seua facilitat d'ús i gestió gràfica.
- Sistema operatiu de les màquines virtuals: **Ubuntu 24.04 LTS**.
- Supports de intel·ligència artificial: ChatGPT, **Gemini**, GitHub Copilot, etc.
- **cloud-init**: Eina per a la configuració automàtica de màquines virtuals en el seu primer arrencada.
  

