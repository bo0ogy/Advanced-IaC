# Troubleshooting Guide

## Overview

This comprehensive troubleshooting guide helps identify, diagnose, and resolve common issues that may occur during the Ansible automation lab deployment and operation.

## Troubleshooting Methodology

### 1. Problem Identification
### 2. Information Gathering
### 3. Root Cause Analysis
### 4. Solution Implementation
### 5. Verification and Documentation

## Common Issues and Solutions

### Ansible Control Node Issues

#### Ansible Not Found
```bash
# Symptoms
ansible --version
# bash: ansible: command not found

# Diagnosis
which python3
python3 -m pip list | grep ansible

# Solutions
# 1. Install Ansible
python3 -m pip install ansible

# 2. Check PATH
echo $PATH
export PATH=$PATH:~/.local/bin

# 3. Verify installation
python3 -m ansible --version
```

#### Permission Denied Issues
```bash
# Symptoms
ansible all -m ping -i inventory/hosts.ini
# Permission denied (publickey,password)

# Diagnosis
ssh -o BatchMode=yes user@host.example.com

# Solutions
# 1. Setup SSH keys
ssh-keygen -t ed25519
ssh-copy-id user@host.example.com

# 2. Check file permissions
ls -la ~/.ssh/
chmod 600 ~/.ssh/id_rsa
chmod 644 ~/.ssh/id_rsa.pub

# 3. Test SSH connection
ssh -o PasswordAuthentication=no user@host.example.com
```

#### Python Module Issues
```bash
# Symptoms
ansible windows -m win_ping -i inventory/hosts.ini
# ModuleNotFoundError: No module named 'winrm'

# Diagnosis
python3 -m pip list | grep winrm

# Solutions
# 1. Install required modules
python3 -m pip install pywinrm requests kerberos

# 2. Install collections
ansible-galaxy collection install community.windows

# 3. Verify installation
python3 -c "import winrm; print('winrm imported successfully')"
```

### Network Connectivity Issues

#### Host Unreachable
```bash
# Symptoms
ansible host.example.com -m ping
# UNREACHABLE!

# Diagnosis
ping -c 3 host.example.com
nmap -p 22,5986 host.example.com
telnet host.example.com 22

# Solutions
# 1. Check network connectivity
ping host.example.com
traceroute host.example.com

# 2. Check firewall rules
sudo ufw status
sudo iptables -L -n

# 3. Check service status
systemctl status sshd
systemctl status winrm

# 4. Verify DNS resolution
nslookup host.example.com
dig host.example.com
```

#### WinRM Connection Issues
```bash
# Symptoms
ansible windows -m win_ping -i inventory/hosts.ini
# 401 - Unauthorized

# Diagnosis
# Test WinRM connection manually
python3 -c "
import winrm
session = winrm.Session('https://windows-host:5986/wsman', auth=('user', 'pass'))
print(session.run_cmd('hostname'))
"

# Solutions
# 1. Check WinRM service
powershell -Command "Get-Service WinRM"

# 2. Test WinRM configuration
powershell -Command "Test-WSMan -ComputerName localhost -Port 5986 -UseSSL"

# 3. Check listener configuration
powershell -Command "Get-ChildItem WSMan:\localhost\Listener"

# 4. Verify certificate
powershell -Command "Get-ChildItem Cert:\LocalMachine\My | Where-Object {\$_.Subject -match \$env:COMPUTERNAME}"
```

### Service Deployment Issues

#### GLPI Installation Failures

##### Database Connection Issues
```bash
# Symptoms
# GLPI installation shows database connection error

# Diagnosis
mysql -u glpi -p glpi -e "SHOW TABLES;"
systemctl status mysql
tail -f /var/log/mysql/error.log

# Solutions
# 1. Check database service
systemctl restart mysql
systemctl enable mysql

# 2. Verify database credentials
mysql -u root -p
CREATE USER 'glpi'@'localhost' IDENTIFIED BY 'password';
GRANT ALL PRIVILEGES ON glpi.* TO 'glpi'@'localhost';
FLUSH PRIVILEGES;

# 3. Check database configuration
cat /etc/mysql/mysql.conf.d/mysqld.cnf

# 4. Test connection
mysql -u glpi -p glpi -e "SELECT 1;"
```

##### Web Server Issues
```bash
# Symptoms
# GLPI web interface not accessible

# Diagnosis
systemctl status apache2
curl -I http://localhost
tail -f /var/log/apache2/error.log

# Solutions
# 1. Check Apache configuration
apache2ctl configtest
apache2ctl -S

# 2. Verify PHP installation
php -v
php -m | grep mysql

# 3. Check file permissions
chown -R www-data:www-data /var/www/glpi
chmod -R 755 /var/www/glpi

# 4. Test web server
curl -I http://localhost
curl -I https://localhost
```

