$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $taskRoot
try {
    $taskPython = Join-Path $taskRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $taskPython)) {
        throw 'Create .venv and install the development dependencies first; see README.md.'
    }
    & $taskPython -m PyInstaller --noconfirm --clean --windowed --onedir --name EdgeIconController `
        --icon src/edgedock/assets/edge-icon-controller.ico `
        --add-data 'src/edgedock/assets;edgedock/assets' `
        --paths src scripts/launcher.py
    if ($LASTEXITCODE -ne 0) { throw 'PyInstaller build failed.' }
    Copy-Item -LiteralPath LICENSE,THIRD_PARTY_NOTICES.md -Destination dist/EdgeIconController
    Copy-Item -LiteralPath README.md,README.ko.md -Destination dist/EdgeIconController
    & $taskPython scripts/package_notices.py
    if ($LASTEXITCODE -ne 0) { throw 'Dependency notices could not be packaged.' }
    Copy-Item -Path 'licenses\*' -Destination dist/EdgeIconController/licenses -Force
    Copy-Item -LiteralPath docs -Destination dist/EdgeIconController/docs -Recurse -Force
    # Keep script text ASCII-compatible with Windows PowerShell 5.1's encoding.
    $taskManualDirectory = Join-Path $taskRoot 'output/pdf'
    if (Test-Path -LiteralPath $taskManualDirectory) {
        Get-ChildItem -LiteralPath $taskManualDirectory -File -Filter 'Edge Icon Controller *.pdf' | ForEach-Object {
            Copy-Item -LiteralPath $_.FullName -Destination dist/EdgeIconController/docs -Force
        }
    }
    Compress-Archive -Path dist/EdgeIconController -DestinationPath dist/Edge-Icon-Controller-0.1.0-windows-x64.zip -Force
} finally {
    Pop-Location
}
