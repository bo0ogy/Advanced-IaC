# GLPI Deployment

## Overview

GLPI (Gestionnaire Libre de Parc Informatique) is an open-source IT Asset Management and Service Management system. This guide covers automated deployment of GLPI server and agents.

## GLPI Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   GLPI Server   │◄───│   GLPI Agents   │◄───│   End Devices   │
│                 │    │                 │    │                 │
│   Web Interface │    │   Inventory     │    │   Windows/Linux │
│   API           │    │   Monitoring    │    │   Network       │
│   Database      │    │   Reporting     │    │   Applications  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │
                                ▼
                    ┌─────────────────┐
                    │   Database      │
                    │                 │
                    │   MySQL/PostgreSQL│
                    │   Backup/Restore │
                    └─────────────────┘
```

## Prerequisites

### Server Requirements
- **OS**: Ubuntu 20.04+ or CentOS 8+
- **CPU**: 2 cores minimum, 4 cores recommended
- **Memory**: 4GB RAM minimum, 8GB recommended
- **Storage**: 50GB+ SSD storage
- **Network**: Ports 80, 443 accessible

### Software Requirements
- Apache/Nginx web server
- PHP 7.4+ with required extensions
- MySQL 5.7+ or PostgreSQL 10+
- Composer (PHP dependency manager)

## GLPI Server Deployment

### glpi.yml Playbook
```yaml
---
- name: Deploy GLPI Server
  hosts: glpi_servers
  become: yes
  vars:
    glpi_version: "10.0.0"
    glpi_path: "/var/www/glpi"
    glpi_url: "https://glpi.example.com"
    glpi_db_name: "glpi"
    glpi_db_user: "glpi"
    glpi_db_password: "{{ vault_glpi_db_password }}"
    glpi_admin_password: "{{ vault_glpi_admin_password }}"
    
  tasks:
    - name: Install required packages
      package:
        name:
          - apache2
          - php
          - php-mysql
          - php-gd
          - php-intl
          - php-ldap
          - php-apcu
          - php-xmlrpc
          - php-cas
          - php-imap
          - php-zip
          - php-bz2
          - php-cli
          - php-curl
          - mysql-server
          - wget
          - unzip
        state: present
      when: ansible_os_family == "Debian"
    
    - name: Install required packages (CentOS)
      package:
        name:
          - httpd
          - php
          - php-mysqlnd
          - php-gd
          - php-intl
          - php-ldap
          - php-pecl-apcu
          - php-xmlrpc
          - php-cas
          - php-imap
          - php-zip
          - php-bzip2
          - php-cli
          - php-curl
          - mariadb-server
          - wget
          - unzip
        state: present
      when: ansible_os_family == "RedHat"
    
    - name: Configure Apache
      template:
        src: glpi-apache.conf.j2
        dest: "/etc/apache2/sites-available/glpi.conf"
      when: ansible_os_family == "Debian"
      notify: restart apache
    
    - name: Enable Apache modules
      apache2_module:
        name: "{{ item }}"
        state: present
      loop:
        - rewrite
        - headers
        - ssl
      when: ansible_os_family == "Debian"
    
    - name: Create GLPI database
      mysql_db:
        name: "{{ glpi_db_name }}"
        state: present
        login_user: root
        login_password: "{{ vault_mysql_root_password }}"
    
    - name: Create GLPI database user
      mysql_user:
        name: "{{ glpi_db_user }}"
        password: "{{ glpi_db_password }}"
        priv: "{{ glpi_db_name }}.*:ALL"
        state: present
        login_user: root
        login_password: "{{ vault_mysql_root_password }}"
    
    - name: Download GLPI
      get_url:
        url: "https://github.com/glpi-project/glpi/releases/download/{{ glpi_version }}/glpi-{{ glpi_version }}.tgz"
        dest: "/tmp/glpi-{{ glpi_version }}.tgz"
        mode: '0644'
    
    - name: Extract GLPI
      unarchive:
        src: "/tmp/glpi-{{ glpi_version }}.tgz"
        dest: "/var/www/"
        remote_src: yes
    
    - name: Set GLPI permissions
      file:
        path: "{{ glpi_path }}"
        owner: www-data
        group: www-data
        recurse: yes
        mode: '0755'
      when: ansible_os_family == "Debian"
    
    - name: Set GLPI permissions (CentOS)
      file:
        path: "{{ glpi_path }}"
        owner: apache
        group: apache
        recurse: yes
        mode: '0755'
      when: ansible_os_family == "RedHat"
    
    - name: Create GLPI config directory
      file:
        path: "{{ glpi_path }}/config"
        state: directory
        owner: www-data
        group: www-data
        mode: '0755'
      when: ansible_os_family == "Debian"
    
    - name: Create GLPI config directory (CentOS)
      file:
        path: "{{ glpi_path }}/config"
        state: directory
        owner: apache
        group: apache
        mode: '0755'
      when: ansible_os_family == "RedHat"
    
    - name: Install Composer
      shell: |
        cd {{ glpi_path }}
        curl -sS https://getcomposer.org/installer | php
        php composer.phar install --no-dev --optimize-autoloader
      args:
        creates: "{{ glpi_path }}/vendor/autoload.php"
    
    - name: Create GLPI database configuration
      template:
        src: glpi-config.php.j2
        dest: "{{ glpi_path }}/config/config_db.php"
        owner: www-data
        group: www-data
        mode: '0644'
      when: ansible_os_family == "Debian"
    
    - name: Create GLPI database configuration (CentOS)
      template:
        src: glpi-config.php.j2
        dest: "{{ glpi_path }}/config/config_db.php"
        owner: apache
        group: apache
        mode: '0644'
      when: ansible_os_family == "RedHat"
    
    - name: Enable GLPI site
      command: a2ensite glpi
      when: ansible_os_family == "Debian"
      notify: restart apache
    
    - name: Disable default Apache site
      command: a2dissite 000-default
      when: ansible_os_family == "Debian"
      notify: restart apache
    
    - name: Start and enable services
      service:
        name: "{{ item }}"
        state: started
        enabled: yes
      loop:
        - apache2
        - mysql
      when: ansible_os_family == "Debian"
    
    - name: Start and enable services (CentOS)
      service:
        name: "{{ item }}"
        state: started
        enabled: yes
      loop:
        - httpd
        - mariadb
      when: ansible_os_family == "RedHat"
    
    - name: Secure MySQL installation
      shell: |
        mysql -u root -p{{ vault_mysql_root_password }} -e "
        DELETE FROM mysql.user WHERE User='';
        DELETE FROM mysql.user WHERE User='root' AND Host NOT IN ('localhost', '127.0.0.1', '::1');
        DROP DATABASE IF EXISTS test;
        DELETE FROM mysql.db WHERE Db='test' OR Db='test\\_%';
        FLUSH PRIVILEGES;
        "
    
    - name: Display GLPI installation information
      debug:
        msg:
          - "GLPI installation completed!"
          - "URL: {{ glpi_url }}"
          - "Default admin: glpi/glpi"
          - "Change default password immediately!"
          - "Run: php {{ glpi_path }}/bin/console glpi:database:install --db-host=localhost --db-name={{ glpi_db_name }} --db-user={{ glpi_db_user }} --db-password={{ glpi_db_password }} --default-language=en_US"

  handlers:
    - name: restart apache
      service:
        name: apache2
        state: restarted
      when: ansible_os_family == "Debian"
    
    - name: restart apache (CentOS)
      service:
        name: httpd
        state: restarted
      when: ansible_os_family == "RedHat"
