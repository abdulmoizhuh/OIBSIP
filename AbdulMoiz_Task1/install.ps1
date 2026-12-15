$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path .venv\Scripts\python.exe)) { python -m venv .venv }
$py = '.\.venv\Scripts\python.exe'
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
if (!(Test-Path .env)) { Copy-Item .env.example .env }
& $py verify.py status
Write-Host 'Optional: install requirements-voice.txt and requirements-ai.txt using the same Python. Run app.py.'
