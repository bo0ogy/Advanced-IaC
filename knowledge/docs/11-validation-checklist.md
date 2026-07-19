# Validation Checklist

## Overview

This comprehensive validation checklist ensures that all components of the Ansible automation lab are properly installed, configured, and functioning correctly.

## Validation Categories

### 1. Infrastructure Validation
### 2. Connectivity Validation
### 3. Service Validation
### 4. Integration Validation
### 5. Security Validation
### 6. Performance Validation

## Infrastructure Validation

### Control Node
- [ ] Ansible installed and accessible
  ```bash
  ansible --version
  ansible --version | grep "ansible"
  ```
- [ ] Required Python packages installed
  ```bash
  pip list | grep -E "(pywinrm|requests|kerberos)"
  ```
- [ ] Ansible collections installed
  ```bash
  ansible-galaxy collection list | grep -E "(community.windows|ansible.posix)"
  ```
- [ ] Configuration files present
  ```bash
  ls -la ansible.cfg inventory/ playbooks/ roles/
  ```
- [ ] SSH keys configured
  ```bash
  ssh-add -l
  ls -la ~/.ssh/
  ```

### Network Infrastructure
- [ ] DNS resolution working
  ```bash
  nslookup glpi-server.example.com
  nslookup wazuh-server.example.com
  ```
- [ ] Network connectivity between components
  ```bash
  ping -c 3 glpi-server.example.com
  ping -c 3 wazuh-server.example.com
  ```
- [ ] Required ports open and accessible
  ```bash
  nmap -p 22,80,443,1514,1515,55000,5601,5986 glpi-server.example.com
  nmap -p 22,80,443,1514,1515,55000,5601,5986 wazuh-server.example.com
  ```
- [ ] Firewall rules configured
  ```bash
  sudo ufw status verbose
  sudo firewall-cmd --list-all
  ```

## Connectivity Validation

### Linux Hosts
- [ ] SSH connectivity working
  ```bash
  ansible linux -m ping -i inventory/hosts.ini
  ssh -o BatchMode=yes user@linux-host.example.com "echo SSH OK"
  ```
- [ ] Sudo access configured
  ```bash
  ansible linux -m command -a "sudo whoami" -i inventory/hosts.ini
  ```
- [ ] Python interpreter accessible
  ```bash
  ansible linux -m command -a "python3 --version" -i inventory/hosts.ini
  ```
- [ ] Package manager working
  ```bash
  ansible linux -m package_facts -i inventory/hosts.ini
  ```

### Windows Hosts
- [ ] WinRM connectivity working
  ```bash
  ansible windows -m win_ping -i inventory/hosts.ini
  ```
- [ ] PowerShell execution working
  ```bash
  ansible windows -m win_shell -a "Get-Process | Select-Object -First 3" -i inventory/hosts.ini
  ```
- [ ] File system access working
  ```bash
  ansible windows -m win_file -a "path=C:\\temp\\ansible-test state=directory" -i inventory/hosts.ini
  ```
- [ ] Service management working
  ```bash
  ansible windows -m win_service_info -a "name=WinRM" -i inventory/hosts.ini
  ```

## Service Validation

### GLPI Server
- [ ] Apache/Nginx service running
  ```bash
  systemctl status apache2
  systemctl status nginx
  ```
- [ ] PHP configuration correct
  ```bash
  php -v
  php -m | grep -E "(mysql|gd|curl)"
  ```
- [ ] Database service running
  ```bash
  systemctl status mysql
  systemctl status mariadb
  mysql -u glpi -p -e "SHOW DATABASES;"
  ```
- [ ] GLPI web interface accessible
  ```bash
  curl -k -I https://glpi-server.example.com
  curl -s -o /dev/null -w "%{http_code}" https://glpi-server.example.com
  ```
- [ ] GLPI database tables created
  ```bash
  mysql -u glpi -p glpi -e "SHOW TABLES;" | wc -l
  ```
- [ ] Admin account accessible
  ```bash
  curl -k -d "name=glpi&password=glpi" https://glpi-server.example.com/index.php
  ```

