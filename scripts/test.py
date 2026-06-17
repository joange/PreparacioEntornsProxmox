
def test_clonar():
    
    from proxmoxer import ProxmoxAPI

    host=os.getenv("PROXMOX_HOST")
    user=os.getenv("PROXMOX_USER")
    password=os.getenv("PROXMOX_PASSWORD")
    port=os.getenv("PROXMOX_PORT")
    node =os.getenv("PROXMOX_BASE_TEMPLATE_NODE")
    template_vmid=os.getenv("PROXMOX_BASE_TEMPLATE_VMID")    
    verify_ssl=os.getenv("PROXMOX_VERIFY_SSL", "False").lower() in ("true", "1", "yes")
    
    proxmox = ProxmoxAPI(
        host=host,
        user=user,
        password=password,
        port=port,
        verify_ssl=verify_ssl
    )

    print(f"Clonant la màquina {template_vmid} al node {node}...")

#   res=proxmox.nodes(node).qemu.post(  # connectat al nodo
#           vmid=1001,              # nou VMID
#           name="Prova_Clonacio",  # nou nom
#           clone=template_vmid,    # màquina original
#           full=0              # linked clone. 1 per full clone
#       )    

    res=proxmox.nodes(node).qemu(template_vmid).clone.post(
        newid=1002,
        name="ProvaClonacio",
        full=0
    )

    print(f"Màquina de prova creada.")
    print(str(res))