```

### Apache Configuration Template
```jinja2
# templates/glpi-apache.conf.j2
<VirtualHost *:80>
    ServerName {{ glpi_url | regex_replace('^https?://', '') }}
    Redirect permanent / https://{{ glpi_url | regex_replace('^https?://', '') }}/
</VirtualHost>

<VirtualHost *:443>
    ServerName {{ glpi_url | regex_replace('^https?://', '') }}
    DocumentRoot {{ glpi_path }}/public
    
    <Directory {{ glpi_path }}/public>
        Options -Indexes +FollowSymLinks
        AllowOverride All
        Require all granted
    </Directory>
    
    # Security headers
    Header always set X-Content-Type-Options nosniff
    Header always set X-Frame-Options DENY
    Header always set X-XSS-Protection "1; mode=block"
    Header always set Strict-Transport-Security "max-age=31536000; includeSubDomains"
    
    # SSL configuration
    SSLEngine on
    SSLCertificateFile /etc/ssl/certs/glpi.crt
    SSLCertificateKeyFile /etc/ssl/private/glpi.key
    
    # PHP configuration
    php_value max_execution_time 300
    php_value memory_limit 256M
    php_value upload_max_filesize 20M
    php_value post_max_size 20M
    
    ErrorLog ${APACHE_LOG_DIR}/glpi_error.log
    CustomLog ${APACHE_LOG_DIR}/glpi_access.log combined
