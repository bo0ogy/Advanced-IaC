# Wazuh Deployment

## Overview

Wazuh is an open-source security monitoring solution that integrates XDR (Extended Detection and Response) with SIEM (Security Information and Event Management). This guide covers automated deployment of Wazuh server and agents.

## Wazuh Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Wazuh Server  │◄───│   Wazuh Agents  │◄───│   End Devices   │
│                 │    │                 │    │                 │
│   Manager       │    │   Monitoring    │    │   Windows/Linux │
│   API           │    │   Detection     │    │   Network       │
│   Dashboard     │    │   Response      │    │   Applications  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │   Elastic Stack │
                    │                 │
                    │   Elasticsearch │
                    │   Kibana        │
                    │   Logstash      │
                    └─────────────────┘
```

## Prerequisites

### Server Requirements
- **OS**: Ubuntu 20.04+ or CentOS 8+
- **CPU**: 4 cores minimum, 8 cores recommended
- **Memory**: 8GB RAM minimum, 16GB recommended
- **Storage**: 100GB+ SSD storage
- **Network**: Ports 1514, 1515, 55000 accessible

### Software Requirements
- Elasticsearch 7.x
- Kibana 7.x
- OpenJDK 11+
- Python 3.6+

## Wazuh Server Deployment

### wazuh.yml Playbook
```yaml
---
- name: Deploy Wazuh Server
  hosts: wazuh_servers
  become: yes
  vars:
    wazuh_version: "4.3.0"
    wazuh_manager_port: 1514
    wazuh_api_port: 55000
    wazuh_api_user: "wazuh"
    wazuh_api_password: "{{ vault_wazuh_api_password }}"
    elasticsearch_version: "7.10.2"
    kibana_version: "7.10.2"
    
  tasks:
    - name: Add Wazuh repository GPG key
      apt_key:
        url: "https://packages.wazuh.com/key/GPG-KEY-WAZUH"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Wazuh repository
      apt_repository:
        repo: "deb https://packages.wazuh.com/4.x/apt/ stable main"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Wazuh repository (CentOS)
      yum_repository:
        name: wazuh
        description: Wazuh repository
        baseurl: "https://packages.wazuh.com/4.x/yum/"
        gpgkey: "https://packages.wazuh.com/key/GPG-KEY-WAZUH"
        gpgcheck: yes
        enabled: yes
      when: ansible_os_family == "RedHat"
    
    - name: Add Elasticsearch repository GPG key
      apt_key:
        url: "https://artifacts.elastic.co/GPG-KEY-elasticsearch"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Elasticsearch repository
      apt_repository:
        repo: "deb https://artifacts.elastic.co/packages/7.x/apt stable main"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Elasticsearch repository (CentOS)
      yum_repository:
        name: elasticsearch
        description: Elasticsearch repository
        baseurl: "https://artifacts.elastic.co/packages/7.x/yum"
        gpgkey: "https://artifacts.elastic.co/GPG-KEY-elasticsearch"
        gpgcheck: yes
        enabled: yes
      when: ansible_os_family == "RedHat"
    
    - name: Install Java
      package:
        name:
          - openjdk-11-jdk
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install Java (CentOS)
      package:
        name:
          - java-11-openjdk
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Install Elasticsearch
      package:
        name: "elasticsearch={{ elasticsearch_version }}"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install Elasticsearch (CentOS)
      package:
        name: elasticsearch
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Configure Elasticsearch
      template:
        src: elasticsearch.yml.j2
        dest: /etc/elasticsearch/elasticsearch.yml
        owner: root
        group: elasticsearch
        mode: '0660'
      notify: restart elasticsearch
    
    - name: Configure JVM options for Elasticsearch
      template:
        src: jvm.options.j2
        dest: /etc/elasticsearch/jvm.options.d/custom.options
        owner: root
        group: elasticsearch
        mode: '0660'
      notify: restart elasticsearch
    
    - name: Start and enable Elasticsearch
      service:
        name: elasticsearch
        state: started
        enabled: yes
    
    - name: Wait for Elasticsearch to be ready
      uri:
        url: "http://localhost:9200/_cluster/health"
        method: GET
        status_code: 200
      register: es_health
      until: es_health.status == 200
      retries: 30
      delay: 10
    
    - name: Install Kibana
      package:
        name: "kibana={{ kibana_version }}"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install Kibana (CentOS)
      package:
        name: kibana
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Configure Kibana
      template:
        src: kibana.yml.j2
        dest: /etc/kibana/kibana.yml
        owner: root
        group: kibana
        mode: '0660'
      notify: restart kibana
    
    - name: Start and enable Kibana
      service:
        name: kibana
        state: started
        enabled: yes
    
    - name: Install Wazuh Manager
      package:
        name: "wazuh-manager={{ wazuh_version }}*"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install Wazuh Manager (CentOS)
      package:
        name: wazuh-manager
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Configure Wazuh Manager
      template:
        src: ossec.conf.j2
        dest: /var/ossec/etc/ossec.conf
        owner: root
        group: ossec
        mode: '0660'
      notify: restart wazuh-manager
    
    - name: Configure Wazuh local internal options
      template:
        src: local_internal_options.conf.j2
        dest: /var/ossec/etc/local_internal_options.conf
        owner: root
        group: ossec
        mode: '0660'
    
    - name: Install Wazuh API
      package:
        name: "wazuh-api={{ wazuh_version }}*"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install Wazuh API (CentOS)
      package:
        name: wazuh-api
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Configure Wazuh API
      template:
        src: api.yaml.j2
        dest: /var/ossec/api/configuration/api.yaml
        owner: root
        group: ossec
        mode: '0660'
      notify: restart wazuh-api
    
    - name: Create Wazuh API user
      shell: |
        cd /var/ossec/api/configuration/auth
        htpasswd -b -c user.auth {{ wazuh_api_user }} {{ wazuh_api_password }}
      notify: restart wazuh-api
    
    - name: Start and enable Wazuh services
      service:
        name: "{{ item }}"
        state: started
        enabled: yes
      loop:
        - wazuh-manager
        - wazuh-api
    
    - name: Install Wazuh Kibana plugin
      shell: |
        sudo -u kibana /usr/share/kibana/bin/kibana-plugin install https://packages.wazuh.com/4.x/ui/kibana/wazuh_kibana-{{ wazuh_version }}_7.10.2-1.zip
      args:
        creates: /usr/share/kibana/plugins/wazuh
      notify: restart kibana
    
    - name: Configure firewall
      ufw:
        rule: allow
        port: "{{ item }}"
        proto: tcp
      loop:
        - "1514"
        - "1515"
        - "55000"
        - "5601"
      when: ansible_os_family == "Debian"
    
    - name: Configure firewall (firewalld)
      firewalld:
        port: "{{ item }}/tcp"
        permanent: yes
        state: enabled
        immediate: yes
      loop:
        - "1514"
        - "1515"
        - "55000"
        - "5601"
      when: ansible_os_family == "RedHat"
    
    - name: Display Wazuh installation information
      debug:
        msg:
          - "Wazuh installation completed!"
          - "Wazuh Manager: https://{{ inventory_hostname }}:55000"
          - "Kibana Dashboard: http://{{ inventory_hostname }}:5601"
          - "API User: {{ wazuh_api_user }}"
          - "Default agents will connect on port 1514"

  handlers:
    - name: restart elasticsearch
      service:
        name: elasticsearch
        state: restarted
    
    - name: restart kibana
      service:
        name: kibana
        state: restarted
    
    - name: restart wazuh-manager
      service:
        name: wazuh-manager
        state: restarted
    
    - name: restart wazuh-api
      service:
        name: wazuh-api
        state: restarted
