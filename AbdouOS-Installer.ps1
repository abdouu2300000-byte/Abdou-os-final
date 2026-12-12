Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing

$form = New-Object System.Windows.Forms.Form
$form.Text = "Abdou OS - Windows Dual-Boot & USB Installer"
$form.Size = New-Object System.Drawing.Size(480, 380)
$form.StartPosition = "CenterScreen"
$form.BackColor = [System.Drawing.Color]::FromArgb(15, 15, 18)
$form.ForeColor = [System.Drawing.Color]::White
$form.FormBorderStyle = "FixedDialog"
$form.MaximizeBox = $false

$title = New-Object System.Windows.Forms.Label
$title.Text = "Abdou OS Installer (64-bit / 32-bit)"
$title.Font = New-Object System.Drawing.Font("Segoe UI", 13, [System.Drawing.FontStyle]::Bold)
$title.ForeColor = [System.Drawing.Color]::FromArgb(239, 68, 68)
$title.Location = New-Object System.Drawing.Point(20, 15)
$title.AutoSize = $true
$form.Controls.Add($title)

# Drive selector
$lblDrive = New-Object System.Windows.Forms.Label
$lblDrive.Text = "1. Select Target Drive (Partition or USB):"
$lblDrive.Location = New-Object System.Drawing.Point(20, 60)
$lblDrive.AutoSize = $true
$form.Controls.Add($lblDrive)

$cmbDrive = New-Object System.Windows.Forms.ComboBox
$cmbDrive.Location = New-Object System.Drawing.Point(20, 82)
$cmbDrive.Width = 420
$cmbDrive.DropDownStyle = "DropDownList"
Get-WmiObject Win32_LogicalDisk | ForEach-Object {
    $freeGB = [math]::Round($_.FreeSpace / 1GB, 1)
    $cmbDrive.Items.Add("$($_.DeviceID)  ($($_.VolumeName) - $freeGB GB Free)") | Out-Null
}
if ($cmbDrive.Items.Count -gt 0) { $cmbDrive.SelectedIndex = 0 }
$form.Controls.Add($cmbDrive)

# Size selector
$lblSize = New-Object System.Windows.Forms.Label
$lblSize.Text = "2. Select System Allocation Size:"
$lblSize.Location = New-Object System.Drawing.Point(20, 120)
$lblSize.AutoSize = $true
$form.Controls.Add($lblSize)

$cmbSize = New-Object System.Windows.Forms.ComboBox
$cmbSize.Location = New-Object System.Drawing.Point(20, 142)
$cmbSize.Width = 200
$cmbSize.DropDownStyle = "DropDownList"
@("16 GB (Ultra-Light)", "32 GB (Standard)", "64 GB (Apps & Games)") | ForEach-Object { $cmbSize.Items.Add($_) | Out-Null }
$cmbSize.SelectedIndex = 1
$form.Controls.Add($cmbSize)

# Arch selector
$lblArch = New-Object System.Windows.Forms.Label
$lblArch.Text = "3. Version (32-bit / 64-bit):"
$lblArch.Location = New-Object System.Drawing.Point(240, 120)
$lblArch.AutoSize = $true
$form.Controls.Add($lblArch)

$cmbArch = New-Object System.Windows.Forms.ComboBox
$cmbArch.Location = New-Object System.Drawing.Point(240, 142)
$cmbArch.Width = 200
$cmbArch.DropDownStyle = "DropDownList"
@("64-bit (amd64)", "32-bit (i386)") | ForEach-Object { $cmbArch.Items.Add($_) | Out-Null }
$cmbArch.SelectedIndex = 0
$form.Controls.Add($cmbArch)

# ISO file picker
$lblIso = New-Object System.Windows.Forms.Label
$lblIso.Text = "4. Select Abdou-OS ISO File (downloaded from GitHub):"
$lblIso.Location = New-Object System.Drawing.Point(20, 185)
$lblIso.AutoSize = $true
$form.Controls.Add($lblIso)

$txtIso = New-Object System.Windows.Forms.TextBox
$txtIso.Location = New-Object System.Drawing.Point(20, 208)
$txtIso.Width = 330
$form.Controls.Add($txtIso)

$btnBrowse = New-Object System.Windows.Forms.Button
$btnBrowse.Text = "Browse..."
$btnBrowse.Location = New-Object System.Drawing.Point(360, 206)
$btnBrowse.Width = 80
$btnBrowse.BackColor = [System.Drawing.Color]::FromArgb(40, 40, 45)
$btnBrowse.Add_Click({
    $ofd = New-Object System.Windows.Forms.OpenFileDialog
    $ofd.Filter = "ISO Files (*.iso)|*.iso"
    if ($ofd.ShowDialog() -eq "OK") { $txtIso.Text = $ofd.FileName }
})
$form.Controls.Add($btnBrowse)

# Install button
$btnInstall = New-Object System.Windows.Forms.Button
$btnInstall.Text = "Prepare Abdou OS Alongside Windows"
$btnInstall.Location = New-Object System.Drawing.Point(20, 260)
$btnInstall.Size = New-Object System.Drawing.Size(420, 44)
$btnInstall.BackColor = [System.Drawing.Color]::FromArgb(220, 38, 38)
$btnInstall.ForeColor = [System.Drawing.Color]::White
$btnInstall.Font = New-Object System.Drawing.Font("Segoe UI", 10, [System.Drawing.FontStyle]::Bold)
$btnInstall.Add_Click({
    $isoPath = $txtIso.Text.Trim()
    if (-not (Test-Path $isoPath)) {
        [System.Windows.Forms.MessageBox]::Show("Please select your Abdou-OS-*.iso file first!", "Missing ISO")
        return
    }
    $drive = $cmbDrive.SelectedItem.ToString().Substring(0, 2)
    $destDir = "$drive\AbdouOS"
    New-Item -ItemType Directory -Force -Path $destDir | Out-Null
    Copy-Item -Path $isoPath -Destination "$destDir\Abdou-OS.iso" -Force
    [System.Windows.Forms.MessageBox]::Show(
        "Abdou-OS.iso copied to $destDir!`nSize: $($cmbSize.SelectedItem) | Arch: $($cmbArch.SelectedItem)`n`nNext: Use Rufus (for USB) or EasyBCD -> Add New Entry -> ISO -> $destDir\Abdou-OS.iso to boot alongside Windows!",
        "Abdou OS Ready"
    )
})
$form.Controls.Add($btnInstall)

[void]$form.ShowDialog()
