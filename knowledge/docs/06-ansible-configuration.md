# Ansible Configuration

## Overview

This guide covers the complete Ansible configuration for the automation lab, including control node setup, inventory management, and playbook organization.

## Ansible Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Control Node  │    │   Inventory     │    │   Playbooks     │
│                 │    │                 │    │                 │
│   Ansible Core  │────│   Host Groups   │────│   Tasks         │
│   Modules       │    │   Variables     │    │   Roles         │
│   Plugins       │    │   Credentials   │    │   Templates     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │   Target Hosts  │
                    │                 │
                    │   Windows       │
                    │   Linux         │
                    │   Network       │
                    └─────────────────┘
```

## Control Node Setup

### Installation
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install -y python3 python3-pip python3-venv

# Create virtual environment
python3 -m venv ansible-env
source ansible-env/bin/activate

# Install Ansible and dependencies
pip install ansible
pip install pywinrm requests kerberos
pip install ansible-lint jmespath

# Install collections
ansible-galaxy collection install community.windows
ansible-galaxy collection install ansible.posix
ansible-galaxy collection install community.general
```

### Directory Structure
```bash
ansible-automation-lab/
├── ansible.cfg              # Main configuration file
├── inventory/               # Inventory files and scripts
│   ├── hosts.ini           # Static inventory
│   ├── dynamic_inventory.py # Dynamic inventory script
│   └── group_vars/         # Group variables
├── playbooks/              # Main playbooks
├── roles/                  # Reusable roles
├── scripts/                # Helper scripts
├── files/                  # Static files
├── templates/              # Jinja2 templates
└── logs/                   # Execution logs
```

## Ansible Configuration

### ansible.cfg
```ini
[defaults]
# Inventory configuration
inventory = ./inventory/
host_key_checking = False
timeout = 30
retry_files_enabled = False

# Paths
roles_path = ./roles
collections_paths = ./collections:/usr/share/ansible/collections
log_path = ./logs/ansible.log

# Connection configuration
forks = 20
gather_facts = smart
fact_caching = memory
fact_caching_timeout = 86400

# Output configuration
stdout_callback = yaml
callback_whitelist = profile_tasks, timer
display_skipped_hosts = yes
display_ok_hosts = yes

# Privilege escalation
become_method = sudo
become_ask_pass = False

# Vault configuration
vault_password_file = ~/.ansible_vault_password

# SSH configuration
ssh_args = -o ControlMaster=auto -o ControlPersist=60s -o StrictHostKeyChecking=no
pipelining = True

[ssh_connection]
ssh_args = -o ControlMaster=auto -o ControlPersist=60s -o StrictHostKeyChecking=no
pipelining = True
control_path = %(directory)s/%%h-%%r

[winrm]
transport = ntlm
port = 5986
connection_timeout = 30
read_timeout = 30
operation_timeout = 30
```

### Environment Variables
```bash
# ~/.bashrc or ~/.zshrc
export ANSIBLE_CONFIG=/path/to/ansible-automation-lab/ansible.cfg
export ANSIBLE_HOST_KEY_CHECKING=False
export ANSIBLE_INVENTORY_ENABLED=host_list,script,yaml,ini
export ANSIBLE_ROLES_PATH=/path/to/ansible-automation-lab/roles
export ANSIBLE_LOG_PATH=/path/to/ansible-automation-lab/logs/ansible.log

# WinRM specific
export ANSIBLE_WINRM_SERVER_CERT_VALIDATION=ignore
export ANSIBLE_WINRM_TRANSPORT=ntlm
```

## Inventory Management

