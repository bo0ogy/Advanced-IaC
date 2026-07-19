# Orchestration

## Overview

Orchestration brings together all the components of the Ansible automation lab into a cohesive, automated workflow. This guide covers the complete deployment pipeline from network discovery to final validation.

## Orchestration Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Discovery     │───▶│   Setup         │───▶│   Deployment    │
│                 │    │                 │    │                 │
│   Network Scan  │    │   WinRM/SSH     │    │   GLPI/Wazuh    │
│   Inventory     │    │   Connectivity  │    │   Agents        │
│   Validation    │    │   Tests         │    │   Services      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
                    ┌─────────────────┐    ┌─────────────────┐
                    │   Monitoring    │◄───│   Validation    │
                    │                 │    │                 │
                    │   Health Checks │    │   End-to-End    │
                    │   Alerts        │    │   Tests         │
                    │   Reporting     │    │   Documentation │
                    └─────────────────┘    └─────────────────┘
```

## Master Orchestration Playbook

### site.yml
```yaml
---
# Ansible Automation Lab - Master Orchestration Playbook
# This playbook orchestrates the complete deployment pipeline

- name: Phase 1 - Network Discovery
  import_playbook: playbooks/discovery.yml
  tags: ['discovery', 'phase1']
  vars:
    discovery_enabled: "{{ enable_discovery | default(true) }}"

- name: Phase 2 - Infrastructure Setup
  import_playbook: playbooks/winrm_setup.yml
  tags: ['setup', 'phase2']
  vars:
    winrm_setup_enabled: "{{ enable_winrm_setup | default(true) }}"
  when: groups['windows'] is defined

- name: Phase 3 - Connectivity Validation
  import_playbook: playbooks/connectivity_test.yml
  tags: ['validation', 'phase3']
  vars:
    connectivity_test_enabled: "{{ enable_connectivity_test | default(true) }}"

- name: Phase 4 - GLPI Deployment
  import_playbook: playbooks/glpi.yml
  tags: ['glpi', 'deployment', 'phase4']
  vars:
    glpi_deployment_enabled: "{{ enable_glpi | default(true) }}"

- name: Phase 5 - Wazuh Deployment
  import_playbook: playbooks/wazuh.yml
  tags: ['wazuh', 'deployment', 'phase5']
  vars:
    wazuh_deployment_enabled: "{{ enable_wazuh | default(true) }}"

- name: Phase 6 - Final Validation
  import_playbook: playbooks/validation.yml
  tags: ['validation', 'phase6', 'always']
  vars:
    final_validation_enabled: "{{ enable_final_validation | default(true) }}"

- name: Phase 7 - Documentation Generation
  import_playbook: playbooks/documentation.yml
  tags: ['documentation', 'phase7']
  vars:
    documentation_enabled: "{{ enable_documentation | default(true) }}"
```

## Phase-Based Execution

### Phase 1: Network Discovery
```yaml
# playbooks/discovery.yml
---
- name: Network Discovery Phase
  hosts: localhost
  gather_facts: no
  vars:
    network_ranges:
      - "192.168.1.0/24"
      - "10.0.0.0/24"
    discovery_timeout: 300
    output_file: "inventory/discovered_hosts.json"
  
  tasks:
    - name: Start discovery phase
      debug:
        msg: "Starting Phase 1: Network Discovery"
    
    - name: Create discovery timestamp
      set_fact:
        discovery_timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Run network discovery for each range
      include_tasks: tasks/discover_network_range.yml
      loop: "{{ network_ranges }}"
      loop_control:
        loop_var: network_range
    
    - name: Consolidate discovery results
      set_fact:
        all_discovered_hosts: "{{ discovered_hosts | default([]) + network_range_results | default([]) }}"
    
    - name: Save discovery results to file
      copy:
        content: "{{ all_discovered_hosts | to_nice_json }}"
        dest: "{{ output_file }}"
    
    - name: Update dynamic inventory
      copy:
        content: "{{ all_discovered_hosts | to_nice_json }}"
        dest: "inventory/dynamic_inventory.json"
    
    - name: Display discovery summary
      debug:
        msg:
          - "Discovery completed in {{ ansible_date_time.epoch | int - discovery_timestamp | int }} seconds"
          - "Total hosts discovered: {{ all_discovered_hosts | length }}"
          - "Results saved to: {{ output_file }}"
    
    - name: Validate discovery results
      assert:
        that:
          - all_discovered_hosts | length > 0
          - output_file is file
        fail_msg: "Network discovery failed or found no hosts"
        success_msg: "Network discovery completed successfully"
