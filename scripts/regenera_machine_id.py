#!/usr/bin/env python3

from proxmoxer import ProxmoxAPI
from proxmoxer.core import ResourceException
import warnings
import time

"""
Si tu plantilla no lo tiene, haz esto antes de seguir clonando.

Enciende tu plantilla de Ubuntu.

Instala el agente:

Bash

sudo apt update
sudo apt install qemu-guest-agent
sudo systemctl enable qemu-guest-agent
Limpia el machine-id y las llaves SSH como vimos antes (Solución A).

Apaga la plantilla (sudo shutdown now).

En la UI de Proxmox, ve al Hardware de la plantilla, busca "QEMU Guest Agent" y ponlo en "Enabled".

Convierte esta VM a plantilla.
"""

# --- Configuración de Conexión (Admin/Pass) ---
PROXMOX_HOST = 'IP_SERVER'
ADMIN_USER = 'root@pam'
ADMIN_PASS = 'tu_password_de_admin'

# Desactivar avisos de SSL
warnings.filterwarnings("ignore")

try:
    # Conexión a la API de Proxmox
    proxmox = ProxmoxAPI(
        PROXMOX_HOST,
        user=ADMIN_USER,
        password=ADMIN_PASS,
        verify_ssl=False,
        service='PVE'
    )
    print(f"Conexión exitosa a {PROXMOX_HOST} como {ADMIN_USER}\n")
except Exception as e:
    print(f"Error al conectar con Proxmox: {e}")
    exit(1)

# --- Lista de VMs a reparar ---
# (Rellena con los VMIDs y el nodo donde están)
VM_LIST = [
    {'vmid': 10013, 'node': 'nodo3'},
    {'vmid': 10014, 'node': 'nodo3'},
    {'vmid': 10015, 'node': 'nodo3'},
    # ... añade el resto de tus VMs clonadas
]

# Comandos a ejecutar. El agente QEMU se ejecuta como root,
# por lo que no necesitamos 'sudo'.
# 'systemctl restart systemd-networkd' fuerza a pedir una nueva IP
# con el nuevo machine-id.
COMANDOS_A_EJECUTAR = """
truncate -s 0 /etc/machine-id
rm -f /var/lib/dbus/machine-id
rm -f /etc/ssh/ssh_host_*
systemctl restart systemd-networkd
"""

print("=== INICIANDO REPARACIÓN DE CLONES (VÍA GUEST AGENT) ===")

for vm in VM_LIST:
    vmid = vm['vmid']
    node = vm['node']
    
    print(f"\n--- Procesando VM {vmid} en nodo {node} ---")

    # 1. Comprobar que la VM esté encendida
    try:
        status = proxmox.nodes(node).qemu(vmid).status.current.get()
        if status['status'] != 'running':
            print(f"AVISO: VM {vmid} no está 'running'. Intentando encender...")
            proxmox.nodes(node).qemu(vmid).status.start.post()
            # Esperar a que arranque (un tiempo prudencial)
            time.sleep(20) 
    except Exception as e:
        print(f"ERROR: No se pudo obtener estado de VM {vmid}: {e}")
        continue

    # 2. Ejecutar los comandos usando el Agente QEMU
    try:
        # Usamos el parámetro 'input-data' para pasar el script a /bin/bash
        # La API es un poco peculiar
        response = proxmox.nodes(node).qemu(vmid).agent.exec.post(
            command='/bin/bash',
            **{'input-data': COMANDOS_A_EJECUTAR}
        )
        
        # El comando 'exec' devuelve un PID (Process ID) de la VM
        pid = response.get('pid')
        if pid:
            print(f"ÉXITO: Comandos enviados a VM {vmid} (PID: {pid}).")
            print("La VM regenerará IDs y reiniciará su red.")
        else:
            print(f"ERROR: No se pudo obtener PID para el comando en VM {vmid}.")
            print(f"Respuesta: {response}")

    except ResourceException as e:
        if "500" in str(e) and "guest agent not running" in str(e):
            print(f"ERROR: El QEMU Guest Agent no está instalado o activo en la VM {vmid}.")
        else:
            print(f"ERROR al ejecutar comandos en VM {vmid}: {e}")
    except Exception as e:
        print(f"ERROR inesperado con VM {vmid}: {e}")

print("\nProceso de reparación de clones finalizado.")