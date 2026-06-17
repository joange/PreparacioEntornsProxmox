from proxmoxer import ProxmoxAPI
import dotenv
import os

dotenv.load_dotenv()


# Connexió al servidor Proxmox
proxmox = ProxmoxAPI(
    host=os.getenv("PROXMOX_HOST"),
    user=os.getenv("PROXMOX_USER"),
    password=os.getenv("PROXMOX_PASSWORD"),
    port=os.getenv("PROXMOX_PORT"),
    verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
)
# Llista de màquines virtuals i contenidors
for node in proxmox.nodes.get():
    print(f"Node: {node['node']}")
    vms = proxmox.nodes(node['node']).qemu.get()
    containers = proxmox.nodes(node['node']).lxc.get()

    print("  Virtual Machines:")
    for vm in vms:
        print(f"    VMID: {vm['vmid']}, Name: {vm.get('name', 'N/A')}, Status: {vm['status']}")

    print("  Containers:")
    for ct in containers:
        print(f"    CTID: {ct['vmid']}, Name: {ct.get('name', 'N/A')}, Status: {ct['status']}") 