```

### Phase 2: Infrastructure Setup
```yaml
# playbooks/winrm_setup.yml
---
- name: Infrastructure Setup Phase
  hosts: windows
  gather_facts: no
  vars:
    winrm_setup_timeout: 600
    certificate_validity_days: 365
  
  tasks:
    - name: Start infrastructure setup phase
      debug:
        msg: "Starting Phase 2: Infrastructure Setup"
    
    - name: Create setup timestamp
      set_fact:
        setup_timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Verify Windows hosts are reachable
      wait_for:
        port: 5985
        host: "{{ inventory_hostname }}"
        timeout: 60
      delegate_to: localhost
    
    - name: Configure WinRM on Windows hosts
      include_tasks: tasks/configure_winrm.yml
      vars:
        cert_subject: "CN={{ inventory_hostname }}"
        cert_validity: "{{ certificate_validity_days }}"
    
    - name: Test WinRM connectivity
      win_ping:
      register: winrm_test
      retries: 3
      delay: 10
      until: winrm_test is succeeded
    
    - name: Verify WinRM configuration
      assert:
        that:
          - winrm_test is succeeded
        fail_msg: "WinRM configuration failed on {{ inventory_hostname }}"
        success_msg: "WinRM configuration successful on {{ inventory_hostname }}"
    
    - name: Update inventory with WinRM configuration
      add_host:
        name: "{{ inventory_hostname }}"
        groups: windows_configured
        ansible_connection: winrm
        ansible_winrm_transport: ntlm
        ansible_winrm_server_cert_validation: ignore
        ansible_port: 5986
    
    - name: Display setup summary
      debug:
        msg:
          - "Infrastructure setup completed in {{ ansible_date_time.epoch | int - setup_timestamp | int }} seconds"
          - "Windows hosts configured: {{ groups['windows_configured'] | length }}"
```

### Phase 3: Connectivity Validation
```yaml
# playbooks/connectivity_test.yml
---
- name: Connectivity Validation Phase
  hosts: all
  gather_facts: no
  vars:
    connectivity_timeout: 30
    test_parallelism: 10
  
  tasks:
    - name: Start connectivity validation phase
      debug:
        msg: "Starting Phase 3: Connectivity Validation"
    
    - name: Create validation timestamp
      set_fact:
        validation_timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Test basic connectivity
      ping:
        data: "connectivity-test-{{ inventory_hostname }}"
      timeout: "{{ connectivity_timeout }}"
      register: basic_connectivity
      ignore_errors: yes
    
    - name: Gather system facts
      setup:
        gather_subset:
          - network
          - hardware
        timeout: "{{ connectivity_timeout }}"
      register: facts_gathering
      ignore_errors: yes
    
    - name: Platform-specific tests
      include_tasks: "tasks/connectivity_tests_{{ ansible_os_family | lower }}.yml"
      when: basic_connectivity is succeeded
    
    - name: Record connectivity results
      set_fact:
        connectivity_results:
          host: "{{ inventory_hostname }}"
          platform: "{{ ansible_os_family | default('Unknown') }}"
          basic_ping: "{{ 'PASS' if basic_connectivity is succeeded else 'FAIL' }}"
          facts_gathering: "{{ 'PASS' if facts_gathering is succeeded else 'FAIL' }}"
          platform_tests: "{{ platform_test_result | default('SKIP') }}"
          timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Update connectivity dashboard
      uri:
        url: "http://monitoring-server/api/connectivity"
        method: POST
        body_format: json
        body: "{{ connectivity_results }}"
      delegate_to: localhost
      ignore_errors: yes
    
    - name: Generate connectivity report
      template:
        src: templates/connectivity_report.j2
        dest: "reports/connectivity_{{ inventory_hostname }}.html"
      delegate_to: localhost
    
    - name: Display connectivity status
      debug:
        msg: "{{ inventory_hostname }}: {{ connectivity_results.basic_ping }} ({{ connectivity_results.platform_tests }})"
