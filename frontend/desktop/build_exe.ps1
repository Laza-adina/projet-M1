$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot
python -m pip install -r requirements-build.txt
if ($LASTEXITCODE -ne 0) {
	throw "Impossible d'installer les dépendances de compilation."
}

python -m PyInstaller --noconfirm --clean --windowed --onefile --name SIGPCU --add-data "theme.qss;." main.py
if ($LASTEXITCODE -ne 0) {
	throw "La génération de SIGPCU.exe a échoué."
}

Write-Host "Application générée : $PSScriptRoot\dist\SIGPCU.exe"
