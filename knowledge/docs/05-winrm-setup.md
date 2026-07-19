# WinRM Setup Guide

## Overview

Windows Remote Management (WinRM) is the Microsoft implementation of WS-Management protocol that enables remote management of Windows systems. This guide covers WinRM configuration for Ansible automation.

## WinRM Architecture

```
┌─────────────────┐    HTTPS/HTTP     ┌─────────────────┐
│   Ansible       │◄──────────────────►│   WinRM Service │
│   Control Node  │                  │   (Windows)     │
│                 │                  │                 │
│   pywinrm       │                  │   HTTP.SYS      │
│   requests      │                  │   Listener      │
│   kerberos      │                  │   Certificate   │
└─────────────────┘                  └─────────────────┘
```

## Prerequisites

### Windows System Requirements
- Windows 10/11 or Windows Server 2016+
- PowerShell 5.1 or PowerShell Core 6+
- Administrative privileges
- Network connectivity from control node

### Control Node Requirements
- Python 3.6+
- pywinrm library
- requests library
- Optional: kerberos library for domain authentication

## WinRM Configuration Methods

### 1. Manual Configuration
### 2. Group Policy (GPO)
### 3. PowerShell Scripting
### 4. Ansible Playbook

## Method 1: Manual WinRM Setup

### Enable WinRM Service
```powershell
# Enable WinRM with default settings
Enable-PSRemoting -Force

# Verify WinRM service
Get-Service WinRM
```

### Configure WinRM Listener
```powershell
# Create HTTPS listener with self-signed certificate
$cert = New-SelfSignedCertificate -DnsName $env:COMPUTERNAME -CertStoreLocation Cert:\LocalMachine\My
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint $cert.Thumbprint -Force

# Or create HTTP listener (less secure)
New-Item -Path WSMan:\localhost\Listener -Transport HTTP -Address * -Force
```

### Configure Firewall
```powershell
# Allow WinRM over HTTPS (5986)
New-NetFirewallRule -DisplayName "Windows Remote Management (HTTPS-In)" -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow

# Allow WinRM over HTTP (5985) - not recommended for production
New-NetFirewallRule -DisplayName "Windows Remote Management (HTTP-In)" -Direction Inbound -Protocol TCP -LocalPort 5985 -Action Allow
```

### Test WinRM Connectivity
```powershell
# Test local WinRM
Test-WSMan -ComputerName localhost -Port 5986 -UseSSL

# Test from remote system (run on control node)
Test-WSMan -ComputerName windows-host.domain.com -Port 5986 -UseSSL
```

## Method 2: PowerShell Script Setup

### Complete WinRM Configuration Script
```powershell
# scripts/setup_winrm.ps1
param(
    [Parameter(Mandatory=$false)]
    [string]$CertificateThumbprint,
    
    [Parameter(Mandatory=$false)]
    [switch]$SkipFirewall
)

Write-Host "Starting WinRM configuration..." -ForegroundColor Green

# Enable WinRM service
Write-Host "Enabling WinRM service..."
Enable-PSRemoting -Force

# Configure WinRM settings
Write-Host "Configuring WinRM settings..."
Set-Item WSMan:\localhost\Client\TrustedHosts "*" -Force
Set-Item WSMan:\localhost\Service\AllowUnencrypted $false -Force
Set-Item WSMan:\localhost\Service\Auth\Basic $true -Force
Set-Item WSMan:\localhost\Service\Auth\Kerberos $true -Force
Set-Item WSMan:\localhost\Service\Auth\Negotiate $true -Force
Set-Item WSMan:\localhost\Service\MaxTimeoutms 60000 -Force

# Create HTTPS listener
if ([string]::IsNullOrEmpty($CertificateThumbprint)) {
    Write-Host "Creating self-signed certificate..."
    $cert = New-SelfSignedCertificate -DnsName $env:COMPUTERNAME, "$env:COMPUTERNAME.$env:USERDNSDOMAIN" -CertStoreLocation Cert:\LocalMachine\My
    $CertificateThumbprint = $cert.Thumbprint
}

Write-Host "Creating HTTPS listener with certificate: $CertificateThumbprint"
New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint $CertificateThumbprint -Force

# Configure firewall
if (-not $SkipFirewall) {
    Write-Host "Configuring firewall rules..."
    New-NetFirewallRule -DisplayName "Windows Remote Management (HTTPS-In)" -Direction Inbound -Protocol TCP -LocalPort 5986 -Action Allow -Force
}

# Restart WinRM service
Write-Host "Restarting WinRM service..."
Restart-Service WinRM -Force

# Display configuration
Write-Host "WinRM configuration complete!" -ForegroundColor Green
Write-Host "Listener configuration:"
Get-ChildItem WSMan:\localhost\Listener | Select-Object Address, Transport, Enabled, CertificateThumbprint

Write-Host "Test connectivity with:"
Write-Host "Test-WSMan -ComputerName $env:COMPUTERNAME -Port 5986 -UseSSL"
```

## Method 3: Ansible WinRM Setup