```

## Wazuh Agent Deployment

### Windows Agent Deployment
```yaml
---
- name: Deploy Wazuh Agent on Windows
  hosts: windows
  vars:
    wazuh_manager_ip: "wazuh-server.example.com"
    wazuh_agent_name: "{{ inventory_hostname }}"
    wazuh_agent_group: "windows"
  
  tasks:
    - name: Download Wazuh Agent
      win_get_url:
        url: "https://packages.wazuh.com/4.x/windows/wazuh-agent-4.3.0-1.msi"
        dest: "C:\\temp\\wazuh-agent.msi"
    
    - name: Install Wazuh Agent
      win_package:
        path: "C:\\temp\\wazuh-agent.msi"
        arguments: >
          /quiet
          WAZUH_MANAGER="{{ wazuh_manager_ip }}"
          WAZUH_AGENT_NAME="{{ wazuh_agent_name }}"
          WAZUH_AGENT_GROUP="{{ wazuh_agent_group }}"
        state: present
    
    - name: Configure Wazuh Agent
      win_template:
        src: ossec.conf.j2
        dest: "C:\\Program Files (x86)\\ossec-agent\\ossec.conf"
      notify: restart wazuh-agent
    
    - name: Start Wazuh Agent service
      win_service:
        name: OssecSvc
        state: started
        start_mode: auto
    
    - name: Verify Wazuh Agent service
      win_service_info:
        name: OssecSvc
      register: agent_service
    
    - name: Display agent status
      debug:
        msg: "Wazuh Agent service status: {{ agent_service.state }}"

  handlers:
    - name: restart wazuh-agent
      win_service:
        name: OssecSvc
        state: restarted
