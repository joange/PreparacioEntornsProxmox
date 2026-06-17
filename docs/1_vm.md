---
title: Màquina Virtual Base
---


# 1. Instal·lació de la màquina virtual base

## 1.1. Software de Base

S'ha instal·lat una màquina virtual amb Ubuntu 24.04 LTS i s'han instal·lat les següents eines i configuracions:

- Navegador web: Firefox
- Eines de programació: Visual Studio Code, Python, Git, IntelliJ IDEA, Thonny
- S'ha configurat el IntelliJ IDEA amb els JDK i plugins més habituals
- Afegir per a cada necessitat la solució més adient


## 1.2. Creació de la plantilla

A continuació, des de dins de Proxmox, anem a realitzar les accions importants de clonar la màquina i convertir-la en plantilla.

## 1.3. Clonar la màquina virtual 

Clonarem la màquina creada per a tindre sempre una còpia de seguretat de l'original. La clonació es realitzarà de la següent manera:

1. Amb la màquina virtual apagada, fem clic dret sobre la màquina virtual i seleccionem l'opció "Clonar".


2. Convertir-la en plantilla (template) per a futures màquines virtuals. Això ens servirà com a base per a crear noves màquines virtuals de manera ràpida i senzilla. La idea és crear-les de manera que s'enllacen a aquesta plantilla, estalviant espai en disc i temps de creació. Amb els passos següents:

   1. Fem clic dret sobre la màquina virtual clonada i seleccionem l'opció "Convertir a plantilla" (Convert to Template).
   2. Confirmem l'acció i esperem que el procés es completi.

![alt text](image.png)

## 1.4. Modificacions posteriors a la clonació

Si necessitem fer qualssevol modificació a la màquina virtual clonada, com ara instal·lar programari addicional o canviar configuracions específiques, podem fer-ho seguint aquests passos:
1. Fem clic dret sobre la plantilla i seleccionem l'opció "Desconvertir de plantilla" (Convert to VM).
2. Realitzem les modificacions necessàries a la màquina virtual.
3. Un cop finalitzades les modificacions, podem tornar a convertir-la en plantilla seguint els passos descrits anteriorment.

!!! warning
    Al proxmox no funciona la opcio de "Convert to VM" des del botó de la dreta del ratolí. Cal anar al Shell del node de Proxmox i executar la següent comanda:

    ```bash
    qm set VMID --template 0
    ```

    sent el VMID el número de la màquina virtual que volem desconvertir de plantilla a VM normal.

    ![alt text](image-1.png)