### winrm_setup.yml Playbook
```yaml
---
- name: Configure WinRM on Windows hosts
  hosts: windows
  gather_facts: no
  vars:
    winrm_port: 5986
    winrm_cert_subject: "CN={{ ansible_hostname }}"
    winrm_trusted_hosts: "*"
  
  tasks:
    - name: Enable WinRM service
      win_shell: |
        Enable-PSRemoting -Force
        Set-Item WSMan:\localhost\Client\TrustedHosts "{{ winrm_trusted_hosts }}" -Force
      become: yes
    
    - name: Create self-signed certificate
      win_shell: |
        $cert = New-SelfSignedCertificate -DnsName {{ ansible_hostname }} -CertStoreLocation Cert:\LocalMachine\My
        Write-Output $cert.Thumbprint
      register: cert_thumbprint
      become: yes
    
    - name: Create HTTPS listener
      win_shell: |
        New-Item -Path WSMan:\localhost\Listener -Transport HTTPS -Address * -CertificateThumbprint {{ cert_thumbprint.stdout_lines[0] }} -Force
      become: yes
    
    - name: Configure firewall for WinRM HTTPS
      win_firewall_rule:
        name: "Windows Remote Management (HTTPS-In)"
        localport: "{{ winrm_port }}"
        action: allow
        direction: in
        protocol: tcp
        state: present
      become: yes
    
    - name: Restart WinRM service
      win_service:
        name: WinRM
        state: restarted
      become: yes
    
    - name: Test WinRM connectivity
      win_shell: Test-WSMan -ComputerName localhost -Port {{ winrm_port }} -UseSSL
      register: winrm_test
    
    - name: Display WinRM test result
      debug:
        msg: "WinRM connectivity test: {{ 'PASSED' if winrm_test.rc == 0 else 'FAILED' }}"
```

## Authentication Methods

### 1. Basic Authentication
```ini
# inventory/hosts.ini
[windows]
windows01.example.com ansible_user=administrator ansible_password=SecretPassword123
windows02.example.com ansible_user=administrator ansible_password=SecretPassword123

[windows:vars]
ansible_connection=winrm
ansible_winrm_transport=basic
ansible_winrm_server_cert_validation=ignore
ansible_port=5986
```

### 2. NTLM Authentication
```ini
[windows]
windows01.example.com ansible_user=DOMAIN\administrator ansible_password=SecretPassword123

[windows:vars]
ansible_connection=winrm
ansible_winrm_transport=ntlm
ansible_winrm_server_cert_validation=ignore
ansible_port=5986
```

### 3. Kerberos Authentication
```ini
[windows]
windows01.example.com ansible_user=administrator@DOMAIN.COM

[windows:vars]
ansible_connection=winrm
ansible_winrm_transport=kerberos
ansible_winrm_server_cert_validation=ignore
ansible_port=5986
```

### 4. Certificate-Based Authentication
```ini
[windows]
windows01.example.com

[windows:vars]
ansible_connection=winrm
ansible_winrm_transport=certificate
ansible_winrm_cert_pem=/path/to/client.pem
ansible_winrm_cert_key_pem=/path/to/client.key
ansible_winrm_server_cert_validation=ignore
ansible_port=5986
```

## Security Hardening

### SSL/TLS Configuration
```powershell
# Configure TLS 1.2 only
Set-Item WSMan:\localhost\Service\EncryptionLevel 2 -Force
Set-Item WSMan:\localhost\Service\AllowUnencrypted $false -Force

# Configure certificate validation
Set-Item WSMan:\localhost\Client\TrustedHosts "" -Force
```

### Access Control
```powershell
# Restrict WinRM access to specific users
$allowed_users = @("DOMAIN\Administrators", "DOMAIN\AnsibleAdmins")
Set-PSSessionConfiguration -Name Microsoft.PowerShell -ShowSecurityDescriptorUI -Force
```

### Network Security
```powershell
# Configure IP filtering
New-NetFirewallRule -DisplayName "WinRM HTTPS - Admin Network" -Direction Inbound -Protocol TCP -LocalPort 5986 -RemoteAddress 192.168.1.0/24 -Action Allow
```

## Troubleshooting

### Common Issues

#### 1. Connection Refused
```powershell
# Check WinRM service
Get-Service WinRM

# Check listeners
Get-ChildItem WSMan:\localhost\Listener

# Check firewall
Get-NetFirewallRule -DisplayName "*WinRM*"
```

#### 2. Authentication Failed
```powershell
# Test authentication methods
Test-WSMan -ComputerName localhost -Authentication Basic
Test-WSMan -ComputerName localhost -Authentication Negotiate
```

#### 3. Certificate Issues
```powershell
# Check certificate
Get-ChildItem Cert:\LocalMachine\My | Where-Object {$_.Subject -match $env:COMPUTERNAME}

# Test SSL
Test-NetConnection -ComputerName localhost -Port 5986
```

### Debug Commands

#### From Control Node
```bash
# Test WinRM connection with Python
python3 -c "
import winrm
session = winrm.Session('https://windows-host:5986/wsman', auth=('administrator', 'password'), transport='basic', server_cert_validation='ignore')
result = session.run_cmd('hostname')
print(result.std_out.decode())
"

# Test with ansible-inventory
ansible-inventory -i inventory/hosts.ini --host windows01.example.com -vvv
```

#### From Windows Host
```powershell
# Enable WinRM logging
Set-Item WSMan:\localhost\Tracing\Enabled 1 -Force
Set-Item WSMan:\localhost\Tracing\TextLogEnabled 1 -Force

# View WinRM logs
Get-WinEvent -LogName "Microsoft-Windows-WinRM/Operational" -MaxEvents 20
```

## Validation Checklist

- [ ] WinRM service is running
- [ ] HTTPS listener configured on port 5986
- [ ] Firewall rules allow WinRM traffic
- [ ] Authentication method configured
- [ ] Certificate is valid and trusted
- [ ] Network connectivity from control node
- [ ] Ansible can connect successfully
- [ ] Security hardening applied

## Next Steps

After WinRM configuration:
1. Test connectivity with [Connectivity Tests](07-connectivity-tests.md)
2. Configure Ansible inventory with Windows hosts
3. Deploy GLPI agents on Windows systems
4. Deploy Wazuh agents on Windows systems