</VirtualHost>
```

### Database Configuration Template
```jinja2
# templates/glpi-config.php.j2
<?php
class DB {
    public $host = 'localhost';
    public $user = '{{ glpi_db_user }}';
    public $password = '{{ glpi_db_password }}';
    public $default = '{{ glpi_db_name }}';
    
    public $dbhost = 'localhost';
    public $dbuser = '{{ glpi_db_user }}';
    public $dbpassword = '{{ glpi_db_password }}';
    public $dbdefault = '{{ glpi_db_name }}';
}
?>
```

## GLPI Agent Deployment

### Windows Agent Deployment
```yaml
---
- name: Deploy GLPI Agent on Windows
  hosts: windows
  vars:
    glpi_agent_version: "1.5.2"
    glpi_server_url: "https://glpi.example.com"
    glpi_agent_tag: "{{ inventory_hostname }}"
  
  tasks:
    - name: Download GLPI Agent
      win_get_url:
        url: "https://github.com/glpi-project/glpi-agent/releases/download/{{ glpi_agent_version }}/GLPI-Agent-{{ glpi_agent_version }}-x64.msi"
        dest: "C:\\temp\\glpi-agent.msi"
    
    - name: Install GLPI Agent
      win_package:
        path: "C:\\temp\\glpi-agent.msi"
        arguments: >
          /quiet
          SERVER="{{ glpi_server_url }}"
          TAG="{{ glpi_agent_tag }}"
          RUNNOW=1
          ADDLOCAL=All
        state: present
    
    - name: Configure GLPI Agent
      win_template:
        src: glpi-agent.cfg.j2
        dest: "C:\\Program Files\\GLPI-Agent\\glpi-agent.cfg"
    
    - name: Start GLPI Agent service
      win_service:
        name: glpi-agent
        state: started
        start_mode: auto
    
    - name: Verify GLPI Agent service
      win_service_info:
        name: glpi-agent
      register: agent_service
    
    - name: Display agent status
      debug:
        msg: "GLPI Agent service status: {{ agent_service.state }}"
