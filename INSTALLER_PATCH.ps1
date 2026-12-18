# A lancer depuis D:\Loadout\dev apres extraction du ZIP dans le projet.
$ErrorActionPreference = 'Stop'
if (-not (Test-Path '.git')) { throw 'Lancer depuis la racine du depot Git D:\Loadout\dev.' }
$branch = (git branch --show-current).Trim()
if ($branch -ne 'develop') { throw "Branche actuelle: $branch. Se placer sur develop d'abord (git switch develop)." }
$python = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) { throw "Python manquant : $python" }
& $python -m pip install -r requirements-studio.txt
if ($LASTEXITCODE -ne 0) { throw 'Echec installation Pillow.' }
& $python -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw 'Echec tests.' }
Write-Host ''
Write-Host 'Patch installe. Pour ouvrir le studio :' -ForegroundColor Green
Write-Host '.\.venv\Scripts\python.exe .\asset_studio.py'
