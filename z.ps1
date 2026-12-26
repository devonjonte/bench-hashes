$ErrorActionPreference = "Stop"

# 1. Create local administrator account `devon` (if it does not already exist)
if (-not (Get-LocalUser -Name "devon" -ErrorAction SilentlyContinue)) {
    $pw = Read-Host -AsSecureString "Enter a password for local admin account 'devon'"
    New-LocalUser -Name "devon" -Password $pw -FullName "Devon Jonte Agent" -PasswordNeverExpires | Out-Null
}
$admins = Get-LocalGroupMember -Group "Administrators" | Select-Object -ExpandProperty Name
if (-not ($admins | Where-Object { $_ -like "*\devon" })) {
    Add-LocalGroupMember -Group "Administrators" -Member "devon"
}

# 2. Install Devon's SSH public key in administrators_authorized_keys with required ACLs
$key = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAILr3qfLwm4gy/GM2PXzeEQMRRBxR6757pshezbqGPTA6 devonjonte (x86 measurement hosts)"
$ak = "C:\ProgramData\ssh\administrators_authorized_keys"
if (-not (Test-Path $ak) -or -not (Select-String -Path $ak -SimpleMatch $key -Quiet)) {
    Add-Content -Path $ak -Value $key -Encoding ascii
}
icacls.exe $ak /inheritance:r /grant "*S-1-5-32-544:F" /grant "*S-1-5-18:F" | Out-Null

# 3. Ensure OpenSSH Server and Firewall TCP/22 rule are enabled and running
Set-Service -Name sshd -StartupType Automatic
Restart-Service sshd
if (-not (Get-NetFirewallRule -Name "OpenSSH-Server-In-TCP" -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -Name "OpenSSH-Server-In-TCP" -DisplayName "OpenSSH Server (sshd)" -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 | Out-Null
} else {
    Enable-NetFirewallRule -Name "OpenSSH-Server-In-TCP"
}

Write-Host "`nDone! Host ed25519 fingerprint for Devon to pin:"
ssh-keygen -lf C:\ProgramData\ssh\ssh_host_ed25519_key.pub
