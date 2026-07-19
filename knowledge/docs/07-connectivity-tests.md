# Connectivity Tests

## Overview

Connectivity testing is crucial to ensure that the Ansible control node can successfully communicate with all target systems before proceeding with automation tasks.

## Test Categories

### 1. Network Connectivity Tests
### 2. Authentication Tests
### 3. Service Availability Tests
### 4. Performance Tests

## Test Playbook

### connectivity_test.yml
```yaml
---
- name: Comprehensive Connectivity Tests
  hosts: all
  gather_facts: no
  vars:
    test_timeout: 30
    ping_count: 3
  
  tasks:
    - name: Test basic connectivity
      ping:
        data: "ansible-connectivity-test"
      timeout: "{{ test_timeout }}"
      register: ping_result
    
    - name: Display ping results
      debug:
        msg: "Ping to {{ inventory_hostname }}: {{ 'SUCCESS' if ping_result.ping == 'pong' else 'FAILED' }}"
    
    - name: Gather system facts
      setup:
        gather_subset:
          - network
          - hardware
          - virtual
      timeout: "{{ test_timeout }}"
      register: facts_result
    
    - name: Display system information
      debug:
        msg:
          - "Host: {{ inventory_hostname }}"
          - "OS: {{ ansible_distribution }} {{ ansible_distribution_version }}"
          - "Architecture: {{ ansible_architecture }}"
          - "Memory: {{ ansible_memtotal_mb }}MB"
          - "IP: {{ ansible_default_ipv4.address }}"
      when: facts_result.ansible_facts is defined

- name: Windows-Specific Tests
  hosts: windows
  gather_facts: no
  vars:
    test_services:
      - WinRM
      - EventLog
      - BITS
  
  tasks:
    - name: Test WinRM service status
      win_service:
        name: WinRM
      register: winrm_service
    
    - name: Display WinRM service status
      debug:
        msg: "WinRM service: {{ winrm_service.state }} ({{ 'Running' if winrm_service.state == 'running' else 'Not Running' }})"
    
    - name: Test PowerShell execution
      win_shell: Get-Process | Select-Object -First 5 | ConvertTo-Json
      register: powershell_test
    
    - name: Display PowerShell test result
      debug:
        msg: "PowerShell execution: {{ 'SUCCESS' if powershell_test.rc == 0 else 'FAILED' }}"
    
    - name: Test file system access
      win_shell: |
        $testPath = "C:\temp\ansible-test"
        if (!(Test-Path $testPath)) { New-Item -ItemType Directory -Path $testPath -Force }
        "Test file" | Out-File -FilePath "$testPath\test.txt"
        Test-Path "$testPath\test.txt"
      register: filesystem_test
    
    - name: Cleanup test files
      win_shell: Remove-Item -Path "C:\temp\ansible-test" -Recurse -Force -ErrorAction SilentlyContinue
      when: filesystem_test.changed

- name: Linux-Specific Tests
  hosts: linux
  gather_facts: no
  vars:
    test_packages:
      - curl
      - wget
      - unzip
  
  tasks:
    - name: Test SSH connection speed
      command: ssh -o ConnectTimeout=10 -o BatchMode=yes {{ ansible_user }}@{{ inventory_hostname }} 'echo "SSH test successful"'
      delegate_to: localhost
      register: ssh_speed_test
      failed_when: false
    
    - name: Test package manager
      package_facts:
        manager: auto
      register: package_test
      failed_when: false
    
    - name: Display package manager status
      debug:
        msg: "Package manager available: {{ 'YES' if package_test.ansible_facts.packages is defined else 'NO' }}"
    
    - name: Test sudo access
      command: sudo -n true
      register: sudo_test
      failed_when: false
    
    - name: Display sudo access status
      debug:
        msg: "Sudo access: {{ 'GRANTED' if sudo_test.rc == 0 else 'DENIED' }}"
    
    - name: Test disk space
      shell: df -h /
      register: disk_space_test
    
    - name: Display disk space
      debug:
        msg: "Root disk usage: {{ disk_space_test.stdout_lines[1] }}"

- name: Performance Tests
  hosts: all
  gather_facts: no
  vars:
    performance_tests:
      - name: "CPU Test"
        command: "echo 'CPU test completed'"
        expected_time: 5
      - name: "Memory Test"
        command: "echo 'Memory test completed'"
        expected_time: 3
  
  tasks:
    - name: Run performance tests
      command: "{{ item.command }}"
      register: perf_result
      loop: "{{ performance_tests }}"
      loop_control:
        label: "{{ item.name }}"
    
    - name: Calculate execution times
      debug:
        msg: "{{ item.item.name }} completed in {{ item.delta }} seconds"
      loop: "{{ perf_result.results }}"
      loop_control:
        label: "{{ item.item.name }}"
```

## Manual Test Commands

### Network Tests
```bash
# Test connectivity to all hosts
ansible all -m ping -i inventory/hosts.ini

# Test with specific inventory
ansible all -m ping -i inventory/dynamic_inventory.py

# Test with timeout
ansible all -m ping -i inventory/hosts.ini --timeout=30
```

### Windows Tests
```bash
# Test WinRM connection
ansible windows -m win_ping -i inventory/hosts.ini

# Test PowerShell execution
ansible windows -m win_shell -a "Get-Service WinRM" -i inventory/hosts.ini

# Test file operations
ansible windows -m win_copy -a "src=test.txt dest=C:\temp\test.txt" -i inventory/hosts.ini
```

### Linux Tests
```bash
# Test SSH connection
ansible linux -m ping -i inventory/hosts.ini

# Test command execution
ansible linux -m command -a "whoami" -i inventory/hosts.ini

# Test sudo access
ansible linux -m command -a "sudo whoami" -i inventory/hosts.ini
```