```

### Linux Agent Deployment
```yaml
---
- name: Deploy Wazuh Agent on Linux
  hosts: linux
  become: yes
  vars:
    wazuh_manager_ip: "wazuh-server.example.com"
    wazuh_agent_name: "{{ inventory_hostname }}"
    wazuh_agent_group: "linux"
  
  tasks:
    - name: Add Wazuh repository GPG key
      apt_key:
        url: "https://packages.wazuh.com/key/GPG-KEY-WAZUH"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Wazuh repository
      apt_repository:
        repo: "deb https://packages.wazuh.com/4.x/apt/ stable main"
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Add Wazuh repository (CentOS)
      yum_repository:
        name: wazuh
        description: Wazuh repository
        baseurl: "https://packages.wazuh.com/4.x/yum/"
        gpgkey: "https://packages.wazuh.com/key/GPG-KEY-WAZUH"
        gpgcheck: yes
        enabled: yes
      when: ansible_os_family == "RedHat"
    
    - name: Install Wazuh Agent
      package:
        name: wazuh-agent
        state: present
    
    - name: Configure Wazuh Agent
      template:
        src: ossec.conf.j2
        dest: /var/ossec/etc/ossec.conf
        owner: root
        group: ossec
        mode: '0660'
      notify: restart wazuh-agent
    
    - name: Add Wazuh Manager
      shell: >
        echo "{{ wazuh_manager_ip }}" > /var/ossec/etc/client.keys
      args:
        creates: /var/ossec/etc/client.keys
    
    - name: Start and enable Wazuh Agent
      service:
        name: wazuh-agent
        state: started
        enabled: yes
    
    - name: Verify Wazuh Agent service
      service:
        name: wazuh-agent
      register: agent_service
    
    - name: Display agent status
      debug:
        msg: "Wazuh Agent service status: {{ agent_service.state }}"

  handlers:
    - name: restart wazuh-agent
      service:
        name: wazuh-agent
        state: restarted
