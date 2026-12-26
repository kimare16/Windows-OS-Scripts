# Função para renomear os ficheiros de música
function Rename-MusicFiles {
    param (
        [string]$FolderPath
    )

    # Verifica se a pasta existe
    if (-Not (Test-Path $FolderPath)) {
        Write-Host "A pasta especificada não existe." -ForegroundColor Red
        return
    }

    # Lista todos os ficheiros de música na pasta
    Get-ChildItem -Path $FolderPath -Recurse -Include *.mp3, *.flac, *.wav, *.aac, *.ogg | ForEach-Object {
        $OldName = $_.BaseName
        $Extension = $_.Extension
        $OldPath = $_.FullName

        # Remove "_tagged", caracteres especiais e espaços
        $CleanName = $OldName -replace '_tagged', ''         # Remove a palavra "_tagged"
        $CleanName = $CleanName -replace '[^a-zA-Z0-9\s-]', ''  # Remove caracteres especiais
        $CleanName = $CleanName -replace '\s+', '-'           # Substitui espaços por traços

        # Cria o novo nome
        $NewName = "$CleanName$Extension"
        $NewPath = Join-Path -Path $_.DirectoryName -ChildPath $NewName

        try {
            # Renomeia o ficheiro
            Rename-Item -Path $OldPath -NewName $NewPath -ErrorAction Stop
            Write-Host "Renamed: $OldName$Extension -> $NewName" -ForegroundColor Green
        } catch {
            Write-Host "Erro ao renomear: $OldName$Extension. Ficheiro não encontrado ou em uso." -ForegroundColor Yellow
        }
    }
}

# Caminho para a pasta com as músicas
$FolderPath = Read-Host "Insere o caminho da pasta com as músicas"
Rename-MusicFiles -FolderPath $FolderPath
