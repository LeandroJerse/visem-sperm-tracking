param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot '../../..')).Path
Set-Location -LiteralPath $projectRoot
$env:TMP = Join-Path $projectRoot 'tmp'
$env:TEMP = $env:TMP
$env:UV_CACHE_DIR = Join-Path $projectRoot 'tmp/uv-yolo-cache'
$env:YOLO_CONFIG_DIR = Join-Path $projectRoot 'tmp/ultralytics'
New-Item -ItemType Directory -Force -Path $env:YOLO_CONFIG_DIR | Out-Null
$python = Join-Path $projectRoot '.venv-yolo/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    uv venv .venv-yolo --python .venv/Scripts/python.exe
    if ($LASTEXITCODE -ne 0) { throw 'Falha ao criar ambiente YOLO' }
}
uv pip install --python $python torch==2.9.1 torchvision==0.24.1 --index-url https://download.pytorch.org/whl/cu128
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar PyTorch CUDA' }
uv pip install --python $python -r algoritmos/modernos/yolo/requirements-runtime.txt
if ($LASTEXITCODE -ne 0) { throw 'Falha ao instalar dependencias YOLO' }
if ($CheckOnly) { & $python -m scripts.modernos.yolo.treinar --check }
else { & $python -m scripts.modernos.yolo.treinar }
if ($LASTEXITCODE -ne 0) { throw 'YOLO falhou; consulte a mensagem anterior' }