```

### Linux Agent Deployment
```yaml
---
- name: Deploy GLPI Agent on Linux
  hosts: linux
  become: yes
  vars:
    glpi_agent_version: "1.5.2"
    glpi_server_url: "https://glpi.example.com"
    glpi_agent_tag: "{{ inventory_hostname }}"
  
  tasks:
    - name: Install required packages
      package:
        name:
          - dmidecode
          - perl
          - perl-DBI
          - perl-DBD-MySQL
          - perl-XML-Simple
          - perl-Net-IP
          - perl-Proc-Daemon
          - perl-IO-Socket-SSL
          - perl-LWP-Protocol-https
          - perl-XML-XPath
        state: present
    
    - name: Download GLPI Agent
      get_url:
        url: "https://github.com/glpi-project/glpi-agent/releases/download/{{ glpi_agent_version }}/glpi-agent-{{ glpi_agent_version }}-1.perl.tar.gz"
        dest: "/tmp/glpi-agent.tar.gz"
        mode: '0644'
    
    - name: Extract GLPI Agent
      unarchive:
        src: "/tmp/glpi-agent.tar.gz"
        dest: "/opt/"
        remote_src: yes
    
    - name: Install GLPI Agent
      shell: |
        cd /opt/glpi-agent*
        perl Makefile.PL
        make
        make install
      args:
        creates: "/usr/local/sbin/glpi-agent"
    
    - name: Create GLPI Agent configuration
      template:
        src: glpi-agent.cfg.j2
        dest: "/etc/glpi-agent.cfg"
        owner: root
        group: root
        mode: '0644'
    
    - name: Create GLPI Agent service file
      template:
        src: glpi-agent.service.j2
        dest: "/etc/systemd/system/glpi-agent.service"
        owner: root
        group: root
        mode: '0644'
    
    - name: Enable and start GLPI Agent service
      systemd:
        name: glpi-agent
        state: started
        enabled: yes
        daemon_reload: yes
    
    - name: Verify GLPI Agent service
      service:
        name: glpi-agent
        state: started
      register: agent_service
    
    - name: Display agent status
      debug:
        msg: "GLPI Agent service status: {{ agent_service.state }}"
```

### GLPI Agent Configuration Template
```ini
# templates/glpi-agent.cfg.j2
server = {{ glpi_server_url }}
tag = {{ glpi_agent_tag }}
logfile = /var/log/glpi-agent.log
loglevel = INFO

# Task intervals
tasks = inventory
delaytime = 3600

# Inventory options
inventory = full
category = workstation

# Network discovery
network = yes
network-discovery-interval = 24

# Package management
package = yes
package-timeout = 600

# Windows specific (when applied to Windows)
[windows]
registry = yes
software = yes
users = yes
local-groups = yes
```

## GLPI Role Structure

### Role Directory Structure
```
roles/glpi/
├── tasks/
│   ├── main.yml
│   ├── server.yml
│   ├── agent.yml
│   └── configure.yml
├── templates/
│   ├── glpi-apache.conf.j2
│   ├── glpi-config.php.j2
│   ├── glpi-agent.cfg.j2
│   └── glpi-agent.service.j2
├── files/
│   └── glpi-agent.exe
├── vars/
│   ├── main.yml
│   ├── Debian.yml
│   └── RedHat.yml
├── handlers/
│   └── main.yml
└── meta/
    └── main.yml
```

### Role Tasks
```yaml
# roles/glpi/tasks/main.yml
---
- name: Include server tasks
  include_tasks: server.yml
  when: glpi_install_server | default(false)
  tags: ['glpi-server']

- name: Include agent tasks
  include_tasks: agent.yml
  when: glpi_install_agent | default(true)
  tags: ['glpi-agent']

- name: Include configuration tasks
  include_tasks: configure.yml
  tags: ['glpi-configure']
```

## Post-Installation Configuration

### Initial Setup
```yaml
---
- name: GLPI Post-Installation Configuration
  hosts: glpi_servers
  vars:
    glpi_admin_user: "admin"
    glpi_admin_password: "{{ vault_glpi_admin_password }}"
  
  tasks:
    - name: Run GLPI database installation
      shell: |
        cd {{ glpi_path }}
        php bin/console glpi:database:install \
          --db-host=localhost \
          --db-name={{ glpi_db_name }} \
          --db-user={{ glpi_db_user }} \
          --db-password={{ glpi_db_password }} \
          --default-language=en_US \
          --force
      args:
        creates: "{{ glpi_path }}/config/config_db.php"
    
    - name: Create initial admin user
      shell: |
        cd {{ glpi_path }}
        php bin/console glpi:user:reset-password \
          --username={{ glpi_admin_user }} \
          --password={{ glpi_admin_password }}
    
    - name: Enable GLPI cron jobs
      cron:
        name: "GLPI tasks"
        job: "cd {{ glpi_path }} && php bin/console glpi:task:runall > /dev/null 2>&1"
        minute: "*/5"
        user: www-data
      when: ansible_os_family == "Debian"
    
    - name: Enable GLPI cron jobs (CentOS)
      cron:
        name: "GLPI tasks"
        job: "cd {{ glpi_path }} && php bin/console glpi:task:runall > /dev/null 2>&1"
        minute: "*/5"
        user: apache
      when: ansible_os_family == "RedHat"
