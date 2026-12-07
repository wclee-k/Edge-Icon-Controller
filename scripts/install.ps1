# Per-user installation; does not require elevation or enable automatic startup.
$ErrorActionPreference = 'Stop'
$taskRoot = Split-Path -Parent $PSScriptRoot
$taskSource = Join-Path $taskRoot 'dist\EdgeIconController'
$taskDestination = Join-Path $env:LOCALAPPDATA 'Programs\Edge Icon Controller'
$taskLegacyDestination = Join-Path $env:LOCALAPPDATA 'Programs\EdgeDock'
if (Test-Path -LiteralPath (Join-Path $taskLegacyDestination 'EdgeDock.exe')) { $taskDestination = $taskLegacyDestination }
$taskExe = Join-Path $taskDestination 'EdgeIconController.exe'
if (-not (Test-Path -LiteralPath (Join-Path $taskSource 'EdgeIconController.exe'))) {
    throw 'Build Edge Icon Controller first with scripts/build.ps1.'
}
$taskRunning = Get-Process -Name EdgeDock,EdgeIconController -ErrorAction SilentlyContinue | Where-Object { $_.Path -in @($taskExe, (Join-Path $taskDestination 'EdgeDock.exe')) }
if ($taskRunning) { throw 'Quit Edge Icon Controller from its tray menu before updating.' }
New-Item -ItemType Directory -Path $taskDestination -Force | Out-Null
Copy-Item -Path (Join-Path $taskSource '*') -Destination $taskDestination -Recurse -Force
$taskLegacyExe = Join-Path $taskDestination 'EdgeDock.exe'
$taskRunKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run'
$taskStartupCommand = Get-ItemPropertyValue -LiteralPath $taskRunKey -Name EdgeDock -ErrorAction SilentlyContinue
if ($taskStartupCommand -in @($taskLegacyExe, ('"' + $taskLegacyExe + '"'))) {
    Set-ItemProperty -LiteralPath $taskRunKey -Name EdgeDock -Value ('"' + $taskExe + '"')
}
if (Test-Path -LiteralPath $taskLegacyExe) { Remove-Item -LiteralPath $taskLegacyExe }
$taskShell = New-Object -ComObject WScript.Shell
foreach ($taskFolder in @((Join-Path ([Environment]::GetFolderPath('StartMenu')) 'Programs'))) {
    $taskLink = $taskShell.CreateShortcut((Join-Path $taskFolder 'Edge Icon Controller.lnk'))
    $taskLink.TargetPath = $taskExe
    $taskLink.Arguments = '--settings'
    $taskLink.WorkingDirectory = $taskDestination
    $taskLink.Description = 'Edge Icon Controller'
    $taskLink.Save()
    foreach ($taskLegacyName in @('엣지독 설정.lnk','EdgeDock Settings.lnk')) {
        $taskLegacyLink = Join-Path $taskFolder $taskLegacyName
        if (Test-Path -LiteralPath $taskLegacyLink) { Remove-Item -LiteralPath $taskLegacyLink }
    }
}
Write-Output "Installed: $taskExe"
Start-Process -FilePath $taskExe -ArgumentList '--settings' -WindowStyle Normal