```

## Configuration Templates

### Elasticsearch Configuration
```yaml
# templates/elasticsearch.yml.j2
cluster.name: wazuh
node.name: {{ inventory_hostname }}
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch
network.host: 0.0.0.0
http.port: 9200
discovery.type: single-node
xpack.security.enabled: false
xpack.monitoring.collection.enabled: false
```

### Kibana Configuration
```yaml
# templates/kibana.yml.j2
server.port: 5601
server.host: "0.0.0.0"
elasticsearch.hosts: ["http://localhost:9200"]
logging.dest: /var/log/kibana/kibana.log
logging.silent: false
logging.quiet: false
logging.verbose: false
```

### Wazuh Manager Configuration
```xml
<!-- templates/ossec.conf.j2 -->
<ossec_config>
  <global>
    <jsonout_output>yes</jsonout_output>
    <alerts_log>yes</alerts_log>
    <logall>no</logall>
    <logall_json>no</logall_json>
    <email_notification>no</email_notification>
    <smtp_server>smtp.example.com</smtp_server>
    <email_from>wazuh@example.com</email_from>
    <email_to>admin@example.com</email_to>
    <email_maxperhour>12</email_maxperhour>
    <email_log_source>alerts.log</email_log_source>
    <white_list>127.0.0.1</white_list>
    <white_list>^localhost.localdomain$</white_list>
    <white_list>^{{ inventory_hostname }}$</white_list>
  </global>

  <alerts>
    <log_alert_level>3</log_alert_level>
    <email_alert_level>12</email_alert_level>
  </alerts>

  <remote>
    <connection>secure</connection>
    <port>1514</port>
    <protocol>tcp</protocol>
  </remote>

  <client>
    <server>
      <address>{{ wazuh_manager_ip | default('0.0.0.0') }}</address>
      <port>1514</port>
      <protocol>tcp</protocol>
    </server>
    <config>
      <client_buffer>
        <disabled>no</disabled>
        <buffer>20</buffer>
        <events_per_second>500</events_per_second>
      </client_buffer>
    </config>
    <notify_time>10</notify_time>
    <time_reconnect>60</time_reconnect>
    <auto_restart>yes</auto_restart>
    <crypto_method>aes</crypto_method>
  </client>

  <rule_dir>rules</rule_dir>

  <syscheck>
    <disabled>no</disabled>
    <frequency>3600</frequency>
    <scan_on_start>yes</scan_on_start>
    <skip_nfs>yes</skip_nfs>
    <skip_dev>yes</skip_dev>
    <skip_proc>yes</skip_proc>
    <skip_sys>yes</skip_sys>
    
    <directories check_all="yes" realtime="yes">/etc,/usr/bin,/usr/sbin</directories>
    <directories check_all="yes" realtime="yes">/bin,/sbin,/boot</directories>
    
    <ignore>/etc/mtab</ignore>
    <ignore>/etc/mnttab</ignore>
    <ignore>/etc/hosts.deny</ignore>
    <ignore>/etc/mail/statistics</ignore>
    <ignore>/etc/random-seed</ignore>
    <ignore>/etc/adjtime</ignore>
    <ignore>/etc/httpd/logs</ignore>
    <ignore>/etc/utmpx</ignore>
    <ignore>/etc/wtmpx</ignore>
    <ignore>/etc/cups/certs</ignore>
    <ignore>/etc/dumpdates</ignore>
    <ignore>/etc/svc/volatile</ignore>
  </syscheck>

  <rootcheck>
    <disabled>no</disabled>
    <check_files>yes</check_files>
    <check_trojans>yes</check_trojans>
    <check_dev>yes</check_dev>
    <check_sys>yes</check_sys>
    <check_pids>yes</check_pids>
    <check_ports>yes</check_ports>
    <check_if>yes</check_if>
  </rootcheck>

  <localfile>
    <log_format>syslog</log_format>
    <location>/var/log/messages</location>
    <location>/var/log/secure</location>
    <location>/var/log/maillog</location>
  </localfile>

  <localfile>
    <log_format>apache</log_format>
    <location>/var/log/apache2/access.log</location>
    <location>/var/log/apache2/error.log</location>
  </localfile>

  <command>
    <name>full_audit</name>
    <executable>full_audit.sh</executable>
    <output>full_audit</output>
    <log_format>full_command</log_format>
  </command>
</ossec_config>
```

## Agent Registration and Management

### Auto-Registration Script
```bash
#!/bin/bash
# scripts/register_agents.sh

WAZUH_MANAGER=$1
AGENT_GROUP=$2

if [ -z "$WAZUH_MANAGER" ] || [ -z "$AGENT_GROUP" ]; then
    echo "Usage: $0 <wazuh_manager_ip> <agent_group>"
    exit 1
fi

echo "Registering agents with Wazuh Manager: $WAZUH_MANAGER"
echo "Agent group: $AGENT_GROUP"

# Get agent list from inventory
AGENTS=$(ansible-inventory -i inventory/hosts.ini --list | jq -r ".${AGENT_GROUP}[]")

for agent in $AGENTS; do
    echo "Registering agent: $agent"
    
    # Generate agent key
    AGENT_KEY=$(openssl rand -hex 32)
    
    # Add agent to Wazuh Manager
    curl -u wazuh:wazuh_password -k -X POST "https://$WAZUH_MANAGER:55000/agents" \
         -H "Content-Type: application/json" \
         -d "{
           \"name\": \"$agent\",
           \"ip\": \"$agent\",
           \"key\": \"$AGENT_KEY\"
         }"
    
    echo "Agent $agent registered with key: $AGENT_KEY"
done
```

### Agent Status Monitoring
```yaml
---
- name: Monitor Wazuh Agent Status
  hosts: wazuh_servers
  vars:
    wazuh_api_user: "wazuh"
    wazuh_api_password: "{{ vault_wazuh_api_password }}"
  
  tasks:
    - name: Get agent list
      uri:
        url: "https://localhost:55000/agents"
        method: GET
        user: "{{ wazuh_api_user }}"
        password: "{{ wazuh_api_password }}"
        validate_certs: no
      register: agent_list
    
    - name: Display agent status
      debug:
        msg: "Agent {{ item.name }} ({{ item.ip }}): {{ item.status }}"
      loop: "{{ agent_list.json.data.affected_items }}"
      when: item.status is defined
    
    - name: Check for disconnected agents
      debug:
        msg: "ALERT: Agent {{ item.name }} is disconnected"
      loop: "{{ agent_list.json.data.affected_items }}"
      when: item.status == "disconnected"
