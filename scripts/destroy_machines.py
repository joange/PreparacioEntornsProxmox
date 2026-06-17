import dotenv
import os
import json
from proxmoxer import ProxmoxAPI
from colorama import Fore, Style
import time

dotenv.load_dotenv()

node =os.getenv("PROXMOX_BASE_TEMPLATE_NODE")
template_vmid=os.getenv("PROXMOX_BASE_TEMPLATE_VMID")
CEPH_STORAGE_ID=os.getenv("CEPH_STORAGE_ID")






proxmox = ProxmoxAPI(
    host=os.getenv("PROXMOX_HOST"),
    user=os.getenv("PROXMOX_USER"),
    password=os.getenv("PROXMOX_PASSWORD"),
    port=os.getenv("PROXMOX_PORT"),
    verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
)


def listar_discos_ceph_cloud(storage_id: str)->list:
    """Muestra todos los volúmenes en el pool de Ceph."""
    print(f"Buscando contenido en el pool: {storage_id}")
    discs_cloud=[]
    try:
        # Nota: El endpoint de contenido (content) generalmente requiere un nodo.
        content_list = proxmox.nodes(node).storage(storage_id).content.get()
        
        print("\n--- Discos Encontrados en CEPH-ElJust ---")
        for item in content_list:
            if item.get('volid'):
                # volid es el identificador completo, e.g., 'CEPH-ElJust:vm-1003-disk-0'
                # print(f"  Volumen: {item['volid']} (Tamaño: {round(item.get('size', 0)/1024/1024)} MB)")
                if "cloudinit" in item['volid']:
                    discs_cloud.append(item['volid'])
        #print("-------------------------------------------\n")
    except Exception as e:
        print(f"ERROR inesperado al listar discos: {e}")
    
    return discs_cloud

# --- Función para eliminar un disco específico ---
def eliminar_disco_ceph(storage_id, volume_name):
    """
    Intenta eliminar un volumen RBD huérfano.
    Comprueba implícitamente la existencia usando el manejo de errores (EAFP).
    """
    # El API necesita el ID completo del volumen (volid) para el endpoint de borrado.
    volid = f"{storage_id}:{volume_name}"
    
    print(f"Intentando eliminar volumen: {volid}...")

    try:
        # Endpoint: /nodes/{node}/storage/{storageid}/content/{volid}
        # Esta es la llamada DELETE.
        proxmox.nodes(node).storage(storage_id).content(volid).delete()
        
        print(f"✅ ÉXITO: El volumen '{volid}' ha sido eliminado correctamente.")
        
    except Exception as e:
        # Código de error 404 significa que el recurso no existe.
        if '404' in str(e) or 'not found' in str(e):
            print(f"⚠️ AVISO: El volumen '{volid}' no existe o ya ha sido eliminado. Se omite el borrado.")
        else:
            print(f"❌ ERROR al intentar eliminar {volid}. Detalle: {e}")
            

def destruir_maquines_alumnes( dictalumnes:list) -> int:
        # ara anem a connectar-nos al Proxmox i crear les màquines com a clons del template base
    

    for alumne in dictalumnes:
        name=alumne["vm_name"]
        vmid=alumne["VMID"]
        print(f"Destruint màquina {name} amb VMID {vmid}...")
        print(f"Aturant la VM {vmid}...")


        try:
            # esborrem la màquina. No sabem en quin node està
            resources = proxmox.cluster.resources.get(type='vm')
            target_node = None

            for vm in resources:
                # Comparamos convirtiendo a int para evitar errores de tipo (string vs int)
                if int(vm['vmid']) == int(vmid):
                    target_node = vm['node']
                    break
                
            if target_node:
                print(f"Máquina {vmid} encontrada en el nodo: '{target_node}'.")

                res=proxmox.nodes(target_node).qemu(vmid).delete()
                time.sleep(2)  # petita pausa per evitar sobrecàrrega
                print(Fore.RED + f"☠️ Màquina {name} amb VMID {vmid} destruïda. ☠️" + Style.RESET_ALL)

            # comprovem si te un disc cloud-init penjat
            print(res)
        except Exception as e:
            print(f"ERROR al destruir la màquina {name} amb VMID {vmid}: {e}")
            continue


        borrar_alumno(alumne["username"],proxmox)

        discs_cloud=listar_discos_ceph_cloud(CEPH_STORAGE_ID)

    # Comprovem si el disc cloud-init existeix i l'esborrem
    for alumne in dictalumnes:
        cloud_disk_name=f"vm-{alumne['VMID']}-cloudinit"
        if f"{CEPH_STORAGE_ID}:{cloud_disk_name}" in discs_cloud:
            eliminar_disco_ceph(CEPH_STORAGE_ID,cloud_disk_name)
        else:
            print(f"El disc cloud-init {cloud_disk_name} no existeix. Res a esborrar.")



def borrar_alumno(username,proxmox):
    """
    Borra un usuario de Proxmox.
    La limpieza de ACLs es automática al borrar el usuario.
    """
    userid = f"{username}@pve"
    
    print(f"--- Intentando BORRAR Alumno: {username} ---")
    
    try:
        # La API para borrar un usuario es:
        # /access/users/{userid}
        proxmox.access.users(userid).delete()
        print(Fore.RED + f"☠️ Alumne {username} eliminat. ☠️" + Style.RESET_ALL)
        
    except proxmox.ResourceException as e:
        # Esto es útil si el script se re-ejecuta
        if "does not exist" in str(e):
            print(f"AVISO: El usuario {userid} no existe. Nada que borrar.")
        else:
            print(f"ERROR al borrar el usuario {userid}: {e}")
    except Exception as e:
        print(f"ERROR inesperado al borrar {userid}: {e}")
        
    print("-------------------------------------------------\n")

if __name__ == "__main__":
    print(Fore.YELLOW + "☠️Iniciant destrucció de màquines d'alumnes...☠️" + Style.RESET_ALL)
    alumnes = json.load(open("urls_examens.json"))

    destruir_maquines_alumnes(alumnes)
    print(Fore.GREEN + "Totes les màquines s'han destruït correctament." + Style.RESET_ALL)
