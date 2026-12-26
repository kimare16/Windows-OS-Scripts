# Caminho para a pasta dos vídeos
$videosPath = "%USERPROFILE%\Desktop\Drive\videos"
# Caminho para guardar as imagens extraídas
$outputPath = "%USERPROFILE%\Desktop\Drive\pics"

# Cria a pasta de saída se não existir
if (!(Test-Path -Path $outputPath)) {
    New-Item -ItemType Directory -Path $outputPath
}

# Extrai a capa de cada vídeo
Get-ChildItem -Path $videosPath -Filter *.mp4 | ForEach-Object {
    $videoFile = $_.FullName
    $outputImage = "$outputPath\$($_.BaseName).jpg"

    # Usa ffmpeg para extrair uma imagem no minuto 00:00:01
    ffmpeg -i "$videoFile" -ss 00:00:01 -vframes 1 "$outputImage" -y

    Write-Output "Imagem extraída de $($_.Name) para $outputImage"
}

Write-Output "✅ Extração concluída! As imagens estão em $outputPath"
