# Infrastructure as Code (IaC) for VMware Workstation 17

Automating the deployment of virtual machines on a local hypervisor like VMware Workstation requires a slightly different approach than cloud environments or enterprise VMware vSphere (ESXi/vCenter). 

Out of the box, Terraform does not have an official HashiCorp provider for VMware Workstation. However, we can use the **community Terraform provider (`elsudano/vmworkstation`)** along with the VMware Workstation REST API (`vmrest`).

Considering your laptop's specifications (i7 13th Gen, 16GB RAM, 200GB Storage), careful resource management is crucial since Wazuh (specifically the indexer/dashboard) can be highly memory-intensive.

---

## 1. Resource Planning (16GB RAM Limit)

Since you have 16GB of RAM, your host OS (Linux) will need at least 4-6GB to run smoothly. This leaves around **10GB of RAM** for your VMs.

Here is a recommended baseline for your topology:
- **Wazuh Server (All-in-one):** 5 GB RAM, 2 vCPUs, 50 GB Disk 
- **GLPI Server:** 2 GB RAM, 1 vCPU, 20 GB Disk
- **Test Client (Linux/Windows):** 2 GB RAM, 1 vCPU, 30 GB Disk
- **Total VM Allocation:** 9 GB RAM, 100 GB Disk

This fits perfectly within your 16GB RAM and 200GB storage budget.

---

## 2. Enabling VMware REST API (`vmrest`)

Before Terraform can talk to VMware Workstation, you must start the VMware REST API daemon natively included in Workstation Pro.

1. Open your terminal.
2. Configure credentials for `vmrest` (you only need to do this once):
   ```bash
   vmrest -c
   ```
   *It will prompt you to create a Username and Password. Remember these for Terraform.*
3. Start the API server:
   ```bash
   vmrest
   ```
   *You should see output indicating it is listening on `http://127.0.0.1:8697`.*

> Keep the terminal running `vmrest` open in the background, or set it up as a `systemd` service if you want it always on.

---

## 3. The Terraform Configuration

Create a new directory for your project (e.g., `~/ansible-automation-project/terraform-vmware`) and add these files.

### `main.tf`
```hcl
terraform {
  required_providers {
    vmworkstation = {
      source  = "elsudano/vmworkstation"
      version = "2.0.1" # Check the registry for the latest version
    }
  }
}

provider "vmworkstation" {
  user     = var.vmrest_user
  password = var.vmrest_password
  url      = "http://127.0.0.1:8697/api"
  https    = false
}

# 1. Wazuh Server
resource "vmworkstation_vm" "wazuh_server" {
  sourceid     = var.ubuntu_base_vm_id # ID of your template VM
  display_name = "Wazuh-Server"
  description  = "All-in-one Wazuh Deployment"
  processors   = 2
  memory       = 5120 # 5 GB in MB
}

# 2. GLPI Server
resource "vmworkstation_vm" "glpi_server" {
  sourceid     = var.ubuntu_base_vm_id
  display_name = "GLPI-Server"
  description  = "ITSM GLPI Server"
  processors   = 1
  memory       = 2048 # 2 GB in MB
}

# 3. Wazuh Client
resource "vmworkstation_vm" "wazuh_client" {
  sourceid     = var.ubuntu_base_vm_id
  display_name = "Wazuh-Client-Ubuntu"
  description  = "Client monitored by Wazuh"
  processors   = 1
  memory       = 2048
}
```

### `variables.tf`
```hcl
variable "vmrest_user" {
  description = "Username for vmrest"
  type        = string
}

variable "vmrest_password" {
  description = "Password for vmrest"
  type        = string
  sensitive   = true
}

variable "ubuntu_base_vm_id" {
  description = "The ID of the base Ubuntu VM to clone from"
  type        = string
  # You get this ID by querying the API: 
  # curl -u <user>:<pass> -X GET http://127.0.0.1:8697/api/vms
}
```

### How this works:
The `elsudano/vmworkstation` provider essentially acts as an orchestrator that **clones** an existing VM. You must create a base "Template" VM in Workstation (e.g., a clean Ubuntu Server 22.04 or 24.04 install), get its ID using a `curl` call to the `vmrest` API, and pass that ID to Terraform. Terraform will then clone this VM and adjust CPU/RAM.

---

## 4. An Industry Alternative: Vagrant + Ansible

While using Terraform for VMware Workstation is possible, it is quite "clunky" because it relies heavily on cloning pre-made manual VMs via the REST API. 

For **local hypervisors (Workstation/VirtualBox)**, the industry standard for IaC is actually **HashiCorp Vagrant**. 

With Vagrant, you don't even need to make a base VM. Vagrant downloads official base boxes (like Ubuntu Server) automatically, configures their IP addresses, allocates RAM/CPU, and then completely hands over the setup to **Ansible** to install GLPI and Wazuh. 

**Example Vagrantfile:**
```ruby
Vagrant.configure("2") do |config|
  # Use the VMware Desktop provider
  config.vm.provider "vmware_desktop" do |v|
    v.gui = false
  end

  # GLPI Server
  config.vm.define "glpi" do |glpi|
    glpi.vm.box = "bento/ubuntu-22.04"
    glpi.vm.network "private_network", ip: "192.168.50.10"
    glpi.vm.provider "vmware_desktop" do |v|
      v.memory = "2048"
      v.cpus = 1
    end
  end

  # Wazuh Server
  config.vm.define "wazuh" do |wazuh|
    wazuh.vm.box = "bento/ubuntu-22.04"
    wazuh.vm.network "private_network", ip: "192.168.50.20"
    wazuh.vm.provider "vmware_desktop" do |v|
      v.memory = "5120"
      v.cpus = 2
    end
  end
end
```
With Vagrant, spinning up your entire lab from scratch is just `vagrant up`.

---

## Recommended Next Steps

1. **Pick your hypervisor orchestrator**: Decide if you want to stick with **Terraform + vmrest** (you'll need to manually install a base Ubuntu VM first) or shift to **Vagrant** (which is significantly more powerful for VMware Workstation).
2. **Ansible Automation**: Once the VMs are running (via either tool), use **Ansible** (which you already have in `~/ansible-automation-project`) to connect to them via SSH and automatically install the GLPI server, Wazuh indexer/manager, and Wazuh agents.
