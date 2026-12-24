<#
.SYNOPSIS
    One-Click Windows VPS / Local PC Daily Task Scheduler Installer for Content Factory.
.USAGE
    powershell -ExecutionPolicy Bypass -File deploy\setup_windows_scheduler.ps1 -RunHour 8 -RunMinute 0
#>
param(
    [int]$RunHour = 8,
    [int]$RunMinute = 0,
    [switch]$ForceCpu,
    [switch]$Remove
)

$ErrorActionPreference = "Stop"
$TaskName = "ContentFactoryDaily4Channels"
$FactoryDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PythonExe = (Get-Command python -ErrorAction Stop).Source

if ($Remove) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false -ErrorAction SilentlyContinue
    Write-Host "Removed scheduled task: $TaskName" -ForegroundColor Yellow
    exit 0
}

Write-Host "=== Running Content Factory Readiness Check ===" -ForegroundColor Cyan
$dryArgs = @((Join-Path $FactoryDir "daily_factory.py"), "--dry-run")
if ($ForceCpu) { $dryArgs += "--cpu" }
& $PythonExe @dryArgs
if ($LASTEXITCODE -ne 0) {
    throw "Readiness check failed! Install dependencies first: pip install -r requirements.txt"
}

$runTime = "{0:D2}:{1:D2}" -f $RunHour, $RunMinute
$argLine = "-u `"$FactoryDir\daily_factory.py`" --move --publish --keep-days 14"
if ($ForceCpu) { $argLine += " --cpu" }

$Action   = New-ScheduledTaskAction -Execute $PythonExe -Argument $argLine -WorkingDirectory $FactoryDir
$Trigger  = New-ScheduledTaskTrigger -Daily -At $runTime
$Settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -ExecutionTimeLimit (New-TimeSpan -Hours 2)

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $Action `
    -Trigger $Trigger `
    -Settings $Settings `
    -Description "Automated 4-Channel Daily Short-Form Content Factory (Physics, Bar Race, Daily English, Mystery Quiz)" `
    -Force | Out-Null

Write-Host ""
Write-Host "DONE! Windows Scheduled Task installed:" -ForegroundColor Green
Write-Host "  Task Name : $TaskName"
Write-Host "  Schedule  : Daily at $runTime"
Write-Host "  Output    : $FactoryDir\output\daily_ready\YYYY-MM-DD\"
Write-Host "  Test Now  : Start-ScheduledTask -TaskName $TaskName"
Write-Host "  Remove    : powershell -ExecutionPolicy Bypass -File deploy\setup_windows_scheduler.ps1 -Remove"