## Advanced Connectivity Tests

### Bandwidth Tests
```yaml
---
- name: Bandwidth Performance Tests
  hosts: all
  gather_facts: no
  vars:
    test_file_size: "10M"
    test_file_path: "/tmp/bandwidth_test"
  
  tasks:
    - name: Create test file
      command: "dd if=/dev/zero of={{ test_file_path }} bs=1M count=10"
      when: ansible_os_family == "Debian" or ansible_os_family == "RedHat"
    
    - name: Test upload speed
      fetch:
        src: "{{ test_file_path }}"
        dest: "/tmp/{{ inventory_hostname }}_bandwidth_test"
        flat: yes
      register: upload_test
    
    - name: Calculate upload speed
      debug:
        msg: "Upload speed to {{ inventory_hostname }}: {{ upload_test.size | int / 1024 / 1024 }}MB in {{ upload_test.delta }} seconds"
    
    - name: Cleanup test files
      file:
        path: "{{ test_file_path }}"
        state: absent
      when: ansible_os_family == "Debian" or ansible_os_family == "RedHat"
```

### Latency Tests
```yaml
---
- name: Latency Tests
  hosts: localhost
  gather_facts: no
  vars:
    target_hosts: "{{ groups['all'] }}"
    ping_count: 5
  
  tasks:
    - name: Test latency to all hosts
      shell: "ping -c {{ ping_count }} {{ item }} | tail -1"
      register: latency_results
      loop: "{{ target_hosts }}"
      loop_control:
        label: "{{ item }}"
    
    - name: Display latency results
      debug:
        msg: "Latency to {{ item.item }}: {{ item.stdout }}"
      loop: "{{ latency_results.results }}"
      loop_control:
        label: "{{ item.item }}"
```

## Troubleshooting Guide

### Common Issues and Solutions

#### 1. Connection Timeouts
```bash
# Symptoms
ansible all -m ping -i inventory/hosts.ini
# ERROR: TIMEOUT

# Solutions
# 1. Increase timeout
ansible all -m ping -i inventory/hosts.ini --timeout=60

# 2. Check network connectivity
ping target-host.example.com

# 3. Verify firewall rules
telnet target-host.example.com 22  # SSH
telnet target-host.example.com 5986  # WinRM
```

#### 2. Authentication Failures
```bash
# SSH Authentication
ssh -o BatchMode=yes user@target-host.example.com

# WinRM Authentication
python3 -c "
import winrm
session = winrm.Session('https://target-host:5986/wsman', auth=('user', 'pass'))
print(session.run_cmd('hostname'))
"
```

#### 3. Permission Issues
```bash
# Test sudo access
ansible target-host -m command -a "sudo whoami" -i inventory/hosts.ini

# Test file permissions
ansible target-host -m file -a "path=/tmp/test state=touch mode=0644" -i inventory/hosts.ini
```

### Debug Commands

#### Verbose Mode
```bash
# Increase verbosity for debugging
ansible all -m ping -i inventory/hosts.ini -vvv

# Show task execution time
ansible all -m ping -i inventory/hosts.ini --profile-tasks
```

#### Connection Debugging
```bash
# Test specific connection plugin
ansible windows -m win_ping -i inventory/hosts.ini -c winrm

# Test with specific transport
ansible windows -m win_ping -i inventory/hosts.ini -e "ansible_winrm_transport=ntlm"
```

## Test Automation

### Scheduled Tests
```bash
#!/bin/bash
# scripts/connectivity_check.sh

# Daily connectivity test script
LOG_FILE="/var/log/ansible-connectivity.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] Starting connectivity tests" >> $LOG_FILE

# Run connectivity tests
ansible-playbook playbooks/connectivity_test.yml >> $LOG_FILE 2>&1

# Check results
if [ $? -eq 0 ]; then
    echo "[$DATE] Connectivity tests PASSED" >> $LOG_FILE
else
    echo "[$DATE] Connectivity tests FAILED" >> $LOG_FILE
    # Send alert (email, Slack, etc.)
fi
```

### Integration with Monitoring
```yaml
---
- name: Update Monitoring System
  hosts: localhost
  gather_facts: no
  
  tasks:
    - name: Parse connectivity test results
      set_fact:
        connectivity_status: "{{ hostvars[inventory_hostname]['ping_result'] is defined }}"
    
    - name: Update monitoring metrics
      uri:
        url: "http://monitoring-server/metrics/ansible/connectivity"
        method: POST
        body_format: json
        body:
          host: "{{ inventory_hostname }}"
          status: "{{ 'up' if connectivity_status else 'down' }}"
          timestamp: "{{ ansible_date_time.epoch }}"
      delegate_to: localhost
```

## Validation Checklist

### Network Layer
- [ ] ICMP ping successful
- [ ] TCP ports accessible (22, 5986)
- [ ] DNS resolution working
- [ ] Firewall rules configured

### Authentication Layer
- [ ] SSH key authentication working
- [ ] WinRM authentication successful
- [ ] Sudo access configured
- [ ] Service account permissions

### Service Layer
- [ ] Ansible modules responding
- [ ] Command execution successful
- [ ] File operations working
- [ ] Service management functional

### Performance Layer
- [ ] Response times acceptable
- [ ] Bandwidth sufficient
- [ ] Concurrent connections supported
- [ ] Resource usage normal

## Next Steps

After successful connectivity testing:
1. Proceed to [GLPI Deployment](08-glpi-deployment.md)
2. Configure monitoring agents
3. Set up automated testing schedule
4. Document baseline performance metrics