```

### Phase 4: GLPI Deployment
```yaml
# playbooks/glpi.yml
---
- name: GLPI Deployment Phase
  hosts: glpi_servers:all
  gather_facts: no
  vars:
    glpi_deployment_timeout: 1800
    agent_deployment_parallelism: 20
  
  tasks:
    - name: Start GLPI deployment phase
      debug:
        msg: "Starting Phase 4: GLPI Deployment"
    
    - name: Create deployment timestamp
      set_fact:
        glpi_deployment_timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Deploy GLPI server
      include_tasks: tasks/deploy_glpi_server.yml
      when: "'glpi_servers' in group_names"
      vars:
        glpi_version: "{{ glpi_server_version | default('10.0.0') }}"
    
    - name: Deploy GLPI agents
      include_tasks: tasks/deploy_glpi_agent.yml
      when: "'glpi_servers' not in group_names"
      vars:
        glpi_server_url: "{{ groups['glpi_servers'][0] }}"
        agent_tag: "{{ inventory_hostname }}"
    
    - name: Validate GLPI deployment
      include_tasks: tasks/validate_glpi_deployment.yml
      when: "'glpi_servers' in group_names"
    
    - name: Validate GLPI agents
      include_tasks: tasks/validate_glpi_agent.yml
      when: "'glpi_servers' not in group_names"
    
    - name: Generate GLPI deployment report
      template:
        src: templates/glpi_deployment_report.j2
        dest: "reports/glpi_deployment_{{ inventory_hostname }}.html"
      delegate_to: localhost
    
    - name: Display GLPI deployment summary
      debug:
        msg:
          - "GLPI deployment completed in {{ ansible_date_time.epoch | int - glpi_deployment_timestamp | int }} seconds"
          - "Server: {{ 'DEPLOYED' if glpi_server_result is succeeded else 'FAILED' }}"
          - "Agent: {{ 'DEPLOYED' if glpi_agent_result is succeeded else 'FAILED' }}"
```

### Phase 5: Wazuh Deployment
```yaml
# playbooks/wazuh.yml
---
- name: Wazuh Deployment Phase
  hosts: wazuh_servers:all
  gather_facts: no
  vars:
    wazuh_deployment_timeout: 2400
    agent_registration_parallelism: 15
  
  tasks:
    - name: Start Wazuh deployment phase
      debug:
        msg: "Starting Phase 5: Wazuh Deployment"
    
    - name: Create deployment timestamp
      set_fact:
        wazuh_deployment_timestamp: "{{ ansible_date_time.epoch }}"
    
    - name: Deploy Wazuh server
      include_tasks: tasks/deploy_wazuh_server.yml
      when: "'wazuh_servers' in group_names"
      vars:
        wazuh_version: "{{ wazuh_server_version | default('4.3.0') }}"
        elasticsearch_version: "{{ elasticsearch_version | default('7.10.2') }}"
    
    - name: Wait for Wazuh server to be ready
      uri:
        url: "https://{{ groups['wazuh_servers'][0] }}:55000"
        method: GET
        status_code: 200
        validate_certs: no
      delegate_to: localhost
      retries: 30
      delay: 10
    
    - name: Deploy Wazuh agents
      include_tasks: tasks/deploy_wazuh_agent.yml
      when: "'wazuh_servers' not in group_names"
      vars:
        wazuh_manager_ip: "{{ groups['wazuh_servers'][0] }}"
        agent_group: "{{ ansible_os_family | lower }}"
    
    - name: Register agents with manager
      include_tasks: tasks/register_wazuh_agents.yml
      when: "'wazuh_servers' in group_names"
    
    - name: Validate Wazuh deployment
      include_tasks: tasks/validate_wazuh_deployment.yml
      when: "'wazuh_servers' in group_names"
    
    - name: Validate Wazuh agents
      include_tasks: tasks/validate_wazuh_agent.yml
      when: "'wazuh_servers' not in group_names"
    
    - name: Generate Wazuh deployment report
      template:
        src: templates/wazuh_deployment_report.j2
        dest: "reports/wazuh_deployment_{{ inventory_hostname }}.html"
      delegate_to: localhost
    
    - name: Display Wazuh deployment summary
      debug:
        msg:
          - "Wazuh deployment completed in {{ ansible_date_time.epoch | int - wazuh_deployment_timestamp | int }} seconds"
          - "Server: {{ 'DEPLOYED' if wazuh_server_result is succeeded else 'FAILED' }}"
          - "Agent: {{ 'DEPLOYED' if wazuh_agent_result is succeeded else 'FAILED' }}"
