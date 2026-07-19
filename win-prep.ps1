# ==============================================================================
# Script : Setup-Ansible.ps1
# Description : Prépare une machine Windows (10/11/Server) pour être contrôlée 
#               par Ansible via WinRM (Environnement Lab / HTTP Basic Auth).
# ==============================================================================
Write-Host "--- DÉBUT DE LA CONFIGURATION POUR ANSIBLE ---" -ForegroundColor Cyan

# 1. Passer toutes les cartes réseau en profil "Privé"
Write-Host "1/6 Modification du profil réseau en 'Privé'..."
Get-NetConnectionProfile | Where-Object NetworkCategory -eq "Public" | Set-NetConnectionProfile -NetworkCategory Private

# 2. Activer WinRM et le PSRemoting
Write-Host "2/6 Activation de PSRemoting et WinRM..."
Enable-PSRemoting -Force -SkipNetworkProfileCheck

# 3. Configurer les stratégies de sécurité WinRM pour Ansible (Lab sans HTTPS)
Write-Host "3/6 Configuration des sécurités WinRM..."
Set-Item WSMan:\localhost\Client\TrustedHosts -Value "*" -Force
Set-Item WSMan:\localhost\Service\Auth\Basic -Value $true -Force
Set-Item WSMan:\localhost\Service\AllowUnencrypted -Value $true -Force

# 4. Autoriser WinRM et le Ping dans le Pare-Feu Windows
Write-Host "4/6 Ouverture des ports dans le Pare-Feu..."
# Autoriser le ping entrant
New-NetFirewallRule -DisplayName "Allow Ping (Ansible)" -Direction Inbound -Protocol ICMPv4 -Action Allow -Profile Any -ErrorAction SilentlyContinue | Out-Null
# Autoriser WinRM HTTP (5985)
New-NetFirewallRule -DisplayName "Allow WinRM HTTP (Ansible)" -Direction Inbound -LocalPort 5985 -Protocol TCP -Action Allow -Profile Any -ErrorAction SilentlyContinue | Out-Null

# 5. Débloquer l'accès distant pour les administrateurs locaux (UAC)
Write-Host "5/6 Modification du Registre pour contrer l'UAC..."
New-ItemProperty -Name LocalAccountTokenFilterPolicy -Path HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System -PropertyType DWord -Value 1 -Force | Out-Null

# 6. Créer le compte Utilisateur Local dédié "ansible" (Mot de passe: engine)
Write-Host "6/6 Création de l'utilisateur 'ansible' et ajout aux administrateurs..."
$username = "ansible"
$password = "engine"

# Vérifie si l'utilisateur existe déjà, sinon le crée
if (-not (Get-LocalUser -Name $username -ErrorAction SilentlyContinue)) {
    # Astuce pour créer l'utilisateur proprement en PowerShell
    $SecurePassword = ConvertTo-SecureString $password -AsPlainText -Force
    New-LocalUser -Name $username -Password $SecurePassword -Description "Compte d'administration pour Ansible" -PasswordNeverExpires | Out-Null
    
    # Ajoute l'utilisateur au groupe Administrateurs
    # NOTE : On essaie les noms français et anglais au cas où
    Add-LocalGroupMember -Group "Administrateurs" -Member $username -ErrorAction SilentlyContinue
    Add-LocalGroupMember -Group "Administrators" -Member $username -ErrorAction SilentlyContinue
} else {
    Write-Host " -> L'utilisateur '$username' existe déjà." -ForegroundColor Yellow
}

# Redémarrage final de WinRM pour appliquer toutes les modifications
Write-Host "Redémarrage du service WinRM..."
Restart-Service WinRM

Write-Host "--- CONFIGURATION TERMINÉE AVEC SUCCÈS ---" -ForegroundColor Green
Write-Host "Vous pouvez maintenant vous connecter à cette machine depuis Ansible avec :"
Write-Host "User: ansible | Password: engine"