```

## Validation and Testing

### GLPI Server Validation
```yaml
---
- name: Validate GLPI Server Installation
  hosts: glpi_servers
  
  tasks:
    - name: Check GLPI web interface
      uri:
        url: "{{ glpi_url }}"
        method: GET
        status_code: 200
      register: glpi_web_test
    
    - name: Check GLPI database connection
      shell: |
        mysql -u {{ glpi_db_user }} -p{{ glpi_db_password }} {{ glpi_db_name }} -e "SHOW TABLES;"
      register: db_test
    
    - name: Display validation results
      debug:
        msg:
          - "GLPI Web Interface: {{ 'UP' if glpi_web_test.status == 200 else 'DOWN' }}"
          - "Database Connection: {{ 'OK' if db_test.rc == 0 else 'FAILED' }}"
          - "Tables Found: {{ db_test.stdout_lines | length - 1 }}"
```

### GLPI Agent Validation
```yaml
---
- name: Validate GLPI Agent Installation
  hosts: all
  
  tasks:
    - name: Check GLPI agent service (Linux)
      service:
        name: glpi-agent
      register: agent_service
      when: ansible_os_family in ["Debian", "RedHat"]
    
    - name: Check GLPI agent service (Windows)
      win_service_info:
        name: glpi-agent
      register: agent_service
      when: ansible_os_family == "Windows"
    
    - name: Force agent inventory
      command: glpi-agent --task inventory
      when: ansible_os_family in ["Debian", "RedHat"]
    
    - name: Force agent inventory (Windows)
      win_shell: "& 'C:\\Program Files\\GLPI-Agent\\glpi-agent.bat' --task inventory"
      when: ansible_os_family == "Windows"
    
    - name: Display agent status
      debug:
        msg: "GLPI Agent: {{ 'RUNNING' if agent_service.state == 'running' else 'STOPPED' }}"
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Errors
```bash
# Check MySQL service
systemctl status mysql

# Test database connection
mysql -u glpi -p glpi

# Check GLPI logs
tail -f /var/log/glpi/error.log
```

#### 2. Agent Communication Issues
```bash
# Test agent connectivity
glpi-agent --test --server=https://glpi.example.com

# Check agent logs
tail -f /var/log/glpi-agent.log

# Test network connectivity
curl -k https://glpi.example.com
```

#### 3. Web Interface Issues
```bash
# Check Apache configuration
apache2ctl configtest

# Check Apache logs
tail -f /var/log/apache2/error.log

# Check PHP errors
tail -f /var/log/php_errors.log
```

## Validation Checklist

### Server Installation
- [ ] Web server installed and configured
- [ ] PHP with required extensions installed
- [ ] Database created and configured
- [ ] GLPI files extracted and permissions set
- [ ] SSL certificate configured
- [ ] Web interface accessible
- [ ] Admin account created
- [ ] Cron jobs configured

### Agent Installation
- [ ] Agent package installed
- [ ] Configuration file created
- [ ] Service started and enabled
- [ ] Communication with server working
- [ ] Inventory data being collected
- [ ] Scheduled tasks running

### Integration
- [ ] Agents reporting to server
- [ ] Inventory data visible in web interface
- [ ] Automatic discovery working
- [ ] Alerts and notifications configured
- [ ] Backup procedures implemented

## Next Steps

After GLPI deployment:
1. Configure user authentication (LDAP/AD)
2. Set up asset categories and groups
3. Configure automated discovery rules
4. Set up notification rules
5. Deploy Wazuh integration with [Wazuh Deployment](09-wazuh-deployment.md)
