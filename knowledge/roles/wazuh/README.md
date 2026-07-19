# Wazuh Role

This role manages the deployment and configuration of Wazuh security monitoring solution, including the Wazuh Manager, API, and agents.

## Features

- Wazuh Manager installation and configuration
- Wazuh API setup and user management
- Elasticsearch and Kibana integration
- Wazuh agent deployment on Windows and Linux systems
- Security rules and policies configuration
- Automated agent registration
- Monitoring and alerting setup

## Requirements

- Ansible 2.9+
- Python 3.6+
- Appropriate system privileges
- Network connectivity to target systems
- Sufficient system resources (8GB+ RAM recommended for server)

## Role Variables

### Server Variables
```yaml
wazuh_version: "4.3.0"
wazuh_manager_port: 1514
wazuh_api_port: 55000
wazuh_api_user: "wazuh"
wazuh_api_password: "{{ vault_wazuh_api_password }}"
elasticsearch_version: "7.10.2"
kibana_version: "7.10.2"
```

### Agent Variables
```yaml
wazuh_agent_name: "{{ inventory_hostname }}"
wazuh_agent_group: "{{ ansible_os_family | lower }}"
wazuh_manager_ip: "wazuh-server.example.com"
```

## Dependencies

- geerlingguy.elasticsearch
- geerlingguy.kibana
- geerlingguy.java

## Example Playbook

```yaml
---
- hosts: wazuh_servers
  roles:
    - wazuh
  vars:
    wazuh_install_server: true

- hosts: wazuh_agents
  roles:
    - wazuh
  vars:
    wazuh_install_agent: true
```

## License

MIT

## Author Information

Ansible Automation Lab Team
