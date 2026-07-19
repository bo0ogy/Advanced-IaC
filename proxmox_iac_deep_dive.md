# Deep Dive: Proxmox VE for Infrastructure as Code (IaC)

If you are looking to deploy your GLPI and Wazuh infrastructure into a real, production-ready environment that you fully control (without the monthly costs of AWS/Azure), **Proxmox Virtual Environment (VE)** is arguably the best "middle ground" in the industry right now. It provides enterprise-class features (like VMware vSphere) but is completely free and open-source.

This document dives deep into how you would orchestrate an IaC pipeline targeting a Proxmox server instead of a local desktop.

---

## 1. Why Proxmox for your GLPI/Wazuh Project?

If you were to sell this setup as a "SOC-in-a-Box" or a turnkey IT service to a small business, running it on Proxmox is an incredibly strong proposition. 

*   **Cost:** VMware vSphere licensing is incredibly expensive (and recently changed under Broadcom). Proxmox is free, making your project highly profitable.
*   **Hardware Efficiency:** Because Proxmox is a Type-1 hypervisor installed directly onto the bare metal (a server or even a repurposed desktop PC), it strips away the overhead of running a host OS like Windows/Linux underneath.
*   **Containers vs VMs:** Proxmox natively supports **LXC (Linux Containers)** alongside standard VMs. This means if you wanted to deploy a super lightweight Wazuh agent or GLPI node, you could do it using 1/10th of the RAM a full VM requires.

---

## 2. The Proxmox IaC Workflow

When you target Proxmox with Terraform, the core concept you rely on is **Cloud-Init**. 

**Cloud-Init** is the industry standard for customizing cloud instances. Instead of doing a manual graphical installation of Ubuntu Server (clicking next, typing a username, setting a password), Cloud-Init injects your SSH keys, IP addresses, and user profiles directly into the OS kernel *during* the very first boot.

### The 3-Step Proxmox Pipeline:

1.  **Manual Preparation (Done Once):** You download an official Cloud-Init image of Ubuntu Server (e.g., `ubuntu-22.04-server-cloudimg-amd64.img`), load it into Proxmox, and convert it into a "Proxmox Template" (let's say it gets assigned ID: 9000).
2.  **Terraform Execution:** Your Terraform code connects to the Proxmox API. It clones Template 9000 into three new VMs (GLPI Server, Wazuh Server, Wazuh Client). Before Terraform powers them on, it injects a Cloud-Init configuration defining their static IP addresses and injecting your Ansible SSH keys.
3.  **Ansible Execution:** The VMs boot up fully configured with network access. Ansible connects via SSH instantly and installs your software.

---

## 3. Terraform Code Example (Proxmox)

To do this, you would use the `Telmate/proxmox` or `bpg/proxmox` community providers. Here is what your infrastructure deployment would look like for the Wazuh server:

### `main.tf`
```hcl
terraform {
  required_providers {
    proxmox = {
      source  = "telmate/proxmox"
      version = "2.9.14"
    }
  }
}

provider "proxmox" {
  pm_api_url          = "https://192.168.1.100:8006/api2/json" # Your Proxmox Server IP
  pm_api_token_id     = "terraform@pam!my_token_id"
  pm_api_token_secret = "your-secret-token"
  pm_tls_insecure     = true
}

resource "proxmox_vm_qemu" "wazuh_server" {
  name        = "Wazuh-Server"
  desc        = "All-in-one Wazuh Deployment"
  target_node = "pve" # The name of your Proxmox Physical Node

  # Cloning the Cloud-Init Template
  clone = "ubuntu-2204-cloudinit-template"

  # Hardware Allocation
  cores   = 2
  sockets = 1
  memory  = 5120

  # Cloud-Init Network Configuration
  os_type = "cloud-init"
  ipconfig0 = "ip=192.168.1.20/24,gw=192.168.1.1"
  ciuser    = "ansibleadmin"
  sshkeys   = <<EOF
  ssh-rsa AAAAB3NzaC1yc2E... your_ssh_public_key
  EOF
}
```

---

## 4. Comparing Proxmox against Local Workstation

| Feature | VMware Workstation 17 (Local) | Proxmox VE (Server) |
| :--- | :--- | :--- |
| **Where does it run?** | On your laptop, inside your Linux Desktop | Runs on a dedicated physical machine |
| **Performance Overhead**| High (sharing resources with your browser, etc.) | Low (100% dedicated to running VMs) |
| **API Robustness** | Workable but clunky (`vmrest`) | Enterprise-Grade native API |
| **Terraform Workflow** | Requires manual VM clones | Uses professional **Cloud-Init** |
| **Production Readiness**| For testing/labs only | Highly stable, used by large businesses |

---

## 5. Strategic Advice for Your Setup

If you want to move toward this in the future, you do **not** need a massive enterprise server. 
Many DevOps engineers buy a cheap, refurbished mini-PC (like a Dell OptiPlex or Lenovo ThinkCentre with an i5 and 32GB of RAM for ~$150), install Proxmox directly onto it, and plug it into a home router. 

This creates an incredibly powerful, dedicated "Private Cloud" for you to execute your Terraform scripts against, without interfering with your laptop's resources.