##### Agent Communication Issues
```bash
# Symptoms
# GLPI agents not reporting to server

# Diagnosis
tail -f /var/log/glpi-agent.log
netstat -an | grep :80
curl -I https://glpi-server.example.com

# Solutions
# 1. Check agent service
systemctl status glpi-agent
systemctl restart glpi-agent

# 2. Verify agent configuration
cat /etc/glpi-agent.cfg
# Check server URL and credentials

# 3. Test network connectivity
curl -k https://glpi-server.example.com
telnet glpi-server.example.com 443

# 4. Force inventory
glpi-agent --task inventory --debug
```

#### Wazuh Installation Failures

##### Elasticsearch Issues
```bash
# Symptoms
# Elasticsearch cluster health red
curl -X GET "localhost:9200/_cluster/health?pretty"

# Diagnosis
systemctl status elasticsearch
tail -f /var/log/elasticsearch/elasticsearch.log
df -h /var/lib/elasticsearch

# Solutions
# 1. Check Elasticsearch service
systemctl restart elasticsearch
systemctl enable elasticsearch

# 2. Verify configuration
cat /etc/elasticsearch/elasticsearch.yml
# Check cluster.name, network.host, discovery.type

# 3. Check memory settings
cat /etc/elasticsearch/jvm.options.d/custom.options
# Ensure -Xms and -Xmx are set appropriately

# 4. Check disk space
df -h /var/lib/elasticsearch
# Ensure at least 20% free space
```

##### Kibana Issues
```bash
# Symptoms
# Kibana not accessible
curl -I http://localhost:5601

# Diagnosis
systemctl status kibana
tail -f /var/log/kibana/kibana.log
netstat -an | grep :5601

# Solutions
# 1. Check Kibana service
systemctl restart kibana
systemctl enable kibana

# 2. Verify configuration
cat /etc/kibana/kibana.yml
# Check elasticsearch.hosts, server.host, server.port

# 3. Check Elasticsearch connection
curl -X GET "localhost:9200/_cluster/health"

# 4. Test Kibana
curl -I http://localhost:5601
curl -I http://localhost:5601/api/status
```

##### Wazuh Manager Issues
```bash
# Symptoms
# Wazuh agents not connecting

# Diagnosis
systemctl status wazuh-manager
tail -f /var/ossec/logs/ossec.log
netstat -an | grep :1514

# Solutions
# 1. Check Wazuh Manager service
systemctl restart wazuh-manager
systemctl enable wazuh-manager

# 2. Verify configuration
cat /var/ossec/etc/ossec.conf
# Check <remote> and <client> sections

# 3. Check firewall
sudo ufw status | grep 1514
sudo iptables -L -n | grep 1514

# 4. Test agent registration
/var/ossec/bin/agent_control -l
```

### Performance Issues

#### Slow Response Times
```bash
# Symptoms
# Web interfaces responding slowly
curl -o /dev/null -s -w "%{time_total}\n" https://service-url

# Diagnosis
top -b -n 1
free -h
iostat -x 1
netstat -an | grep ESTABLISHED | wc -l

# Solutions
# 1. Check system resources
top
htop
iotop

# 2. Optimize configuration
# Tune database parameters
# Adjust worker processes
# Enable caching

# 3. Scale horizontally
# Add more servers
# Load balance traffic
# Distribute workload

# 4. Monitor performance
# Set up monitoring dashboards
# Configure alerts
# Track metrics over time
```

#### Memory Issues
```bash
# Symptoms
# Services crashing due to out-of-memory errors
dmesg | grep -i "killed process"

# Diagnosis
free -h
ps aux --sort=-%mem | head -10
cat /proc/meminfo

# Solutions
# 1. Check memory usage
free -h
ps aux --sort=-%mem

# 2. Optimize memory settings
# Tune JVM heap size
# Adjust database buffers
# Enable memory caching

# 3. Add swap space
sudo fallocate -l 2G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile

# 4. Monitor memory
# Set up memory alerts
# Track memory trends
# Plan capacity upgrades
```

## Debugging Tools and Techniques

### Ansible Debugging

#### Verbose Mode
```bash
# Increase verbosity for debugging
ansible all -m ping -i inventory/hosts.ini -vvv

# Show task execution time
ansible all -m ping -i inventory/hosts.ini --profile-tasks

# Check syntax
ansible-playbook --syntax-check playbook.yml

# Dry run
ansible-playbook --check playbook.yml
```