### GLPI Agents
- [ ] Agent service running (Linux)
  ```bash
  systemctl status glpi-agent
  ps aux | grep glpi-agent
  ```
- [ ] Agent service running (Windows)
  ```powershell
  Get-Service glpi-agent
  Get-Process | Where-Object {$_.ProcessName -like "*glpi*"}
  ```
- [ ] Agent configuration correct
  ```bash
  cat /etc/glpi-agent.cfg
  type "C:\\Program Files\\GLPI-Agent\\glpi-agent.cfg"
  ```
- [ ] Agent communicating with server
  ```bash
  tail -f /var/log/glpi-agent.log
  Get-Content "C:\\Program Files\\GLPI-Agent\\glpi-agent.log" -Tail 20
  ```
- [ ] Inventory data being collected
  ```bash
  glpi-agent --task inventory --test
  ```
- [ ] Scheduled tasks running
  ```bash
  crontab -l | grep glpi
  Get-ScheduledTask | Where-Object {$_.TaskName -like "*glpi*"}
  ```

### Wazuh Server
- [ ] Elasticsearch service running
  ```bash
  systemctl status elasticsearch
  curl -X GET "localhost:9200/_cluster/health?pretty"
  ```
- [ ] Kibana service running
  ```bash
  systemctl status kibana
  curl -I http://localhost:5601
  ```
- [ ] Wazuh Manager service running
  ```bash
  systemctl status wazuh-manager
  ps aux | grep wazuh-manager
  ```
- [ ] Wazuh API service running
  ```bash
  systemctl status wazuh-api
  curl -k -u wazuh:password https://localhost:55000
  ```
- [ ] Wazuh Kibana plugin installed
  ```bash
  ls /usr/share/kibana/plugins/wazuh
  ```
- [ ] Agent registration working
  ```bash
  curl -k -u wazuh:password -X GET "https://localhost:55000/agents"
  ```

### Wazuh Agents
- [ ] Agent service running (Linux)
  ```bash
  systemctl status wazuh-agent
  ps aux | grep wazuh-agent
  ```
- [ ] Agent service running (Windows)
  ```powershell
  Get-Service OssecSvc
  Get-Process | Where-Object {$_.ProcessName -like "*ossec*"}
  ```
- [ ] Agent configuration correct
  ```bash
  cat /var/ossec/etc/ossec.conf
  type "C:\\Program Files (x86)\\ossec-agent\\ossec.conf"
  ```
- [ ] Agent communicating with manager
  ```bash
  /var/ossec/bin/agent-control -i
  "C:\\Program Files (x86)\\ossec-agent\\agent-control.exe" -i
  ```
- [ ] Logs being collected
  ```bash
  tail -f /var/ossec/logs/ossec.log
  ```
- [ ] Rules being applied
  ```bash
  grep "Rule" /var/ossec/logs/alerts.log
  ```

## Integration Validation

### GLPI-Wazuh Integration
- [ ] Wazuh alerts creating GLPI tickets
  ```bash
  # Check GLPI for tickets from Wazuh
  mysql -u glpi -p glpi -e "SELECT * FROM glpi_tickets WHERE content LIKE '%wazuh%';"
  ```
- [ ] Asset synchronization working
  ```bash
  # Check if Wazuh agents appear in GLPI inventory
  mysql -u glpi -p glpi -e "SELECT * FROM glpi_computers WHERE name LIKE '%wazuh%';"
  ```
- [ ] Webhooks configured correctly
  ```bash
  # Test webhook endpoint
  curl -X POST -H "Content-Type: application/json" -d '{"test": "data"}' https://glpi-server.example.com/webhook/wazuh
  ```

### Monitoring Integration
- [ ] Metrics being collected
  ```bash
  # Check Elasticsearch indices
  curl -X GET "localhost:9200/_cat/indices?v"
  ```
- [ ] Dashboards populated
  ```bash
  # Check Kibana dashboards
  curl -X GET "localhost:5601/api/saved_objects/_find?type=dashboard"
  ```
- [ ] Alerts configured
  ```bash
  # Check alert rules
  curl -k -u wazuh:password -X GET "https://localhost:55000/rules"
  ```

## Security Validation

