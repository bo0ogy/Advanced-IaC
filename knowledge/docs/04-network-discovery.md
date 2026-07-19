# Network Discovery

## Overview

Network discovery is the first phase of the automation lab, where we identify and catalog systems on the network for subsequent automation tasks.

## Discovery Methods

### 1. Active Network Scanning
- **Port Scanning**: Identify open ports and services
- **Ping Sweeps**: Discover responsive hosts
- **Service Enumeration**: Detect running services
- **OS Fingerprinting**: Identify operating systems

### 2. Passive Discovery
- **ARP Table Analysis**: Local network devices
- **DNS Records**: Hostname resolution
- **SNMP Queries**: Network device information
- **NetBIOS/SMB**: Windows network discovery

### 3. Dynamic Inventory
- **Script-based Discovery**: Python scripts for real-time discovery
- **Cloud Provider APIs**: AWS, Azure, GCP integration
- **CMDB Integration**: Existing configuration management data

## Discovery Tools

### Network Scan Script
```python
# scripts/network_scan.py
#!/usr/bin/env python3
import nmap
import socket
import subprocess
from concurrent.futures import ThreadPoolExecutor

class NetworkDiscovery:
    def __init__(self, network_range):
        self.network_range = network_range
        self.nm = nmap.PortScanner()
    
    def ping_sweep(self, host):
        """Check if host is responsive"""
        try:
            result = subprocess.run(['ping', '-c', '1', '-W', '1', host], 
                                  capture_output=True, text=True)
            return host if result.returncode == 0 else None
        except:
            return None
    
    def port_scan(self, host, ports):
        """Scan specific ports on host"""
        try:
            self.nm.scan(host, ports, arguments='-sS -T4')
            return {host: self.nm[host].all_tcp()}
        except:
            return {host: []}
    
    def discover_network(self):
        """Main discovery function"""
        # Generate host list
        hosts = []
        network = ipaddress.ip_network(self.network_range)
        
        with ThreadPoolExecutor(max_workers=50) as executor:
            results = executor.map(self.ping_sweep, [str(host) for host in network.hosts()])
            hosts = [host for host in results if host is not None]
        
        # Port scanning
        common_ports = "22,80,443,3389,5986,135,445"
        with ThreadPoolExecutor(max_workers=20) as executor:
            port_results = list(executor.map(self.port_scan, hosts, [common_ports]*len(hosts)))
        
        return port_results
```

### Dynamic Inventory Script
```python
# inventory/dynamic_inventory.py
#!/usr/bin/env python3
import json
import sys
from network_scan import NetworkDiscovery

def generate_inventory():
    """Generate Ansible inventory from discovery results"""
    discovery = NetworkDiscovery("192.168.1.0/24")
    results = discovery.discover_network()
    
    inventory = {
        '_meta': {
            'hostvars': {}
        },
        'windows': [],
        'linux': [],
        'network_devices': []
    }
    
    for host_data in results:
        for host, ports in host_data.items():
            if 22 in ports:
                inventory['linux'].append(host)
                inventory['_meta']['hostvars'][host] = {
                    'ansible_user': 'admin',
                    'ansible_ssh_private_key_file': '~/.ssh/id_rsa'
                }
            elif 5986 in ports or 5985 in ports:
                inventory['windows'].append(host)
                inventory['_meta']['hostvars'][host] = {
                    'ansible_user': 'administrator',
                    'ansible_connection': 'winrm',
                    'ansible_winrm_server_cert_validation': 'ignore'
                }
    
    return json.dumps(inventory, indent=2)

if __name__ == '__main__':
    print(generate_inventory())
```

## Discovery Playbook

### discovery.yml
```yaml
---
- name: Network Discovery
  hosts: localhost
  gather_facts: no
  vars:
    network_range: "192.168.1.0/24"
    discovery_timeout: 300
  
  tasks:
    - name: Run network discovery script
      command: python3 scripts/network_scan.py {{ network_range }}
      register: discovery_results
      timeout: "{{ discovery_timeout }}"
    
    - name: Parse discovery results
      set_fact:
        discovered_hosts: "{{ discovery_results.stdout | from_json }}"
    
    - name: Create dynamic inventory
      copy:
        content: "{{ discovered_hosts | to_nice_json }}"
        dest: inventory/discovered_hosts.json
    
    - name: Display discovered hosts
      debug:
        msg: "Discovered {{ discovered_hosts | length }} hosts"
```

## Discovery Strategies

### 1. Subnet Enumeration
```bash
# Scan specific subnet
nmap -sn 192.168.1.0/24

# Detailed port scan
nmap -sS -sV -O 192.168.1.0/24
```

### 2. Service-Specific Discovery
```bash
# Windows systems (WinRM)
nmap -p 5985,5986 --open 192.168.1.0/24

# Linux systems (SSH)
nmap -p 22 --open 192.168.1.0/24

# Web services
nmap -p 80,443 --open 192.168.1.0/24
```

### 3. OS Detection
```bash
# OS fingerprinting
nmap -O 192.168.1.0/24

# SMB enumeration for Windows
nmap --script smb-os-discovery.nse 192.168.1.0/24
```

## Integration with Ansible

### Inventory Sources
```ini
# ansible.cfg
[inventory]
enable_plugins = host_list, script, yaml, ini

[defaults]
inventory = ./inventory/
host_key_checking = False
timeout = 30
```

### Dynamic Inventory Usage
```bash
# Test dynamic inventory
ansible-inventory -i inventory/dynamic_inventory.py --list

# Run playbook against discovered hosts
ansible-playbook -i inventory/dynamic_inventory.py playbooks/discovery.yml
```

## Best Practices

### 1. Network Safety
- Use non-intrusive scanning methods
- Implement rate limiting
- Schedule discovery during maintenance windows
- Get proper authorization before scanning

### 2. Performance Optimization
- Parallel scanning with thread pools
- Cache discovery results
- Incremental discovery for large networks
- Exclude known non-target systems

### 3. Data Management
- Store discovery results in structured format
- Implement data validation
- Regular inventory updates
- Historical data retention

## Troubleshooting

### Common Issues
1. **Permission Denied**: Ensure proper network permissions
2. **Timeouts**: Increase discovery timeout values
3. **False Negatives**: Verify network connectivity
4. **Performance Issues**: Reduce scan scope or increase parallelism

### Debug Commands
```bash
# Verbose nmap scanning
nmap -v -sn 192.168.1.0/24

# Test Ansible inventory
ansible-inventory -i inventory/dynamic_inventory.py --list -vvv

# Validate Python scripts
python3 -m py_compile scripts/network_scan.py
```

## Next Steps

After successful network discovery:
1. Proceed to [WinRM Setup](05-winrm-setup.md) for Windows systems
2. Configure SSH access for Linux systems
3. Validate connectivity with [Connectivity Tests](07-connectivity-tests.md)
4. Begin agent deployment with [GLPI Deployment](08-glpi-deployment.md)
