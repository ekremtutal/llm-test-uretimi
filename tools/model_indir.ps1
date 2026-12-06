# Windows CPU sürümünü ve GGUF modelini yalnız proje klasörüne indirir.
$ErrorActionPreference = 'Stop'
$modelDizini = Join-Path (Split-Path $PSScriptRoot -Parent) '.yerel-model'
New-Item -ItemType Directory -Force -Path $modelDizini | Out-Null

function Get-DogrulanmisDosya($url, $hedef, $sha) {
    if ((Test-Path -LiteralPath $hedef) -and (Get-FileHash -LiteralPath $hedef).Hash -eq $sha) { return }
    $gecici = "$hedef.indiriliyor"
    & curl.exe --fail --location --retry 2 --output $gecici $url
    if ($LASTEXITCODE -ne 0) { throw "İndirme tamamlanamadı: $url" }
    if ((Get-FileHash -LiteralPath $gecici).Hash -ne $sha) { throw "Dosya özeti uyuşmuyor: $gecici" }
    Move-Item -LiteralPath $gecici -Destination $hedef -Force
}

$arsiv = Join-Path $modelDizini 'llama.zip'
Get-DogrulanmisDosya 'https://github.com/ggml-org/llama.cpp/releases/download/b13032/llama-b13032-bin-win-cpu-x64.zip' $arsiv '04c1a3b5716e9b84843325049d6acca03e5a5ade3a8d2345f6e1546f155c1d68'
Expand-Archive -LiteralPath $arsiv -DestinationPath (Join-Path $modelDizini 'bin') -Force
Get-DogrulanmisDosya 'https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/91cad51170dc346986eccefdc2dd33a9da36ead9/qwen2.5-1.5b-instruct-q4_k_m.gguf?download=true' (Join-Path $modelDizini 'model.gguf') '6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e'
Write-Output 'Model hazır. tools/model_baslat.py ile başlatabilirsiniz.'
