# GLPI Role

This role manages the deployment and configuration of GLPI (Gestionnaire Libre de Parc Informatique) IT Asset Management system.

## Features

- GLPI server installation and configuration
- GLPI agent deployment on Windows and Linux systems
- Database setup and configuration
- Web server configuration (Apache/Nginx)
- SSL/TLS configuration
- Automated inventory collection
- Service management and monitoring

## Requirements

- Ansible 2.9+
- Python 3.6+
- Appropriate system privileges
- Network connectivity to target systems

## Role Variables

### Server Variables
```yaml
glpi_version: "10.0.0"
glpi_path: "/var/www/glpi"
glpi_url: "https://glpi.example.com"
glpi_db_name: "glpi"
glpi_db_user: "glpi"
glpi_db_password: "{{ vault_glpi_db_password }}"
glpi_admin_password: "{{ vault_glpi_admin_password }}"
```

### Agent Variables
```yaml
glpi_agent_version: "1.5.2"
glpi_server_url: "https://glpi.example.com"
glpi_agent_tag: "{{ inventory_hostname }}"
```

## Dependencies

- geerlingguy.apache
- geerlingguy.mysql
- geerlingguy.php

## Example Playbook

```yaml
---
- hosts: glpi_servers
  roles:
    - glpi
  vars:
    glpi_install_server: true

- hosts: glpi_agents
  roles:
    - glpi
  vars:
    glpi_install_agent: true
```

## License

MIT

## Author Information

Ansible Automation Lab Team
