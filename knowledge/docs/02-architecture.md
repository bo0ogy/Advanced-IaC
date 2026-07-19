# System Architecture

## High-Level Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Control Node  │    │   Windows Host  │    │   Linux Host    │
│                 │    │                 │    │                 │
│   Ansible Core  │────│   WinRM Service │────│   SSH Service   │
│   Playbooks     │    │   GLPI Agent    │    │   GLPI Agent    │
│   Roles         │    │   Wazuh Agent   │    │   Wazuh Agent   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │   Central Server│
                    │                 │
                    │   GLPI Server   │
                    │   Wazuh Server  │
                    │   Database      │
                    └─────────────────┘
```

## Components

### Control Node
- **Ansible Engine**: Core automation framework
- **Inventory Management**: Dynamic and static host discovery
- **Playbook Repository**: Orchestration workflows
- **Role Library**: Reusable automation components

### Target Systems
- **Windows Hosts**: WinRM-enabled Windows systems
- **Linux Hosts**: SSH-accessible Linux systems
- **Agents**: GLPI and Wazuh monitoring agents

### Central Services
- **GLPI Server**: IT asset management and ticketing
- **Wazuh Server**: Security monitoring and SIEM
- **Database Backend**: PostgreSQL/MySQL for data persistence

## Data Flow

1. **Discovery Phase**: Network scanning identifies target systems
2. **Configuration Phase**: WinRM/SSH access is established
3. **Deployment Phase**: Agents and services are installed
4. **Monitoring Phase**: Data collection and alerting begins
5. **Management Phase**: Ongoing maintenance and updates

## Security Considerations

- Encrypted communications (HTTPS/TLS)
- Credential management with Ansible Vault
- Principle of least privilege
- Audit logging and change tracking

## Scalability

- Horizontal scaling of monitoring servers
- Load balancing for high availability
- Modular role-based architecture
- Dynamic inventory for cloud environments
