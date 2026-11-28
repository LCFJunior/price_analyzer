param(
    [string]$OutputDirectory = "dist"
)

$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $ProjectRoot

$Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $Python)) {
    py -3 -m venv .venv
    $Python = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
}

& $Python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw "Falha ao atualizar o pip." }
& $Python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) { throw "Falha ao instalar dependências de build." }
$OutputPath = Join-Path $ProjectRoot $OutputDirectory
$WorkPath = Join-Path $ProjectRoot ("build\" + (Split-Path -Leaf $OutputDirectory))
& $Python -m PyInstaller --noconfirm --clean --windowed --name PriceMonitor --collect-all playwright --distpath $OutputPath --workpath $WorkPath desktop.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller falhou; o executável não foi atualizado." }
Copy-Item -LiteralPath (Join-Path $ProjectRoot ".env.example") -Destination (Join-Path $OutputPath "PriceMonitor\.env.example") -Force

Write-Host ""
Write-Host "Executável criado em: $OutputPath\PriceMonitor\PriceMonitor.exe"