```

## Execution Strategies

### Full Deployment
```bash
# Execute complete orchestration
ansible-playbook site.yml -i inventory/hosts.ini

# Execute with specific variables
ansible-playbook site.yml -i inventory/hosts.ini \
  -e "enable_discovery=true enable_glpi=true enable_wazuh=true"

# Execute with tags
ansible-playbook site.yml -i inventory/hosts.ini --tags "deployment"
```

### Phase-Based Execution
```bash
# Execute specific phases
ansible-playbook site.yml -i inventory/hosts.ini --tags "phase1,phase2"
ansible-playbook site.yml -i inventory/hosts.ini --tags "phase3,phase4"
ansible-playbook site.yml -i inventory/hosts.ini --tags "phase5,phase6"
```

### Component-Specific Execution
```bash
# Execute only GLPI deployment
ansible-playbook site.yml -i inventory/hosts.ini --tags "glpi"

# Execute only Wazuh deployment
ansible-playbook site.yml -i inventory/hosts.ini --tags "wazuh"

# Execute only validation
ansible-playbook site.yml -i inventory/hosts.ini --tags "validation"
```

## Error Handling and Recovery

### Error Handling Strategy
```yaml
# playbooks/error_handling.yml
---
- name: Error Handling and Recovery
  hosts: localhost
  gather_facts: no
  vars:
    error_log_file: "logs/orchestration_errors.log"
    recovery_attempts: 3
    recovery_delay: 30
  
  tasks:
    - name: Check for failed hosts
      set_fact:
        failed_hosts: "{{ hostvars | dict2items | selectattr('value.ansible_failed_result', 'defined') | list }}"
    
    - name: Log errors
      copy:
        content: |
          ERROR LOG - {{ ansible_date_time.iso8601 }}
          Failed hosts: {{ failed_hosts | length }}
          {% for host in failed_hosts %}
          Host: {{ host.key }}
          Error: {{ host.value.ansible_failed_result.msg | default('Unknown error') }}
          Task: {{ host.value.ansible_failed_result.task_name | default('Unknown task') }}
          {% endfor %}
        dest: "{{ error_log_file }}"
      when: failed_hosts | length > 0
    
    - name: Attempt recovery for failed hosts
      include_tasks: tasks/recover_failed_host.yml
      loop: "{{ failed_hosts }}"
      loop_control:
        loop_var: failed_host
      when: failed_hosts | length > 0
    
    - name: Generate error recovery report
      template:
        src: templates/error_recovery_report.j2
        dest: "reports/error_recovery_{{ ansible_date_time.epoch }}.html"
      when: failed_hosts | length > 0
```

### Rollback Procedures
```yaml
# playbooks/rollback.yml
---
- name: Rollback Deployment
  hosts: all
  gather_facts: no
  vars:
    rollback_reason: "{{ reason | default('Manual rollback') }}"
    backup_timestamp: "{{ backup_timestamp | default('latest') }}"
  
  tasks:
    - name: Start rollback procedure
      debug:
        msg: "Starting rollback: {{ rollback_reason }}"
    
    - name: Stop services
      include_tasks: tasks/stop_services.yml
    
    - name: Restore from backup
      include_tasks: tasks/restore_backup.yml
      vars:
        backup_file: "{{ backup_dir }}/{{ inventory_hostname }}_{{ backup_timestamp }}.tar"
    
    - name: Verify rollback
      include_tasks: tasks/verify_rollback.yml
    
    - name: Generate rollback report
      template:
        src: templates/rollback_report.j2
        dest: "reports/rollback_{{ ansible_date_time.epoch }}.html"
```

## Monitoring and Reporting

### Real-time Monitoring
```yaml
# playbooks/monitoring.yml
---
- name: Real-time Deployment Monitoring
  hosts: localhost
  gather_facts: no
  vars:
    monitoring_interval: 60
    dashboard_url: "http://monitoring-server/dashboard"
  
  tasks:
    - name: Start monitoring
      uri:
        url: "{{ dashboard_url }}/api/start"
        method: POST
        body_format: json
        body:
          playbook: "{{ ansible_playbook_python }}"
          start_time: "{{ ansible_date_time.epoch }}"
          hosts: "{{ groups['all'] }}"
    
    - name: Update deployment progress
      uri:
        url: "{{ dashboard_url }}/api/progress"
        method: POST
        body_format: json
        body:
          phase: "{{ current_phase | default('unknown') }}"
          completed_hosts: "{{ completed_hosts | default(0) }}"
          total_hosts: "{{ groups['all'] | length }}"
          timestamp: "{{ ansible_date_time.epoch }}"
      delegate_to: localhost
    
    - name: Generate real-time report
      template:
        src: templates/real_time_status.j2
        dest: "reports/real_time_status.html"
      delegate_to: localhost