#### Connection Debugging
```bash
# Test specific connection plugin
ansible windows -m win_ping -i inventory/hosts.ini -c winrm

# Test with specific transport
ansible windows -m win_ping -i inventory/hosts.ini -e "ansible_winrm_transport=ntlm"

# Debug inventory
ansible-inventory -i inventory/hosts.ini --list -vvv
```

### System Debugging

#### Log Analysis
```bash
# System logs
journalctl -u service-name -f
tail -f /var/log/service.log

# Application logs
tail -f /var/log/glpi-agent.log
tail -f /var/ossec/logs/ossec.log

# Web server logs
tail -f /var/log/apache2/access.log
tail -f /var/log/apache2/error.log
```

#### Network Debugging
```bash
# Network connectivity
ping host.example.com
traceroute host.example.com
mtr host.example.com

# Port scanning
nmap -p 22,80,443,5986 host.example.com
netstat -an | grep :port

# DNS resolution
nslookup host.example.com
dig host.example.com
host host.example.com
```

#### Process Debugging
```bash
# Process information
ps aux | grep process-name
pgrep -f process-name

# Process monitoring
top -p PID
strace -p PID
lsof -p PID
```

## Troubleshooting Scripts

### System Health Check
```bash
#!/bin/bash
# scripts/system_health_check.sh

LOG_FILE="/tmp/system_health_check.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

echo "[$DATE] Starting system health check" > $LOG_FILE

# Check system resources
echo "=== System Resources ===" >> $LOG_FILE
free -h >> $LOG_FILE
df -h >> $LOG_FILE
uptime >> $LOG_FILE

# Check services
echo "=== Service Status ===" >> $LOG_FILE
systemctl status apache2 >> $LOG_FILE
systemctl status mysql >> $LOG_FILE
systemctl status elasticsearch >> $LOG_FILE
systemctl status kibana >> $LOG_FILE
systemctl status wazuh-manager >> $LOG_FILE

# Check network connectivity
echo "=== Network Connectivity ===" >> $LOG_FILE
ping -c 3 localhost >> $LOG_FILE
curl -I http://localhost >> $LOG_FILE
curl -I https://localhost >> $LOG_FILE

# Check logs for errors
echo "=== Recent Errors ===" >> $LOG_FILE
tail -20 /var/log/apache2/error.log >> $LOG_FILE
tail -20 /var/log/mysql/error.log >> $LOG_FILE
tail -20 /var/ossec/logs/ossec.log >> $LOG_FILE

echo "[$DATE] System health check completed" >> $LOG_FILE
echo "Results saved to: $LOG_FILE"
```

### Connectivity Test
```bash
#!/bin/bash
# scripts/connectivity_test.sh

HOSTS_FILE="inventory/hosts.ini"
LOG_FILE="/tmp/connectivity_test.log"

echo "Testing connectivity to all hosts..." > $LOG_FILE

# Extract hostnames from inventory
HOSTS=$(grep -E '^\[.*\]' $HOSTS_FILE | grep -v '^\[' | tr -d ' ')

for host in $HOSTS; do
    echo "Testing $host..." >> $LOG_FILE
    
    # Test SSH (Linux)
    if ping -c 1 $host >/dev/null 2>&1; then
        echo "  PING: OK" >> $LOG_FILE
        
        # Test SSH
        if ssh -o BatchMode=yes -o ConnectTimeout=5 $host "echo SSH_OK" >/dev/null 2>&1; then
            echo "  SSH: OK" >> $LOG_FILE
        else
            echo "  SSH: FAILED" >> $LOG_FILE
        fi
        
        # Test WinRM
        if timeout 5 bash -c "</dev/tcp/$host/5986" 2>/dev/null; then
            echo "  WinRM: OK" >> $LOG_FILE
        else
            echo "  WinRM: FAILED" >> $LOG_FILE
        fi
    else
        echo "  PING: FAILED" >> $LOG_FILE
    fi
done

echo "Connectivity test completed. Results in $LOG_FILE"
```

