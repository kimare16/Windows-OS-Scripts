# Caminho da pasta principal
$sourceFolder = "%USERPROFILE%\Desktop\Drive"

# Caminho da pasta MP3
$destinationFolder = "%USERPROFILE%\Desktop\Drive\MP3"

# Verifica se a pasta MP3 existe, senão cria
if (-not (Test-Path -Path $destinationFolder)) {
    New-Item -ItemType Directory -Path $destinationFolder
}

# Move todos os ficheiros .mp3
Get-ChildItem -Path $sourceFolder -Filter *.mp3 | ForEach-Object {
    Move-Item $_.FullName -Destination $destinationFolder
}

Write-Output "Todos os ficheiros MP3 foram movidos para a pasta MP3. 🎵✨"
