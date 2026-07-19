#!/usr/bin/env python3
"""
Network Scanner for Ansible Automation Lab
Discovers hosts on specified network ranges and categorizes them
"""

import argparse
import ipaddress
import json
import socket
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

class NetworkScanner:
    """Network scanning utility for host discovery"""
    
    def __init__(self, config=None):
        self.config = config or {}
        self.discovered_hosts = []
        self.scan_start_time = None
        self.scan_end_time = None
        
        # Default configuration
        self.defaults = {
            'timeout': 5,
            'max_workers': 50,
            'ports_to_check': {
                'ssh': 22,
                'winrm': 5986,
                'http': 80,
                'https': 443,
                'rdp': 3389,
                'smb': 445
            },
            'ping_count': 1,
            'output_format': 'json'
        }
        
        # Merge with provided config
        for key, value in self.defaults.items():
            if key not in self.config:
                self.config[key] = value
    
    def ping_host(self, host):
        """Check if host is responsive to ping"""
        try:
            if sys.platform == "win32":
                cmd = ['ping', '-n', str(self.config['ping_count']), '-w', str(self.config['timeout'] * 1000), host]
            else:
                cmd = ['ping', '-c', str(self.config['ping_count']), '-W', str(self.config['timeout']), host]
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=self.config['timeout'] + 5
            )
            
            if result.returncode == 0:
                return {
                    'host': host,
                    'pingable': True,
                    'response_time': self._parse_ping_time(result.stdout)
                }
            else:
                return {
                    'host': host,
                    'pingable': False,
                    'response_time': None
                }
        except Exception as e:
            return {
                'host': host,
                'pingable': False,
                'response_time': None,
                'error': str(e)
            }
    
    def _parse_ping_time(self, ping_output):
        """Parse response time from ping output"""
        try:
            if sys.platform == "win32":
                import re
                match = re.search(r'Average = (\d+)ms', ping_output)
                if match:
                    return int(match.group(1))
                match = re.search(r'Average = (\d+)ms', ping_output)
                if match:
                    return int(match.group(1))
            else:
                for line in ping_output.split('\n'):
                    if 'time=' in line:
                        time_part = line.split('time=')[1].split()[0]
                        return float(time_part)
        except Exception:
            pass
        return None
    
    def check_port(self, host, port):
        """Check if specific port is open on host"""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(self.config['timeout'])
            start_time = time.time()
            result = sock.connect_ex((host, port))
            end_time = time.time()
            sock.close()
            
            return {
                'port': port,
                'open': result == 0,
                'response_time': (end_time - start_time) * 1000  # Convert to milliseconds
            }
        except Exception as e:
            return {
                'port': port,
                'open': False,
                'response_time': None,
                'error': str(e)
            }
    
    def scan_host_ports(self, host):
        """Scan multiple ports on a host"""
        port_results = {}
        for service, port in self.config['ports_to_check'].items():
            port_results[service] = self.check_port(host, port)
        return port_results
    
    def get_reverse_dns(self, host):
        """Get reverse DNS name for IP address"""
        try:
            hostname, aliaslist, ipaddrlist = socket.gethostbyaddr(host)
            return hostname
        except Exception:
            return host
    
    def get_host_info(self, host):
        """Gather comprehensive information about a host"""
        host_info = {
            'ip': host,
            'hostname': self.get_reverse_dns(host),
            'timestamp': datetime.now().isoformat(),
            'ping': self.ping_host(host),
            'ports': self.scan_host_ports(host)
        }
        
        # Determine host type based on open ports
        host_info['host_type'] = self._determine_host_type(host_info['ports'])
        
        # Generate Ansible variables
        host_info['ansible_vars'] = self._generate_ansible_vars(host_info)
        
        return host_info
    
    def _determine_host_type(self, port_results):
        """Determine host type based on open ports"""
        host_type = []
        
        if port_results.get('ssh', {}).get('open', False):
            host_type.append('linux')
        
        if port_results.get('winrm', {}).get('open', False):
            host_type.append('windows')
        
        if port_results.get('http', {}).get('open', False) or port_results.get('https', {}).get('open', False):
            host_type.append('web')
        
        if port_results.get('rdp', {}).get('open', False):
            host_type.append('rdp')
        
        if port_results.get('smb', {}).get('open', False):
            host_type.append('file_server')
        
        return host_type if host_type else ['unknown']
    
    def _generate_ansible_vars(self, host_info):
        """Generate Ansible variables for the host"""
        ansible_vars = {}
        host_type = host_info['host_type']
        
        if 'linux' in host_type:
            ansible_vars.update({
                'ansible_connection': 'ssh',
                'ansible_user': 'ansible',
                'ansible_become': True,
                'ansible_become_method': 'sudo',
                'ansible_ssh_private_key_file': '~/.ssh/ansible_id_rsa',
                'ansible_python_interpreter': '/usr/bin/python3'
            })
        
        elif 'windows' in host_type:
            ansible_vars.update({
                'ansible_connection': 'winrm',
                'ansible_winrm_transport': 'ntlm',
                'ansible_winrm_server_cert_validation': 'ignore',
                'ansible_port': 5986,
                'ansible_user': 'DOMAIN\\ansible',
                'ansible_become_user': 'DOMAIN\\ansible',
                'ansible_become_method': 'runas'
            })
        
        return ansible_vars
    
    def scan_network_range(self, network_range):
        """Scan all hosts in a network range"""
        print(f"Scanning network range: {network_range}")
        
        try:
            network = ipaddress.ip_network(network_range)
            hosts = [str(host) for host in network.hosts()]
        except Exception as e:
            print(f"Invalid network range {network_range}: {e}")
            return []
        
        print(f"Found {len(hosts)} hosts to scan")
        
        # Ping sweep
        print("Performing ping sweep...")
        ping_results = []
        with ThreadPoolExecutor(max_workers=self.config['max_workers']) as executor:
            future_to_host = {executor.submit(self.ping_host, host): host for host in hosts}
            
            for future in as_completed(future_to_host):
                result = future.result()
                ping_results.append(result)
                if result['pingable']:
                    print(f"✓ {result['host']} is responsive")
                else:
                    print(f"✗ {result['host']} is not responsive")
        
        # Filter responsive hosts
        responsive_hosts = [r['host'] for r in ping_results if r['pingable']]
        print(f"Found {len(responsive_hosts)} responsive hosts")
        
        # Port scan responsive hosts
        print("Performing port scan...")
        host_details = []
        with ThreadPoolExecutor(max_workers=min(20, len(responsive_hosts))) as executor:
            future_to_host = {
                executor.submit(self.get_host_info, host): host 
                for host in responsive_hosts
            }
            
            for future in as_completed(future_to_host):
                host = future_to_host[future]
                try:
                    host_info = future.result()
                    host_details.append(host_info)
                    print(f"✓ {host} - Type: {', '.join(host_info['host_type'])}")
                except Exception as e:
                    print(f"✗ {host} - Error: {e}")
        
        return host_details
    
    def scan_multiple_ranges(self, network_ranges):
        """Scan multiple network ranges"""
        all_hosts = []
        
        for network_range in network_ranges:
            hosts = self.scan_network_range(network_range)
            all_hosts.extend(hosts)
            print(f"Completed scan of {network_range}")
        
        return all_hosts
    
    def generate_ansible_inventory(self, host_details):
        """Generate Ansible inventory from discovered hosts"""
        inventory = {
            '_meta': {
                'hostvars': {}
            },
            'all': {
                'children': []
            }
        }
        
        groups = {}
        
        for host_info in host_details:
            hostname = host_info['hostname']
            ip = host_info['ip']
            host_type = host_info['host_type']
            ansible_vars = host_info['ansible_vars']
            
            # Add to inventory
            inventory['_meta']['hostvars'][hostname] = ansible_vars
            inventory['_meta']['hostvars'][hostname]['ip_address'] = ip
            
            # Add to groups
            for htype in host_type:
                if htype not in groups:
                    groups[htype] = []
                if hostname not in groups[htype]:
                    groups[htype].append(hostname)
            
            # Add to servers group if it's a server type
            if any(t in ['linux', 'windows', 'web'] for t in host_type):
                if 'servers' not in groups:
                    groups['servers'] = []
                if hostname not in groups['servers']:
                    groups['servers'].append(hostname)
        
        # Add groups to inventory
        for group_name, group_hosts in groups.items():
            inventory[group_name] = group_hosts
            if group_name != 'all':
                inventory['all']['children'].append(group_name)
        
        return inventory
    
    def save_results(self, results, filename, format_type='json'):
        """Save scan results to file"""
        try:
            if format_type.lower() == 'json':
                with open(filename, 'w') as f:
                    json.dump(results, f, indent=2, default=str)
            elif format_type.lower() == 'csv':
                import csv
                if results and isinstance(results, list):
                    with open(filename, 'w', newline='') as f:
                        if results:
                            fieldnames = ['ip', 'hostname', 'host_type', 'pingable']
                            writer = csv.DictWriter(f, fieldnames=fieldnames)
                            writer.writeheader()
                            for result in results:
                                writer.writerow({
                                    'ip': result.get('ip', ''),
                                    'hostname': result.get('hostname', ''),
                                    'host_type': ', '.join(result.get('host_type', [])),
                                    'pingable': result.get('ping', {}).get('pingable', False)
                                })
            print(f"Results saved to {filename}")
        except Exception as e:
            print(f"Error saving results: {e}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Network Scanner for Ansible Automation Lab')
    parser.add_argument('network_ranges', nargs='+', help='Network ranges to scan (e.g., 192.168.1.0/24)')
    parser.add_argument('--timeout', type=int, default=5, help='Timeout for network operations')
    parser.add_argument('--max-workers', type=int, default=50, help='Maximum number of worker threads')
    parser.add_argument('--output', help='Output file for results')
    parser.add_argument('--format', choices=['json', 'csv'], default='json', help='Output format')
    parser.add_argument('--inventory', help='Generate Ansible inventory file')
    parser.add_argument('--ports', help='Comma-separated list of ports to check (default: 22,5986,80,443,3389,445)')
    parser.add_argument('--quiet', action='store_true', help='Suppress verbose output')
    
    args = parser.parse_args()
    
    # Configure scanner
    config = {
        'timeout': args.timeout,
        'max_workers': args.max_workers,
        'output_format': args.format
    }
    
    if args.ports:
        port_list = [int(p.strip()) for p in args.ports.split(',')]
        config['ports_to_check'] = {f'port_{p}': p for p in port_list}
    
    scanner = NetworkScanner(config)
    
    # Start scan
    scanner.scan_start_time = datetime.now()
    print(f"Starting network scan at {scanner.scan_start_time}")
    
    # Scan networks
    host_details = scanner.scan_multiple_ranges(args.network_ranges)
    
    scanner.scan_end_time = datetime.now()
    scan_duration = scanner.scan_end_time - scanner.scan_start_time
    
    # Generate summary
    summary = {
        'scan_start_time': scanner.scan_start_time.isoformat(),
        'scan_end_time': scanner.scan_end_time.isoformat(),
        'scan_duration': str(scan_duration),
        'network_ranges_scanned': args.network_ranges,
        'total_hosts_found': len(host_details),
        'pingable_hosts': len([h for h in host_details if h['ping']['pingable']]),
        'host_types': {}
    }
    
    # Count host types
    for host_info in host_details:
        for htype in host_info['host_type']:
            summary['host_types'][htype] = summary['host_types'].get(htype, 0) + 1
    
    # Display summary
    if not args.quiet:
        print("\n" + "="*50)
        print("SCAN SUMMARY")
        print("="*50)
        print(f"Scan duration: {scan_duration}")
        print(f"Total hosts found: {summary['total_hosts_found']}")
        print(f"Pingable hosts: {summary['pingable_hosts']}")
        print("Host types:")
        for htype, count in summary['host_types'].items():
            print(f"  {htype}: {count}")
    
    # Save results
    if args.output:
        scanner.save_results(host_details, args.output, args.format)
    
    # Generate Ansible inventory
    if args.inventory:
        inventory = scanner.generate_ansible_inventory(host_details)
        scanner.save_results(inventory, args.inventory, 'json')
        if not args.quiet:
            print(f"Ansible inventory saved to {args.inventory}")
    
    # Save summary
    summary_file = f"scan_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    scanner.save_results(summary, summary_file, 'json')
    
    if not args.quiet:
        print(f"Summary saved to {summary_file}")

if __name__ == '__main__':
    main()
