# ==========================================
# Windows 10 Post-Install App Setup
# Chocolatey Bootstrap + Package Installer
# ==========================================

$ErrorActionPreference = "Continue"

# -----------------------------
# Admin check
# -----------------------------
$IsAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()
).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

if (-not $IsAdmin) {
    Write-Host "Please run this script as Administrator." -ForegroundColor Red
    exit 1
}

# -----------------------------
# Logging
# -----------------------------
$LogRoot = "C:\Temp\Windows10_AppInstall"
New-Item -ItemType Directory -Path $LogRoot -Force | Out-Null
$LogFile = Join-Path $LogRoot "Chocolatey_Install_Log.txt"

Start-Transcript -Path $LogFile -Append

Write-Host "Starting Windows 10 app installation..." -ForegroundColor Cyan

# -----------------------------
# Install Chocolatey if missing
# -----------------------------
if (!(Test-Path "C:\ProgramData\chocolatey")) {
    Write-Host "Chocolatey not found. Installing..." -ForegroundColor Yellow

    Set-ExecutionPolicy Bypass -Scope Process -Force

    [System.Net.ServicePointManager]::SecurityProtocol =
        [System.Net.ServicePointManager]::SecurityProtocol -bor 3072

    Invoke-Expression ((New-Object System.Net.WebClient).DownloadString(
        'https://community.chocolatey.org/install.ps1'
    ))

    $env:Path += ";C:\ProgramData\chocolatey\bin"
}
else {
    Write-Host "Chocolatey already installed." -ForegroundColor Green
}

# Refresh environment path
$env:Path = [System.Environment]::GetEnvironmentVariable("Path", "Machine") + ";" +
            [System.Environment]::GetEnvironmentVariable("Path", "User")

# Enable global confirmation
choco feature enable -n allowGlobalConfirmation

# -----------------------------
# Package groups
# -----------------------------

$Browsers = @(
    "firefox",
    "googlechrome"
)

$Utilities = @(
    "7zip",
    "adobereader",
    "chocolateygui",
    "crystaldiskinfo",
    "filezilla",
    "notepadplusplus",
    "revo-uninstaller",
    "speedtest",
    "vlc",
    "winrar",
    "windows-terminal"
)

$MediaAndDevices = @(
    "clipgrab",
    "ffmpeg",
    "handbrake",
    "mediainfo",
    "mp3tag",
    "obs-studio",
    "stremio"
)

$DevTools = @(
    "git",
    "powershell-core",
    "python",
    "vscode"
)

$GamingLaunchers = @(
    "steam",
    "epicgameslauncher",
    "battle.net"
)

$GamingHardware = @(
    "hidhide",
    "logitech-ghub",
    "ds4windows"
)

$Communication = @(
    "discord"
)

$RemoteAccess = @(
    "mobaxterm"
)

$Packages = @()
$Packages += $Browsers
$Packages += $Utilities
$Packages += $MediaAndDevices
$Packages += $DevTools
$Packages += $GamingLaunchers
$Packages += $GamingHardware
$Packages += $Communication
$Packages += $RemoteAccess

$Packages = $Packages | Where-Object { $_ -and $_.Trim() -ne "" } | Sort-Object -Unique

# -----------------------------
# Install packages
# -----------------------------

$FailedPackages = @()

foreach ($Package in $Packages) {
    Write-Host ""
    Write-Host "Installing package: $Package" -ForegroundColor Cyan

    choco install $Package -y

    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install: $Package" -ForegroundColor Red
        $FailedPackages += $Package
    }
    else {
        Write-Host "Installed successfully: $Package" -ForegroundColor Green
    }
}

# -----------------------------
# Manual installation reminders
# -----------------------------

Write-Host ""
Write-Host "Manual installs still required:" -ForegroundColor Yellow

$ManualInstalls = @(
    "iTunes - install manually or from Microsoft Store; restore old iTunes Library.itl before connecting iPod",
    "DaVinci Resolve - install manually after NVIDIA driver",
    "pCloud Drive - install manually",
    "Microsoft Office LTSC Professional Plus 2021 - install manually",
    "NVIDIA Driver - install manually from NVIDIA",
    "PS3 Eye Universal Driver - install manually",
    "EPSON Scan - install manually if scanner is still used",
    "IP Camera Adapter - install manually if still used",
    "ViGEmBus - install if DS4Windows does not install it automatically",
    "EA App - install manually or via winget if needed",
    "GOG Galaxy - install manually if needed",
    "Medal - install manually or via winget if needed",
    "MultiViewer - install manually",
    "SteelSeries GG - install manually; configure only Moments if possible",
    "Sunshine - install manually or via winget",
    "Moonlight - install manually or via winget",
    "Paradox Launcher - let games install it if needed"
)

$ManualInstalls | ForEach-Object {
    Write-Host "- $_"
}

# -----------------------------
# Summary
# -----------------------------

Write-Host ""
Write-Host "Installation completed." -ForegroundColor Green

if ($FailedPackages.Count -gt 0) {
    Write-Host ""
    Write-Host "Some packages failed:" -ForegroundColor Red
    $FailedPackages | ForEach-Object { Write-Host "- $_" }

    $FailedPackages | Out-File (Join-Path $LogRoot "FailedPackages.txt") -Encoding UTF8
}
else {
    Write-Host "All Chocolatey packages installed successfully." -ForegroundColor Green
}

Write-Host ""
Write-Host "Log file: $LogFile"

Stop-Transcript
