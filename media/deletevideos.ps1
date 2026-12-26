# Caminho do diretório onde deseja apagar os ficheiros .webm
$diretorio = "%USERPROFILE%\Downloads\mp3\90's"

# Verifica se o diretório existe
if (Test-Path $diretorio) {
    # Obtem todos os ficheiros com extensão .webm
    $ficheiros = Get-ChildItem -Path $diretorio -Filter "*.webm" -File

    # Verifica se existem ficheiros para apagar
    if ($ficheiros.Count -gt 0) {
        # Remove cada ficheiro encontrado
        foreach ($ficheiro in $ficheiros) {
            try {
                Remove-Item -Path $ficheiro.FullName -Force
                Write-Host "Apagado: $($ficheiro.FullName)" -ForegroundColor Green
            } catch {
                Write-Host "Erro ao apagar: $($ficheiro.FullName)" -ForegroundColor Red
            }
        }
    } else {
        Write-Host "Nenhum ficheiro .webm encontrado no diretório." -ForegroundColor Yellow
    }
} else {
    Write-Host "O diretório especificado não existe." -ForegroundColor Red
}