### Static Inventory (hosts.ini)
```ini
# Production Environment
[production]
linux-prod-01.example.com
linux-prod-02.example.com
windows-prod-01.example.com
windows-prod-02.example.com

# Development Environment
[development]
linux-dev-01.example.com
windows-dev-01.example.com

# Windows Servers
[windows]
windows-prod-01.example.com
windows-prod-02.example.com
windows-dev-01.example.com

[windows:vars]
ansible_connection=winrm
ansible_winrm_transport=ntlm
ansible_winrm_server_cert_validation=ignore
ansible_port=5986
ansible_user=DOMAIN\ansible
ansible_become_user=DOMAIN\ansible
ansible_become_method=runas

# Linux Servers
[linux]
linux-prod-01.example.com
linux-prod-02.example.com
linux-dev-01.example.com

[linux:vars]
ansible_connection=ssh
ansible_user=ansible
ansible_become=yes
ansible_become_method=sudo
ansible_ssh_private_key_file=~/.ssh/ansible_id_rsa

# Database Servers
[database]
db-prod-01.example.com
db-prod-02.example.com

[database:vars]
ansible_connection=ssh
ansible_user=ansible
ansible_become=yes
ansible_python_interpreter=/usr/bin/python3

# Web Servers
[web]
web-prod-01.example.com
web-prod-02.example.com
web-dev-01.example.com

# Monitoring Servers
[monitoring]
monitor-prod-01.example.com

# Group of Groups
[servers:children]
windows
linux
database
web
monitoring

# Environment Groups
[production:children]
production

[development:children]
development
```

### Dynamic Inventory Script
```python
#!/usr/bin/env python3
"""
Dynamic inventory script for Ansible automation lab
Integrates with various sources: network discovery, cloud providers, CMDB
"""

import json
import sys
import argparse
import os
from pathlib import Path

class DynamicInventory:
    def __init__(self):
        self.inventory = {
            '_meta': {
                'hostvars': {}
            },
            'all': {
                'children': []
            }
        }
    
    def add_host(self, hostname, groups=None, variables=None):
        """Add host to inventory"""
        if groups is None:
            groups = []
        if variables is None:
            variables = {}
        
        # Add to groups
        for group in groups:
            if group not in self.inventory:
                self.inventory[group] = []
            if hostname not in self.inventory[group]:
                self.inventory[group].append(hostname)
        
        # Add host variables
        self.inventory['_meta']['hostvars'][hostname] = variables
    
    def load_from_file(self, filename):
        """Load hosts from file"""
        try:
            with open(filename, 'r') as f:
                hosts = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            
            for host in hosts:
                self.add_host(host, ['ungrouped'])
        except FileNotFoundError:
            print(f"Warning: {filename} not found")
    
    def discover_network(self, network_range):
        """Discover hosts on network"""
        # This would integrate with network_scan.py
        pass
    
    def load_from_cloud(self, provider):
        """Load hosts from cloud provider"""
        # AWS, Azure, GCP integration
        pass
    
    def generate_inventory(self):
        """Generate final inventory"""
        return json.dumps(self.inventory, indent=2)

def main():
    parser = argparse.ArgumentParser(description='Dynamic inventory generator')
    parser.add_argument('--list', action='store_true', help='List inventory')
    parser.add_argument('--host', help='Get host variables')
    parser.add_argument('--file', help='Load hosts from file')
    parser.add_argument('--network', help='Discover network range')
    
    args = parser.parse_args()
    
    inventory = DynamicInventory()
    
    # Load static hosts
    if args.file:
        inventory.load_from_file(args.file)
    
    # Network discovery
    if args.network:
        inventory.discover_network(args.network)
    
    if args.list:
        print(inventory.generate_inventory())
    elif args.host:
        hostvars = inventory.inventory.get('_meta', {}).get('hostvars', {})
        print(json.dumps(hostvars.get(args.host, {}), indent=2))
    else:
        print(inventory.generate_inventory())

if __name__ == '__main__':
    main()
```

## Group Variables

### group_vars/all.yml
```yaml
---
# Global variables
ansible_user: ansible
ansible_ssh_private_key_file: ~/.ssh/ansible_id_rsa

# Common packages
common_packages:
  - curl
  - wget
  - unzip
  - git

# Time settings
timezone: UTC
ntp_servers:
  - 0.pool.ntp.org
  - 1.pool.ntp.org
  - 2.pool.ntp.org

# Logging
log_level: INFO
log_retention_days: 30

# Security
ssh_key_algorithm: ed25519
ssh_key_bits: 4096

# Monitoring
monitoring_enabled: true
monitoring_server: monitor-prod-01.example.com
monitoring_port: 514

# Backup
backup_enabled: true
backup_retention_days: 7
backup_location: /backup
```