### Authentication and Authorization
- [ ] SSH key authentication working
  ```bash
  ssh -o PasswordAuthentication=no user@linux-host.example.com
  ```
- [ ] WinRM authentication secure
  ```bash
  # Test certificate-based authentication
  openssl s_client -connect windows-host:5986
  ```
- [ ] Database access secured
  ```bash
  mysql -u glpi -p -e "SELECT User, Host FROM mysql.user;"
  ```
- [ ] API authentication working
  ```bash
  curl -k -u wazuh:password https://wazuh-server:55000
  ```

### SSL/TLS Configuration
- [ ] SSL certificates valid
  ```bash
  openssl x509 -in /path/to/cert.crt -text -noout
  openssl s_client -connect glpi-server:443
  ```
- [ ] Certificate chains complete
  ```bash
  openssl verify -CAfile /path/to/ca-bundle.crt /path/to/cert.crt
  ```
- [ ] HTTPS only (no HTTP)
  ```bash
  curl -I http://glpi-server.example.com
  # Should return redirect or error
  ```

### Access Control
- [ ] Firewall rules restrictive
  ```bash
  sudo ufw status verbose
  sudo iptables -L -n
  ```
- [ ] Service accounts with minimal privileges
  ```bash
  # Check service account permissions
  id glpi
  id wazuh
  ```
- [ ] File permissions correct
  ```bash
  find /var/www/glpi -type f -perm /o+w
  find /var/ossec -type f -perm /o+w
  ```

## Performance Validation

### System Performance
- [ ] CPU usage within limits
  ```bash
  top -b -n 1 | grep "Cpu(s)"
  wmic cpu get loadpercentage
  ```
- [ ] Memory usage within limits
  ```bash
  free -h
  wmic OS get TotalVisibleMemorySize,FreePhysicalMemory
  ```
- [ ] Disk space sufficient
  ```bash
  df -h
  wmic logicaldisk get size,freespace,caption
  ```
- [ ] Network latency acceptable
  ```bash
  ping -c 10 glpi-server.example.com | tail -1
  ping -n 10 wazuh-server.example.com | findstr "Average"
  ```

### Service Performance
- [ ] Web server response time
  ```bash
  curl -o /dev/null -s -w "%{time_total}\n" https://glpi-server.example.com
  curl -o /dev/null -s -w "%{time_total}\n" http://wazuh-server:5601
  ```
- [ ] Database query performance
  ```bash
  mysql -u glpi -p -e "SELECT COUNT(*) FROM glpi_computers;"
  ```
- [ ] Elasticsearch cluster health
  ```bash
  curl -X GET "localhost:9200/_cluster/health?pretty"
  ```
- [ ] Agent communication latency
  ```bash
  /var/ossec/bin/agent-control -l
  ```

## Automated Validation Script

### validation.yml Playbook
```yaml
---
- name: Comprehensive System Validation
  hosts: all
  gather_facts: yes
  vars:
    validation_results: []
    validation_timestamp: "{{ ansible_date_time.epoch }}"
  
  tasks:
    - name: Run connectivity tests
      ping:
        data: "validation-{{ inventory_hostname }}"
      register: connectivity_test
    
    - name: Run service checks
      include_tasks: tasks/check_services.yml
      vars:
        service_list: "{{ services[ansible_os_family] }}"
    
    - name: Run performance checks
      include_tasks: tasks/check_performance.yml
    
    - name: Collect validation results
      set_fact:
        validation_results: "{{ validation_results + [{
          'host': inventory_hostname,
          'connectivity': connectivity_test.ping == 'pong',
          'services': service_results,
          'performance': performance_results,
          'timestamp': validation_timestamp
        }] }}"
    
    - name: Generate validation report
      template:
        src: templates/validation_report.j2
        dest: "reports/validation_{{ validation_timestamp }}.html"
      delegate_to: localhost
    
    - name: Display validation summary
      debug:
        msg:
          - "Validation completed for {{ inventory_hostname }}"
          - "Connectivity: {{ 'PASS' if connectivity_test.ping == 'pong' else 'FAIL' }}"
          - "Services: {{ service_results.pass | length }}/{{ service_results.total | length }}"
          - "Performance: {{ 'OK' if performance_results.status == 'ok' else 'WARNING' }}"
```