```

## Validation and Testing

### Wazuh Server Validation
```yaml
---
- name: Validate Wazuh Server Installation
  hosts: wazuh_servers
  
  tasks:
    - name: Check Wazuh Manager service
      service:
        name: wazuh-manager
      register: wazuh_manager_service
    
    - name: Check Wazuh API service
      service:
        name: wazuh-api
      register: wazuh_api_service
    
    - name: Check Elasticsearch
      uri:
        url: "http://localhost:9200/_cluster/health"
        method: GET
        status_code: 200
      register: es_health
    
    - name: Check Kibana
      uri:
        url: "http://localhost:5601/api/status"
        method: GET
        status_code: 200
      register: kibana_health
    
    - name: Check Wazuh API
      uri:
        url: "https://localhost:55000"
        method: GET
        user: "{{ wazuh_api_user }}"
        password: "{{ wazuh_api_password }}"
        validate_certs: no
        status_code: 200
      register: wazuh_api_health
    
    - name: Display validation results
      debug:
        msg:
          - "Wazuh Manager: {{ 'RUNNING' if wazuh_manager_service.state == 'running' else 'STOPPED' }}"
          - "Wazuh API: {{ 'RUNNING' if wazuh_api_service.state == 'running' else 'STOPPED' }}"
          - "Elasticsearch: {{ 'UP' if es_health.status == 200 else 'DOWN' }}"
          - "Kibana: {{ 'UP' if kibana_health.status == 200 else 'DOWN' }}"
          - "Wazuh API: {{ 'UP' if wazuh_api_health.status == 200 else 'DOWN' }}"
```

### Wazuh Agent Validation
```yaml
---
- name: Validate Wazuh Agent Installation
  hosts: all
  
  tasks:
    - name: Check Wazuh agent service (Linux)
      service:
        name: wazuh-agent
      register: agent_service
      when: ansible_os_family in ["Debian", "RedHat"]
    
    - name: Check Wazuh agent service (Windows)
      win_service_info:
        name: OssecSvc
      register: agent_service
      when: ansible_os_family == "Windows"
    
    - name: Test agent connectivity
      shell: >
        /var/ossec/bin/agent-control -i
      register: agent_info
      when: ansible_os_family in ["Debian", "RedHat"]
    
    - name: Test agent connectivity (Windows)
      win_shell: >
        & "C:\Program Files (x86)\ossec-agent\agent-control.exe" -i
      register: agent_info
      when: ansible_os_family == "Windows"
    
    - name: Display agent status
      debug:
        msg:
          - "Wazuh Agent: {{ 'RUNNING' if agent_service.state == 'running' else 'STOPPED' }}"
          - "Agent Info: {{ agent_info.stdout_lines }}"
```

## Troubleshooting

### Common Issues

#### 1. Agent Connection Issues
```bash
# Check agent status
/var/ossec/bin/agent-control -l

# Test connectivity to manager
telnet wazuh-manager 1514

# Check agent logs
tail -f /var/ossec/logs/ossec.log
```

#### 2. Manager Issues
```bash
# Check manager service
systemctl status wazuh-manager

# Check manager logs
tail -f /var/ossec/logs/ossec.log

# Test API
curl -u wazuh:wazuh_password -k https://localhost:55000
```

#### 3. Elasticsearch Issues
```bash
# Check cluster health
curl -X GET "localhost:9200/_cluster/health?pretty"

# Check logs
tail -f /var/log/elasticsearch/elasticsearch.log

# Check memory usage
systemctl status elasticsearch
```

## Validation Checklist

### Server Installation
- [ ] Elasticsearch installed and running
- [ ] Kibana installed and accessible
- [ ] Wazuh Manager installed and running
- [ ] Wazuh API installed and accessible
- [ ] Wazuh Kibana plugin installed
- [ ] Firewall rules configured
- [ ] Services started and enabled

### Agent Installation
- [ ] Agent package installed
- [ ] Configuration file created
- [ ] Service started and enabled
- [ ] Communication with manager working
- [ ] Logs being collected
- [ ] Rules being applied

### Integration
- [ ] Agents registered with manager
- [ ] Data flowing to Elasticsearch
- [ ] Kibana dashboards populated
- [ ] Alerts and notifications working
- [ ] Security rules active

## Next Steps

After Wazuh deployment:
1. Configure security rules and policies
2. Set up alerting and notifications
3. Create custom Kibana dashboards
4. Integrate with GLPI for ticketing
5. Execute full orchestration with [Orchestration](10-orchestration.md)
