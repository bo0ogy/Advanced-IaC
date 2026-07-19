# Prerequisites

## System Requirements

### Control Node
- **OS**: Linux (Ubuntu 20.04+, CentOS 8+, RHEL 8+) or Windows 10/11 with WSL2
- **CPU**: 2 cores minimum, 4 cores recommended
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 20GB free space
- **Network**: SSH access to target systems

### Target Systems

#### Windows Hosts
- **OS**: Windows 10/11, Windows Server 2016/2019/2022
- **PowerShell**: 5.1 or later
- **WinRM**: Enabled and configured
- **Network**: Port 5986 (HTTPS) open
- **Memory**: 2GB RAM minimum

#### Linux Hosts
- **OS**: Ubuntu 18.04+, CentOS 7+, RHEL 7+, Debian 9+
- **SSH**: OpenSSH server installed and running
- **Python**: Python 3.6+ or Python 2.7+
- **Network**: Port 22 open
- **Memory**: 1GB RAM minimum

### Central Server (Optional)
- **OS**: Ubuntu 20.04+ or CentOS 8+
- **CPU**: 4 cores minimum
- **Memory**: 8GB RAM minimum, 16GB recommended
- **Storage**: 100GB+ SSD storage
- **Network**: Ports 80, 443, 514, 1514 open

## Software Requirements

### Control Node Software
```bash
# Install Ansible
pip install ansible

# Required Python packages
pip install pywinrm requests kerberos

# Optional: Ansible collections
ansible-galaxy collection install community.windows
ansible-galaxy collection install ansible.posix
```

### Windows Prerequisites
```powershell
# Enable WinRM over HTTPS
Enable-PSRemoting -Force
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint (Get-ChildItem -Path Cert:\LocalMachine\My | Where-Object {$_.Subject -match "CN=$env:COMPUTERNAME"}).Thumbprint -Force

# Configure firewall
New-NetFirewallRule -DisplayName "Windows Remote Management (HTTPS-In)" -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow
```

### Linux Prerequisites
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip openssh-server

# CentOS/RHEL
sudo yum install -y python3 python3-pip openssh-server
```

## Network Requirements

### Port Requirements
- **Control Node → Windows**: 5986 (WinRM HTTPS)
- **Control Node → Linux**: 22 (SSH)
- **Agents → Central Server**: 80, 443, 514, 1514
- **Discovery**: ICMP, 22, 135, 445, 3389

### Firewall Configuration
Ensure the following ports are allowed:
- Outbound from control node to all target systems
- Inbound to central server from agents
- Return traffic for established connections

## Permissions Required

### Windows
- Local Administrator privileges
- Remote Desktop Users (for RDP access)
- WinRM access permissions

### Linux
- sudo or root privileges
- SSH key-based authentication
- Package installation permissions

## Security Considerations

### Authentication
- Use SSH key pairs for Linux systems
- Use certificate-based authentication for WinRM
- Implement Ansible Vault for credential storage

### Network Security
- Use VPN or dedicated management network
- Implement network segmentation
- Use TLS 1.2+ for all communications

## Environment Setup

### Environment Variables
```bash
export ANSIBLE_HOST_KEY_CHECKING=False
export ANSIBLE_INVENTORY_ENABLED=host_list,script
export ANSIBLE_ROLES_PATH=./roles
```

### Ansible Configuration
Copy `ansible.cfg` to your project directory and customize as needed.

## Validation Checklist

- [ ] Ansible installed and accessible
- [ ] Network connectivity to target systems
- [ ] WinRM configured on Windows hosts
- [ ] SSH key-based auth to Linux hosts
- [ ] Firewall rules configured
- [ ] Required ports open and accessible
- [ ] Appropriate permissions granted
- [ ] DNS resolution working (or use IP addresses)
