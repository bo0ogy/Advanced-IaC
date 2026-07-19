# Infrastructure as Code (IaC) & SOC-in-a-Box Project

Welcome to the **SOC-in-a-Box** and Advanced IaC deployment repository. This project is a comprehensive showcase of deploying an enterprise-grade IT Asset Management (GLPI) and Security Information and Event Management (Wazuh) environment using Infrastructure as Code principles.

## 📂 Repository Structure

This repository is meticulously divided to separate high-level architectural research from the actual automation codebase:

### 1. `knowledge/` (The Core Automation Engine)
This folder contains the actual production-grade Ansible automation framework. It is a massive orchestration engine responsible for:
- Dynamic Network Discovery & Host Categorization
- WinRM and SSH connection bootstrapping
- Automated deployment of GLPI and Wazuh servers & agents
- **Note:** Please read the detailed `knowledge/README.md` and the 12-part operations manual inside `knowledge/docs/` for full instructions on executing the Ansible playbooks.

### 2. Architectural Research & Deep Dives (Root Directory)
Before writing the automation, extensive research was conducted to evaluate the best Hypervisor and IaC environments for local, air-gapped deployments. You will find these analyses in the root directory:
- `iac_project_value_analysis.md`: Objective analysis of the business value and 15-minute RTO (Recovery Time Objective) of this deployment.
- `iac_environments_comparison.md`: A comparative study of different infrastructure environments.
- `proxmox_iac_deep_dive.md`: Research into utilizing Proxmox for IaC.
- `vagrant_deep_dive.md`: Analysis of utilizing Vagrant for local deployment orchestration.
- `vmware_workstation_iac_guide.md`: Guide on managing VMware Workstation via code.
- `win-prep.ps1`: A powerful PowerShell utility script for Windows environment preparation.

### 3. `execution/`
Contains execution logs, wrappers, or deployment output artifacts generated during the orchestration process.

## 🎯 Project Objective

The goal of this project is to achieve a **15-minute Recovery Time Objective (RTO)** for a complete localized Security Operations Center (Wazuh) and IT Service Desk (GLPI). By eliminating "snowflake" servers and fully codifying the infrastructure using Ansible, Terraform, and Vagrant, this project guarantees 100% auditable and reproducible environments.

---
*Engineered by Hamza Benzina - Digital Infrastructure: System and Network Administrator*
