#!/usr/bin/env python3
"""
Ansible Dynamic Inventory Script
Automatically discovers and categorizes hosts for the automation lab
"""

import json
import sys
import argparse
import subprocess
import socket
import time
import ipaddress
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

class NetworkDiscovery:
    """Network discovery class for finding and categorizing hosts"""
    
    def __init__(self, config_file=None):
        self.config = self.load_config(config_file)
        self.discovered_hosts = []
        self.inventory = {
            '_meta': {
                'hostvars': {}
            },
            'all': {
                'children': []
            }
        }
    
    def load_config(self, config_file):
        """Load configuration from file or use defaults"""
        default_config = {
            'network_ranges': [
                '192.168.1.0/24',
                '10.0.0.0/24'
            ],
            'timeout': 5,
            'max_workers': 50,
            'ports_to_check': {
                'ssh': 22,
                'winrm': 5986,
                'web': 80,
                'ssl': 443
            },
            'host_patterns': {
                'glpi': r'.*glpi.*',
                'wazuh': r'.*wazuh.*',
                'windows': r'.*windows.*',
                'linux': r'.*linux.*'
            }
        }
        
        if config_file and Path(config_file).exists():
            try:
                with open(config_file, 'r') as f:
                    user_config = json.load(f)
                default_config.update(user_config)
            except Exception as e:
                print(f"Warning: Could not load config file {config_file}: {e}")
        
        return default_config
    
    def ping_host(self, host):
        """Check if host is responsive to ping"""
        try:
            result = subprocess.run(
                ['ping', '-c', '1', '-W', str(self.config['timeout']), host],
                capture_output=True,
                text=True,
                timeout=self.config['timeout'] + 5
            )
            return host if result.returncode == 0 else None
        except Exception:
            return None
    
    def check_port(self, host, port):
        """Check if specific port is open on host"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.config['timeout'])
            result = sock.connect_ex((host, port))
            sock.close()
            return result == 0
        except Exception:
            return False
    
    def scan_host_ports(self, host):
        """Scan multiple ports on a host"""
        port_results = {}
        for service, port in self.config['ports_to_check'].items():
            port_results[service] = self.check_port(host, port)
        return port_results
    
    def get_reverse_dns(self, host):
        """Get reverse DNS name for IP address"""
        try:
            return socket.gethostbyaddr(host)[0]
        except Exception:
            return host
    
    def categorize_host(self, hostname, port_results):
        """Categorize host based on hostname and open ports"""
        import re
        
        groups = []
        hostvars = {}
        
        # Check for Windows vs Linux based on open ports
        if port_results.get('winrm', False):
            groups.append('windows')
            hostvars.update({
                'ansible_connection': 'winrm',
                'ansible_winrm_transport': 'ntlm',
                'ansible_winrm_server_cert_validation': 'ignore',
                'ansible_port': 5986,
                'ansible_user': 'DOMAIN\\ansible',
                'ansible_become_user': 'DOMAIN\\ansible',
                'ansible_become_method': 'runas'
            })
        elif port_results.get('ssh', False):
            groups.append('linux')
            hostvars.update({
                'ansible_connection': 'ssh',
                'ansible_user': 'ansible',
                'ansible_become': True,
                'ansible_become_method': 'sudo',
                'ansible_ssh_private_key_file': '~/.ssh/ansible_id_rsa',
                'ansible_python_interpreter': '/usr/bin/python3'
            })
        
        # Check for specific services
        if port_results.get('web', False) or port_results.get('ssl', False):
            groups.append('web')
        
        # Categorize by hostname patterns
        hostname_lower = hostname.lower()
        for pattern, regex in self.config['host_patterns'].items():
            if re.match(regex, hostname_lower, re.IGNORECASE):
                groups.append(pattern)
        
        # Add to general groups
        if groups:
            groups.append('servers')
        
        return groups, hostvars
    
    def discover_network_range(self, network_range):
        """Discover hosts in a specific network range"""
        print(f"Discovering hosts in {network_range}...")
        
        try:
            network = ipaddress.ip_network(network_range)
            hosts = [str(host) for host in network.hosts()]
        except Exception as e:
            print(f"Invalid network range {network_range}: {e}")
            return []
        
        # Ping sweep
        responsive_hosts = []
        with ThreadPoolExecutor(max_workers=self.config['max_workers']) as executor:
            future_to_host = {executor.submit(self.ping_host, host): host for host in hosts}
            
            for future in as_completed(future_to_host):
                result = future.result()
                if result:
                    responsive_hosts.append(result)
        
        print(f"Found {len(responsive_hosts)} responsive hosts in {network_range}")
        
        # Port scan responsive hosts
        host_details = {}
        with ThreadPoolExecutor(max_workers=min(20, len(responsive_hosts))) as executor:
            future_to_host = {
                executor.submit(self.scan_host_ports, host): host 
                for host in responsive_hosts
            }
            
            for future in as_completed(future_to_host):
                host = future_to_host[future]
                port_results = future.result()
                
                # Get reverse DNS
                hostname = self.get_reverse_dns(host)
                
                # Categorize host
                groups, hostvars = self.categorize_host(hostname, port_results)
                
                host_details[host] = {
                    'hostname': hostname,
                    'groups': groups,
                    'hostvars': hostvars,
                    'ports': port_results
                }
        
        return host_details
    
    def discover_all_networks(self):
        """Discover hosts in all configured network ranges"""
        all_hosts = {}
        
        for network_range in self.config['network_ranges']:
            hosts = self.discover_network_range(network_range)
            all_hosts.update(hosts)
        
        return all_hosts
    
    def build_inventory(self, host_details):
        """Build Ansible inventory from discovered hosts"""
        for ip, details in host_details.items():
            hostname = details['hostname']
            groups = details['groups']
            hostvars = details['hostvars']
            
            # Add host to inventory
            self.inventory['_meta']['hostvars'][hostname] = hostvars
            
            # Add host to groups
            for group in groups:
                if group not in self.inventory:
                    self.inventory[group] = []
                if hostname not in self.inventory[group]:
                    self.inventory[group].append(hostname)
        
        # Add ungrouped hosts
        for hostname in self.inventory['_meta']['hostvars']:
            has_group = False
            for group in self.inventory:
                if group != '_meta' and group != 'all' and hostname in self.inventory[group]:
                    has_group = True
                    break
            
            if not has_group:
                if 'ungrouped' not in self.inventory:
                    self.inventory['ungrouped'] = []
                self.inventory['ungrouped'].append(hostname)
    
    def load_static_hosts(self, static_file):
        """Load static hosts from file"""
        if not Path(static_file).exists():
            return {}
        
        static_hosts = {}
        try:
            with open(static_file, 'r') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):
                        hostname = line
                        static_hosts[hostname] = {
                            'hostname': hostname,
                            'groups': ['static'],
                            'hostvars': {},
                            'ports': {}
                        }
        except Exception as e:
            print(f"Warning: Could not load static hosts from {static_file}: {e}")
        
        return static_hosts
    
    def generate_inventory(self, include_static=True, static_file='hosts.ini'):
        """Generate complete inventory"""
        print("Starting network discovery...")
        
        # Discover dynamic hosts
        discovered_hosts = self.discover_all_networks()
        
        # Load static hosts if requested
        if include_static:
            static_hosts = self.load_static_hosts(static_file)
            discovered_hosts.update(static_hosts)
        
        # Build inventory
        self.build_inventory(discovered_hosts)
        
        print(f"Inventory generated with {len(self.inventory['_meta']['hostvars'])} hosts")
        return self.inventory

def main():
    """Main function for dynamic inventory script"""
    parser = argparse.ArgumentParser(description='Ansible Dynamic Inventory for Automation Lab')
    parser.add_argument('--list', action='store_true', help='List inventory')
    parser.add_argument('--host', help='Get host variables')
    parser.add_argument('--config', help='Configuration file path')
    parser.add_argument('--static', help='Static hosts file')
    parser.add_argument('--no-static', action='store_true', help='Skip static hosts')
    parser.add_argument('--network', help='Specific network range to scan')
    parser.add_argument('--output', help='Output file for inventory')
    parser.add_argument('--pretty', action='store_true', help='Pretty print JSON')
    
    args = parser.parse_args()
    
    # Initialize discovery
    discovery = NetworkDiscovery(args.config)
    
    # Override network range if specified
    if args.network:
        discovery.config['network_ranges'] = [args.network]
    
    # Generate inventory
    include_static = not args.no_static
    static_file = args.static or 'hosts.ini'
    
    inventory = discovery.generate_inventory(include_static, static_file)
    
    # Output inventory
    if args.list or not args.host:
        output = json.dumps(inventory, indent=2 if args.pretty else None)
        if args.output:
            with open(args.output, 'w') as f:
                f.write(output)
            print(f"Inventory written to {args.output}")
        else:
            print(output)
    
    elif args.host:
        hostvars = inventory.get('_meta', {}).get('hostvars', {}).get(args.host, {})
        output = json.dumps(hostvars, indent=2 if args.pretty else None)
        print(output)

if __name__ == '__main__':
    main()