### Service Validation
```python
#!/usr/bin/env python3
# scripts/service_validation.py

import requests
import subprocess
import json
import sys

def check_service(url, service_name, expected_status=200):
    """Check if a service is responding correctly"""
    try:
        response = requests.get(url, timeout=10, verify=False)
        status = "UP" if response.status_code == expected_status else "DOWN"
        return {"service": service_name, "url": url, "status": status, "code": response.status_code}
    except Exception as e:
        return {"service": service_name, "url": url, "status": "ERROR", "error": str(e)}

def check_system_service(service_name):
    """Check if a system service is running"""
    try:
        result = subprocess.run(['systemctl', 'is-active', service_name], 
                              capture_output=True, text=True, timeout=5)
        status = "RUNNING" if result.stdout.strip() == "active" else "STOPPED"
        return {"service": service_name, "status": status}
    except Exception as e:
        return {"service": service_name, "status": "ERROR", "error": str(e)}

def main():
    services = [
        {"name": "GLPI Web", "url": "http://localhost/glpi"},
        {"name": "Kibana", "url": "http://localhost:5601"},
        {"name": "Wazuh API", "url": "https://localhost:55000"},
    ]
    
    system_services = [
        "apache2",
        "mysql",
        "elasticsearch",
        "kibana",
        "wazuh-manager",
        "wazuh-api"
    ]
    
    results = {
        "web_services": [],
        "system_services": []
    }
    
    # Check web services
    for service in services:
        result = check_service(service["url"], service["name"])
        results["web_services"].append(result)
    
    # Check system services
    for service in system_services:
        result = check_system_service(service)
        results["system_services"].append(result)
    
    # Print results
    print(json.dumps(results, indent=2))
    
    # Return appropriate exit code
    failed_services = [s for s in results["web_services"] + results["system_services"] 
                      if s.get("status") not in ["UP", "RUNNING"]]
    
    if failed_services:
        print(f"\nFailed services: {len(failed_services)}")
        sys.exit(1)
    else:
        print("\nAll services running correctly")
        sys.exit(0)

if __name__ == "__main__":
    main()
```

## Emergency Procedures

### Service Recovery
```bash
#!/bin/bash
# scripts/emergency_recovery.sh

echo "Starting emergency recovery procedures..."

# Restart critical services
systemctl restart apache2 mysql elasticsearch kibana wazuh-manager wazuh-api

# Check service status
for service in apache2 mysql elasticsearch kibana wazuh-manager wazuh-api; do
    echo "Checking $service..."
    systemctl is-active $service
done

# Restore from backup if needed
if [ "$1" = "restore" ]; then
    echo "Restoring from backup..."
    # Add backup restoration commands here
fi

echo "Emergency recovery completed"
```

### Rollback Procedure
```bash
#!/bin/bash
# scripts/rollback.sh

BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "Starting rollback procedure..."

# Stop services
systemctl stop apache2 mysql elasticsearch kibana wazuh-manager wazuh-api

# Restore from latest backup
LATEST_BACKUP=$(ls -t $BACKUP_DIR | head -1)
echo "Restoring from backup: $LATEST_BACKUP"

# Extract backup
tar -xzf $BACKUP_DIR/$LATEST_BACKUP -C /

# Restart services
systemctl start apache2 mysql elasticsearch kibana wazuh-manager wazuh-api

# Verify restoration
./scripts/service_validation.py

echo "Rollback completed"
```

## Troubleshooting Checklist

### Before Contacting Support
- [ ] Check system logs for errors
- [ ] Verify network connectivity
- [ ] Confirm service status
- [ ] Review recent changes
- [ ] Check resource utilization
- [ ] Test with minimal configuration
- [ ] Document error messages
- [ ] Gather system information

### Information to Collect
- [ ] System configuration files
- [ ] Service logs
- [ ] Network configuration
- [ ] Resource usage data
- [ ] Error messages
- [ ] Recent changes
- [ ] Steps to reproduce
- [ ] Expected vs actual behavior

### Escalation Process
1. **Level 1**: Basic troubleshooting
2. **Level 2**: Advanced debugging
3. **Level 3**: Expert consultation
4. **Level 4**: Vendor support

## Preventive Measures

### Monitoring Setup
- [ ] System resource monitoring
- [ ] Service health checks
- [ ] Network connectivity monitoring
- [ ] Log aggregation and analysis
- [ ] Performance metrics collection
- [ ] Alert configuration

### Maintenance Procedures
- [ ] Regular system updates
- [ ] Log rotation and cleanup
- [ ] Backup verification
- [ ] Performance tuning
- [ ] Security audits
- [ ] Documentation updates

### Best Practices
- [ ] Use version control for configurations
- [ ] Implement change management
- [ ] Document all changes
- [ ] Test changes in staging
- [ ] Keep backups current
- [ ] Monitor system health

## Next Steps

After resolving issues:
1. Document root cause and solution
2. Update troubleshooting guide
3. Implement preventive measures
4. Train team on common issues
5. Set up automated monitoring
6. Schedule regular maintenance
