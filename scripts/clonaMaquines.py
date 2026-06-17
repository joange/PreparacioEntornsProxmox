import dotenv
import os
import json
from proxmoxer import ProxmoxAPI
from colorama import Fore, Style
import time

dotenv.load_dotenv()

def existe_vmid(proxmox:ProxmoxAPI, vmid:int):
    # Obtenemos la lista de todos los recursos de tipo 'vm' (incluye LXC y Qemu)
    resources = proxmox.cluster.resources.get(type='vm')
    
    # Buscamos si el vmid está en la lista de diccionarios
    return any(vm.get('vmid') == int(vmid) for vm in resources)

def wait_for_task(proxmox_instance, node, upid):
    print(f"Esperant que la tasca {upid} finalitzi...")
    
    while True:
        # Consultem l'estat de la tasca al node on s'està executant
        task = proxmox_instance.nodes(node).tasks(upid).status.get()
        
        # Si l'estat és 'stopped', la tasca ha acabat
        if task['status'] == 'stopped':
            if task['exitstatus'] == 'OK':
                print(f"Tasca {upid} completada amb èxit.")
                return True
            else:
                print(f"ERROR: La tasca {upid} ha fallat amb l'estat: {task['exitstatus']}")
                return False
        
        # Esperem 2 segons abans de tornar a preguntar per no saturar l'API
        time.sleep(2)

def crea_maquines_alumnes( dictalumnes:list) -> int:
        # ara anem a connectar-nos al Proxmox i crear les màquines com a clons del template base
    
    source_node =os.getenv("PROXMOX_BASE_TEMPLATE_NODE")
    template_vmid=os.getenv("PROXMOX_BASE_TEMPLATE_VMID")

    proxmox = ProxmoxAPI(
        host=os.getenv("PROXMOX_HOST"),
        user=os.getenv("PROXMOX_USER"),
        password=os.getenv("PROXMOX_PASSWORD"),
        port=os.getenv("PROXMOX_PORT"),
        verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
    )


    total_alumnes = len(dictalumnes)
    print(Fore.GREEN + f"✅ Connectat a Proxmox. Preparant per crear {total_alumnes} màquines..." + Style.RESET_ALL)

    copiaCompleta=-1
    while copiaCompleta not in [0,1]:
        copiaCompleta=int(input(f"""
                    Vols crear lees màquines enllaçades --> 0
                    Vols crear les màquines completes --> 1
                    """))
    print(Fore.GREEN + f"✅ Es crearan les màquines: {'Completes' if copiaCompleta == 1 else 'Enllaçades'}" + Style.RESET_ALL)

    # Selecció de nodes
    # recuperem els nodes disponibles al cluster
    nodes = proxmox.nodes.get()
    print("Nodes disponibles al cluster:")
    for idx, node_info in enumerate(nodes):
        print(f"{idx}: {node_info['node']}")

    diversos_nodes = input(f"Vols distribuir  les màquines en distints nodes? (s/n): ").lower() == 's'   
    num_màquines=[0]*len(nodes)

    print(num_màquines)
    for idx,alumne in enumerate(dictalumnes):
        vm_name=alumne["vm_name"]
        new_vmid=alumne["VMID"]

        print(f"\t Creant màquina {vm_name} amb VMID {new_vmid}...")
        # comprovem si existeix la màquina, per no copiar-la de nou
        if existe_vmid(proxmox,new_vmid):
            print(f"👌 La máquina {new_vmid} ja existeix. Passe'm a l'altra")
            continue



        if diversos_nodes:
            num=idx % len(nodes)  # Distribució circular
            destination_node = nodes[num]['node']
            num_màquines[num]+=1
        else:
            destination_node = source_node

        initial_time = time.time()
        upid=proxmox.nodes(source_node).qemu(template_vmid).clone.post(
            newid=new_vmid,
            name=vm_name,
            target=destination_node,
            full=copiaCompleta
        )

        # És important mirar la tasca al 'source_node' que és qui gestiona la clonació
        success = wait_for_task(proxmox, source_node, upid)
        final_time = time.time()
        print(f"Temps de clonació per {vm_name}: {final_time - initial_time:.2f} segons")
        
        if not success:
            print("Aturant el script degut a un error en la clonació anterior.")
            break

        print(Fore.GREEN + f"✅✅ Màquina {vm_name} amb VMID {new_vmid} creada al node {destination_node}." + Style.RESET_ALL)

        # Ara creem l'usuari i li assignem permisos
        crear_y_asignar_alumno(proxmox,alumne["username"],alumne["password"],new_vmid)

        time.sleep(2)  # petita pausa per evitar sobrecàrrega


def crear_y_asignar_alumno(proxmox,username, password, vmid):
    """
    Crea un usuario para un alumno y le da permisos
    exclusivos a su VM.
    """
    
    # El UserID completo DEBE incluir el realm
    userid = f"{username}@pve"
    
    # La ruta del recurso (la VM específica)
    vm_path = f"/vms/{vmid}"
    
    print(f"\t\tProcesando Alumno: {username} | VMID: {vmid} ---")

    # 1. Crear el usuario
    try:
        proxmox.access.users.create(
            userid=userid,
            password=password,
            enable=1,  # Asegurarse de que el usuario esté activado
            # puedes añadir más datos si quieres
            # firstname=username, 
            #email=f"{username}@dominio.com"
        )
        print(Fore.GREEN + f"✅✅✅ Usuario {userid} creado correctamente asignado a {vmid}" + Style.RESET_ALL)

    
    except Exception as e:
        # Esto es útil si el script se re-ejecuta
        if "user already exists" in str(e):
            print(f"AVISO: El usuario {userid} ya existe. Saltando creación.")
        else:
            print(f"ERROR al crear usuario {userid}: {e}")
            return # No continuar si no se pudo crear

    except Exception as e:
        print(f"ERROR inesperado al crear usuario {userid}: {e}")
        return

    # 2. Asignar permisos (Rol PVEVMUser a la VM)
    try:
        # Usamos .put() para establecer el ACL. Es idempotente.
        proxmox.access.acl.put(
            path=vm_path,
            users=userid,
            roles='PVEVMUser'  # Rol perfecto para alumnos
        )
        print(f"Permiso asignado: {userid} -> {vm_path} (Rol: PVEVMUser)")
        
    except Exception as e:
        print(f"ERROR al asignar permisos para {userid} en {vm_path}: {e}")

    print("-------------------------------------------------\n")

if __name__ == "__main__":

    alumnes = json.load(open(os.path.join(os.path.dirname(__file__), "urls_examens.json")))

    print(Fore.GREEN + f"✅ Carregats un total de {len(alumnes)} alumnes" + Style.RESET_ALL)

    crea_maquines_alumnes(alumnes)

    print("Totes les màquines s'han creat correctament.")