```

### Final Reporting
```yaml
# playbooks/documentation.yml
---
- name: Final Documentation Generation
  hosts: localhost
  gather_facts: no
  vars:
    report_directory: "reports/final"
    report_timestamp: "{{ ansible_date_time.epoch }}"
  
  tasks:
    - name: Create report directory
      file:
        path: "{{ report_directory }}"
        state: directory
        mode: '0755'
    
    - name: Generate deployment summary
      template:
        src: templates/deployment_summary.j2
        dest: "{{ report_directory }}/deployment_summary_{{ report_timestamp }}.html"
    
    - name: Generate inventory report
      template:
        src: templates/inventory_report.j2
        dest: "{{ report_directory }}/inventory_report_{{ report_timestamp }}.html"
    
    - name: Generate service status report
      template:
        src: templates/service_status_report.j2
        dest: "{{ report_directory }}/service_status_{{ report_timestamp }}.html"
    
    - name: Generate configuration documentation
      template:
        src: templates/configuration_documentation.j2
        dest: "{{ report_directory }}/configuration_documentation_{{ report_timestamp }}.html"
    
    - name: Generate troubleshooting guide
      template:
        src: templates/troubleshooting_guide.j2
        dest: "{{ report_directory }}/troubleshooting_guide_{{ report_timestamp }}.html"
    
    - name: Create deployment archive
      archive:
        path:
          - "{{ report_directory }}"
          - "logs/"
          - "inventory/"
        dest: "deployment_archive_{{ report_timestamp }}.tar.gz"
        format: gz
    
    - name: Display final summary
      debug:
        msg:
          - "Ansible Automation Lab deployment completed!"
          - "Reports generated in: {{ report_directory }}"
          - "Deployment archive: deployment_archive_{{ report_timestamp }}.tar.gz"
          - "Next steps: Review reports and validate all services"
```

## Performance Optimization

### Parallel Execution
```yaml
# Optimized execution with parallelism
---
- name: Optimized Deployment
  hosts: all
  strategy: free
  serial: "{{ serial_hosts | default(20) }}"
  max_fail_percentage: "{{ max_fail_percent | default(10) }}"
  
  tasks:
    - name: Execute with optimized parallelism
      include_tasks: tasks/optimized_deployment.yml
```

### Resource Management
```bash
# Resource monitoring during deployment
#!/bin/bash
# scripts/monitor_resources.sh

LOG_FILE="logs/resource_usage.log"
DATE=$(date '+%Y-%m-%d %H:%M:%S')

# Monitor CPU and memory
echo "[$DATE] Resource Usage:" >> $LOG_FILE
top -b -n 1 | head -5 >> $LOG_FILE

# Monitor disk space
df -h | grep -E "(Filesystem|/dev/)" >> $LOG_FILE

# Monitor network connections
netstat -an | grep -E "(ESTABLISHED|LISTEN)" | wc -l >> $LOG_FILE

echo "---" >> $LOG_FILE
```

## Validation Checklist

### Phase Validation
- [ ] Phase 1: Network discovery completed successfully
- [ ] Phase 2: Infrastructure setup completed
- [ ] Phase 3: Connectivity validation passed
- [ ] Phase 4: GLPI deployment successful
- [ ] Phase 5: Wazuh deployment successful
- [ ] Phase 6: Final validation completed
- [ ] Phase 7: Documentation generated

### System Validation
- [ ] All services running and accessible
- [ ] Agents communicating with servers
- [ ] Data collection working
- [ ] Alerts and notifications configured
- [ ] Backup procedures implemented
- [ ] Monitoring dashboards populated

### Documentation Validation
- [ ] Deployment reports generated
- [ ] Configuration documented
- [ ] Troubleshooting guides created
- [ ] User guides prepared
- [ ] Archive files created

## Next Steps

After successful orchestration:
1. Review all generated reports
2. Validate system functionality
3. Set up monitoring and alerting
4. Train administrators
5. Schedule regular maintenance
6. Plan for scalability and growth
