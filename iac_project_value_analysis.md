# Infrastructure as Code: Project Value & Packaging Guide

If you fully codify the deployment of GLPI (IT Service Management) and Wazuh (Security/SIEM) on local infrastructure using Terraform/Vagrant and Ansible, you are creating far more than just a convenience script. 

Here is an objective analysis of its value, feasibility, and a clear roadmap on how to package and offer this as a professional project (either to employers or clients).

---

## 1. Objective Value Verification

**Is it doable?**
**Yes, highly doable.** 
- Doing this locally via **Vagrant + Ansible** is industry-standard for local development and is 100% robust. 
- Doing this via **Terraform + vmrest** is also doable, though it is considered slightly more experimental on a desktop hypervisor. However, it excellently proves you understand modern cloud paradigms.

**Is there real business value in this automation?**
Absolutely. Here is the objective value it provides:

1. **Drastic Reduction in Time-to-Value (TTV):** Manually installing Ubuntu, configuring networking, installing GLPI dependencies (LAMP stack), and setting up Wazuh (Indexer, Manager, Dashboard) takes an experienced engineer 1–2 days. An IaC pipeline reduces this to 10–20 minutes with zero manual intervention.
2. **Disaster Recovery & Elimination of "Snowflakes":** If a server goes down or is compromised, you don't troubleshoot it—you destroy it and rebuild it perfectly utilizing your code. There are no "snowflake" servers (servers running on forgotten, undocumented configurations).
3. **Auditable Infrastructure:** Security and IT configurations are no longer hidden in Linux config files. They are documented in your Ansible playbooks, meaning they can be version-controlled, reviewed, and audited.
4. **"SOC-in-a-Box":** You are providing a complete localized Security Operations Center (Wazuh) and IT Asset Manager (GLPI) that can physically run on a commercial off-the-shelf 16GB RAM laptop. This is extremely powerful for Small-to-Medium Businesses (SMBs) or MSSPs who want local, air-gapped, or cheap security monitoring.

---

## 2. How to Offer Your Reproducible Infrastructure

If you want to sell this as a freelance service or showcase it in a portfolio/interview, you cannot just hand over a folder of code. You need to package it as a **Product**.

Here is how you transform your IaC scripts into a professional project offering:

### Step A: Structure Your Repository
Use GitHub, GitLab, or a zipped deliverable with a strict, professional structure:

```text
├── README.md                 # The most important file (Architecture, How-to)
├── Makefile                  # A wrapper for easy commands (e.g., `make deploy`)
├── environment/              # Your Hypervisor IaC (Terraform / Vagrantfile)
│   ├── main.tf
│   └── variables.tf
├── ansible/                  # Software configuration
│   ├── inventory.yml         
│   ├── site.yml              # Main playbook
│   └── roles/
│       ├── glpi/
│       └── wazuh/
└── docs/                     # Diagram and Handover documentation
```

### Step B: Create a "One-Click" Wrapper
Professionals don't want to memorize 5 different Terraform and Ansible commands. Create a simple `Makefile` or `deploy.sh` script so the client or employer only has to type one thing.

*Example `Makefile`:*
```makefile
deploy:
	@echo "Provisioning VMs..."
	cd environment && terraform init && terraform apply -auto-approve
	@echo "Installing Software..."
	cd ansible && ansible-playbook -i inventory.yml site.yml

destroy:
	cd environment && terraform destroy -auto-approve
```

### Step C: Include an Architecture Diagram
Draw a simple diagram (using draw.io or Mermaid.js) showing the Laptop Host -> The internal Network -> The GLPI Server & Wazuh Server -> The connected Clients. Visuals sell the project before the code does.

### Step D: The "Day 2" Handover Document
Your project isn't finished when the software is installed. A professional delivery includes a "Day 2 Operations" document:
- *How does the user log in to GLPI? (Default username/password)*
- *How do they access the Wazuh Dashboard with HTTPS?*
- *How do they add a new Windows endpoint to be monitored?*

### Step E: Define the Use Cases you are Solving
When presenting this project, frame it around the problems it solves:
- **For a Portfolio/Interview:** "I engineered a fully automated, immutable Deployment Pipeline for IT Asset Management and SIEM, utilizing IaC principles to achieve a 15-minute RTO (Recovery Time Objective)."
- **For a Client:** "I can provide a Turnkey IT and Security environment that runs completely locally, entirely avoiding Cloud hosting costs, deployed instantly."