## Validation Reports

### HTML Report Template
```html
<!-- templates/validation_report.j2 -->
<!DOCTYPE html>
<html>
<head>
    <title>Ansible Automation Lab Validation Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background-color: #f0f0f0; padding: 20px; border-radius: 5px; }
        .section { margin: 20px 0; padding: 15px; border: 1px solid #ddd; border-radius: 5px; }
        .pass { color: green; }
        .fail { color: red; }
        .warning { color: orange; }
        table { width: 100%; border-collapse: collapse; margin: 10px 0; }
        th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }
        th { background-color: #f2f2f2; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Ansible Automation Lab Validation Report</h1>
        <p>Generated: {{ ansible_date_time.iso8601 }}</p>
        <p>Total Hosts: {{ validation_results | length }}</p>
    </div>

    <div class="section">
        <h2>Summary</h2>
        <table>
            <tr>
                <th>Category</th>
                <th>Pass</th>
                <th>Fail</th>
                <th>Warning</th>
            </tr>
            <tr>
                <td>Connectivity</td>
                <td class="pass">{{ validation_results | selectattr('connectivity') | list | length }}</td>
                <td class="fail">{{ validation_results | rejectattr('connectivity') | list | length }}</td>
                <td>0</td>
            </tr>
            <tr>
                <td>Services</td>
                <td class="pass">{{ validation_results | sum(attribute='services.pass') }}</td>
                <td class="fail">{{ validation_results | sum(attribute='services.fail') }}</td>
                <td>0</td>
            </tr>
        </table>
    </div>

    <div class="section">
        <h2>Detailed Results</h2>
        {% for host in validation_results %}
        <h3>{{ host.host }}</h3>
        <table>
            <tr>
                <th>Test</th>
                <th>Status</th>
                <th>Details</th>
            </tr>
            <tr>
                <td>Connectivity</td>
                <td class="{{ 'pass' if host.connectivity else 'fail' }}">
                    {{ 'PASS' if host.connectivity else 'FAIL' }}
                </td>
                <td>Ping response received</td>
            </tr>
            {% for service in host.services.results %}
            <tr>
                <td>{{ service.name }}</td>
                <td class="{{ 'pass' if service.status else 'fail' }}">
                    {{ 'RUNNING' if service.status else 'STOPPED' }}
                </td>
                <td>{{ service.details }}</td>
            </tr>
            {% endfor %}
        </table>
        {% endfor %}
    </div>
</body>
</html>
```

## Troubleshooting Guide

### Common Validation Failures

#### Connectivity Issues
```bash
# Symptoms
ansible all -m ping -i inventory/hosts.ini
# UNREACHABLE!

# Solutions
1. Check network connectivity
2. Verify firewall rules
3. Validate authentication
4. Check service status
```

#### Service Issues
```bash
# Symptoms
systemctl status service-name
# FAILED! Service not running

# Solutions
1. Check service logs
2. Verify configuration
3. Check dependencies
4. Restart service
```

#### Performance Issues
```bash
# Symptoms
curl -o /dev/null -s -w "%{time_total}\n" https://service-url
# > 5.0 seconds

# Solutions
1. Check system resources
2. Optimize configuration
3. Scale horizontally
4. Tune performance parameters
```

## Final Validation Checklist

### Pre-Production
- [ ] All validation tests passing
- [ ] Performance benchmarks met
- [ ] Security scan completed
- [ ] Documentation updated
- [ ] Backup procedures tested
- [ ] Monitoring configured
- [ ] Alert rules tested
- [ ] User access verified

### Production Ready
- [ ] Change management process followed
- [ ] Stakeholder approval received
- [ ] Rollback plan documented
- [ ] Support team trained
- [ ] Maintenance schedule defined
- [ ] SLA metrics established
- [ ] Disaster recovery tested
- [ ] Business continuity verified

## Next Steps

After successful validation:
1. Schedule regular validation checks
2. Set up automated monitoring
3. Implement continuous improvement
4. Plan for scalability
5. Document lessons learned
6. Prepare for production deployment