### group_vars/windows.yml
```yaml
---
# Windows-specific variables
ansible_connection: winrm
ansible_winrm_transport: ntlm
ansible_winrm_server_cert_validation: ignore
ansible_port: 5986
ansible_become_method: runas

# Windows paths
windows_temp_dir: C:\temp
windows_program_files: C:\Program Files
windows_program_files_x86: C:\Program Files (x86)

# Windows features
windows_features:
  - TelnetClient
  - NetFx3
  - NetFx4Extended-ASPNET45
  - Microsoft-Windows-NetFx3-OC-Package
  - Microsoft-Windows-NetFx4-US-OC-Package

# Windows packages
windows_packages:
  - 7zip
  - notepadplusplus
  - googlechrome

# Service accounts
service_account: DOMAIN\svc_ansible
service_password: "{{ vault_service_password }}"

# Windows monitoring
windows_perfmon_counters:
  - \Processor(_Total)\% Processor Time
  - \Memory\Available MBytes
  - \PhysicalDisk(_Total)\Avg. Disk Queue Length
  - \Network Interface(*)\Bytes Total/sec
```

### group_vars/linux.yml
```yaml
---
# Linux-specific variables
ansible_connection: ssh
ansible_become_method: sudo
ansible_python_interpreter: /usr/bin/python3

# Linux paths
linux_temp_dir: /tmp
linux_config_dir: /etc
linux_log_dir: /var/log

# Linux packages
linux_packages:
  - htop
  - iotop
  - nethogs
  - vim
  - tree
  - rsync

# Linux services
linux_services:
  - sshd
  - cron
  - rsyslog

# File permissions
file_permissions:
  config: '0644'
  executable: '0755'
  private: '0600'

# Linux monitoring
linux_monitoring_tools:
  - collectd
  - nagios-plugins
  - zabbix-agent
```

## Playbook Structure

### Master Playbook (site.yml)
```yaml
---
# Site-wide orchestration playbook
- name: Network Discovery
  import_playbook: playbooks/discovery.yml
  tags: ['discovery', 'never']

- name: WinRM Configuration
  import_playbook: playbooks/winrm_setup.yml
  tags: ['winrm', 'setup']

- name: Connectivity Tests
  import_playbook: playbooks/connectivity_test.yml
  tags: ['test', 'validation']

- name: GLPI Deployment
  import_playbook: playbooks/glpi.yml
  tags: ['glpi', 'deployment']

- name: Wazuh Deployment
  import_playbook: playbooks/wazuh.yml
  tags: ['wazuh', 'deployment']

- name: Final Validation
  import_playbook: playbooks/validation.yml
  tags: ['validation', 'always']
```

## Best Practices

### 1. Security
```yaml
# Use Ansible Vault for sensitive data
ansible-vault create group_vars/all/vault.yml
ansible-vault edit group_vars/all/vault.yml

# Reference vault variables
database_password: "{{ vault_database_password }}"
```

### 2. Idempotency
```yaml
# Always check before modifying
- name: Check if package is installed
  package_facts:
    manager: auto
  
- name: Install package only if not present
  package:
    name: "{{ item }}"
    state: present
  when: item not in ansible_facts.packages
  loop: "{{ required_packages }}"
```

### 3. Error Handling
```yaml
# Use block/rescue for error handling
- name: Critical task with error handling
  block:
    - name: Perform critical operation
      command: /path/to/critical/script
  rescue:
    - name: Handle failure
      debug:
        msg: "Critical operation failed, initiating rollback"
    - name: Rollback changes
      command: /path/to/rollback/script
```

## Validation Checklist

- [ ] Ansible installed and configured
- [ ] Inventory files created and tested
- [ ] Group variables defined
- [ ] SSH keys configured for Linux hosts
- [ ] WinRM configured for Windows hosts
- [ ] Playbooks created and validated
- [ ] Roles structured properly
- [ ] Security best practices applied
- [ ] Logging and monitoring configured

## Next Steps

After Ansible configuration:
1. Run [Connectivity Tests](07-connectivity-tests.md) to validate setup
2. Deploy GLPI with [GLPI Deployment](08-glpi-deployment.md)
3. Deploy Wazuh with [Wazuh Deployment](09-wazuh-deployment.md)
4. Execute full orchestration with [Orchestration](10-orchestration.md)
