$launcherRoot = $PSScriptRoot
if (-not $launcherRoot) { $launcherRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }
$projectRoot = Join-Path $launcherRoot 'agent-video'
$logs = Join-Path $projectRoot 'logs'
$pidFile = Join-Path $logs 'agent-video-pids.txt'

Write-Host ''
Write-Host 'Stopping Agent Video services...' -ForegroundColor Yellow

if (-not (Test-Path -LiteralPath $pidFile)) {
    Write-Host "PID file not found: $pidFile" -ForegroundColor DarkYellow
    Write-Host 'Trying to stop services by ports 8000 and 5173...'
    $portPids = @()
    foreach ($port in @(8000, 5173)) {
        try {
            $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
            $portPids += $connections | Select-Object -ExpandProperty OwningProcess -Unique
        } catch {}
    }
    $pids = $portPids | Where-Object { $_ } | Select-Object -Unique
} else {
    $pids = Get-Content -LiteralPath $pidFile | Where-Object { $_ -match '^\d+$' }
}

if (-not $pids) {
    Write-Host 'No running Agent Video process was found.' -ForegroundColor Green
    exit 0
}

foreach ($pidText in $pids) {
    try {
        & taskkill.exe /PID ([int]$pidText) /T /F | Out-Null
        Write-Host "Stopped process tree: $pidText" -ForegroundColor Green
    } catch {
        Write-Host "Could not stop process: $pidText" -ForegroundColor DarkYellow
    }
}

Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
Write-Host 'Done.' -ForegroundColor Green
