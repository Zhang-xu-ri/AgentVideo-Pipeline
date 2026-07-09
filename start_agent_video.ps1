$launcherRoot = $PSScriptRoot
if (-not $launcherRoot) { $launcherRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }
$projectRoot = Join-Path $launcherRoot 'agent-video'
$backend = Join-Path $projectRoot 'backend'
$frontend = Join-Path $projectRoot 'frontend'
$vite = Join-Path $frontend 'node_modules\vite\bin\vite.js'
$requirements = Join-Path $backend 'requirements.txt'
$packageJson = Join-Path $frontend 'package.json'
$packageLock = Join-Path $frontend 'package-lock.json'
$logs = Join-Path $projectRoot 'logs'
$pidFile = Join-Path $logs 'agent-video-pids.txt'
$ffmpegBin = Join-Path $launcherRoot 'tools\ffmpeg\bin'
$ffmpegInstaller = Join-Path $launcherRoot 'install_ffmpeg.ps1'
$python = $null
$pythonArgs = @()
$node = $null
$npm = $null

$ffmpeg = Join-Path $ffmpegBin 'ffmpeg.exe'
$ffprobe = Join-Path $ffmpegBin 'ffprobe.exe'

function Stop-WithMessage($message) {
    Write-Host ''
    Write-Host $message -ForegroundColor Red
    Write-Host ''
    Read-Host 'Press Enter to close'
    exit 1
}

if (-not (Test-Path -LiteralPath $projectRoot)) { Stop-WithMessage "Project folder not found: $projectRoot" }
if (-not (Test-Path -LiteralPath $backend)) { Stop-WithMessage "Backend folder not found: $backend" }
if (-not (Test-Path -LiteralPath $frontend)) { Stop-WithMessage "Frontend folder not found: $frontend" }
if (-not (Test-Path -LiteralPath $requirements)) { Stop-WithMessage "Backend requirements not found: $requirements" }
if (-not (Test-Path -LiteralPath $packageJson)) { Stop-WithMessage "Frontend package.json not found: $packageJson" }

function Resolve-ToolPath($localPath, $commandName) {
    if ($localPath -and (Test-Path -LiteralPath $localPath)) { return $localPath }
    $command = Get-Command $commandName -ErrorAction SilentlyContinue
    if ($command) { return $command.Source }
    return $null
}

function Test-PythonCandidate($file, $arguments) {
    & $file @arguments -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)" 2>$null
    return $LASTEXITCODE -eq 0
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if ($pythonCommand -and (Test-PythonCandidate $pythonCommand.Source @())) {
    $python = $pythonCommand.Source
} else {
    $pyCommand = Get-Command py -ErrorAction SilentlyContinue
    if ($pyCommand -and (Test-PythonCandidate $pyCommand.Source @('-3'))) {
        $python = $pyCommand.Source
        $pythonArgs = @('-3')
    } else {
        Stop-WithMessage "Python was not found. Install Python 3.10+ and add it to PATH."
    }
}

$nodeCommand = Get-Command node -ErrorAction SilentlyContinue
if ($nodeCommand) {
    $node = $nodeCommand.Source
} else {
    Stop-WithMessage "Node.js was not found. Install Node.js 18+ and add it to PATH."
}

$npmCommand = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npmCommand) { $npmCommand = Get-Command npm -ErrorAction SilentlyContinue }
if ($npmCommand) {
    $npm = $npmCommand.Source
} else {
    Stop-WithMessage "npm was not found. Install Node.js/npm and add it to PATH."
}

function Invoke-Checked($file, $arguments, $workingDirectory, $failureMessage) {
    Push-Location $workingDirectory
    try {
        & $file @arguments
        if ($LASTEXITCODE -ne 0) { Stop-WithMessage $failureMessage }
    } finally {
        Pop-Location
    }
}

function Invoke-Python($arguments, $workingDirectory, $failureMessage) {
    Push-Location $workingDirectory
    try {
        & $python @pythonArgs @arguments
        if ($LASTEXITCODE -ne 0) { Stop-WithMessage $failureMessage }
    } finally {
        Pop-Location
    }
}

Write-Host ''
Write-Host "Using Python: $python $($pythonArgs -join ' ')" -ForegroundColor DarkGray
Write-Host "Using Node:   $node" -ForegroundColor DarkGray
Write-Host "Using npm:    $npm" -ForegroundColor DarkGray
Write-Host ''
Write-Host 'Checking backend Python packages...' -ForegroundColor Cyan
$backendCheck = @"
import re
from importlib.metadata import version

def parts(name):
    match = re.match(r"\d+(\.\d+)*", version(name))
    return tuple(int(item) for item in match.group(0).split("."))

import fastapi, uvicorn, pydantic, multipart
assert (0, 115, 0) <= parts("fastapi") < (0, 116, 0)
assert (0, 30, 0) <= parts("uvicorn") < (0, 31, 0)
assert (2, 8, 0) <= parts("pydantic") < (3, 0, 0)
"@
& $python @pythonArgs -c $backendCheck 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host 'Missing or incompatible backend packages. Installing from requirements.txt...' -ForegroundColor Yellow
    Invoke-Python -arguments @('-m', 'ensurepip', '--upgrade') -workingDirectory $backend -failureMessage 'ensurepip failed. Reinstall Python with pip enabled.'
    Invoke-Python -arguments @('-m', 'pip', 'install', '-r', $requirements) -workingDirectory $backend -failureMessage 'Backend package installation failed. Check your network and pip output above.'
} else {
    Write-Host 'Backend packages OK.' -ForegroundColor Green
}
Write-Host 'Optional ASR package faster-whisper is not installed at startup. The frontend will prompt when ASR is used.' -ForegroundColor DarkGray

Write-Host ''
Write-Host 'Checking FFmpeg...' -ForegroundColor Cyan
$resolvedFfmpeg = Resolve-ToolPath $ffmpeg 'ffmpeg'
$resolvedFfprobe = Resolve-ToolPath $ffprobe 'ffprobe'
if (-not $resolvedFfmpeg -or -not $resolvedFfprobe) {
    Write-Host 'FFmpeg or ffprobe is missing. Rendering MP4 will not work until installed.' -ForegroundColor Yellow
    if (Test-Path -LiteralPath $ffmpegInstaller) {
        $answer = Read-Host 'Press Y to install local FFmpeg now, or Enter to continue without rendering'
        if ($answer -match '^[Yy]') {
            & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $ffmpegInstaller
            $resolvedFfmpeg = Resolve-ToolPath $ffmpeg 'ffmpeg'
            $resolvedFfprobe = Resolve-ToolPath $ffprobe 'ffprobe'
        }
    } else {
        Write-Host "Installer not found: $ffmpegInstaller" -ForegroundColor DarkYellow
    }
}

if ($resolvedFfmpeg -and $resolvedFfprobe) {
    $env:AGENT_VIDEO_FFMPEG = $resolvedFfmpeg
    $env:AGENT_VIDEO_FFPROBE = $resolvedFfprobe
    Write-Host "Using FFmpeg:  $resolvedFfmpeg" -ForegroundColor Green
    Write-Host "Using ffprobe: $resolvedFfprobe" -ForegroundColor Green
} else {
    Write-Host 'Continuing without FFmpeg. The frontend will stop before render and show how to install it.' -ForegroundColor DarkYellow
}

Write-Host ''
Write-Host 'Checking frontend Node packages...' -ForegroundColor Cyan
if (-not (Test-Path -LiteralPath $vite)) {
    Write-Host 'Missing frontend packages. Installing from package.json...' -ForegroundColor Yellow
    if (Test-Path -LiteralPath $packageLock) {
        Invoke-Checked -file $npm -arguments @('ci') -workingDirectory $frontend -failureMessage 'Frontend package installation failed. Check your network and npm output above.'
    } else {
        Invoke-Checked -file $npm -arguments @('install') -workingDirectory $frontend -failureMessage 'Frontend package installation failed. Check your network and npm output above.'
    }
} else {
    Write-Host 'Frontend packages OK.' -ForegroundColor Green
}

if (-not (Test-Path -LiteralPath $logs)) { New-Item -ItemType Directory -Force -Path $logs | Out-Null }

function Stop-ServiceProcesses($processes) {
    foreach ($process in $processes) {
        if ($process -and -not $process.HasExited) {
            try {
                & taskkill.exe /PID $process.Id /T /F | Out-Null
            } catch {
                try { Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue } catch {}
            }
        }
    }
    Remove-Item -LiteralPath $pidFile -Force -ErrorAction SilentlyContinue
}

function Start-ServiceProcess($name, $file, $arguments, $workingDirectory) {
    $stdout = Join-Path $logs "$($name.ToLower())-out.log"
    $stderr = Join-Path $logs "$($name.ToLower())-err.log"
    Remove-Item -LiteralPath $stdout, $stderr -Force -ErrorAction SilentlyContinue
    Write-Host "Starting $name..." -ForegroundColor Cyan
    try {
        return Start-Process `
            -FilePath $file `
            -ArgumentList $arguments `
            -WorkingDirectory $workingDirectory `
            -WindowStyle Hidden `
            -RedirectStandardOutput $stdout `
            -RedirectStandardError $stderr `
            -PassThru
    } catch {
        Stop-WithMessage "$name failed to start: $($_.Exception.Message)"
    }
}

function Test-HttpReady($url) {
    try {
        Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 2 | Out-Null
        return $true
    } catch {
        return $false
    }
}

function Wait-HttpReady($name, $url, $process, $seconds) {
    for ($i = 0; $i -lt $seconds; $i += 1) {
        if ($process.HasExited) {
            Write-Host "$name exited early. Check logs in: $logs" -ForegroundColor Red
            return $false
        }
        if (Test-HttpReady $url) {
            Write-Host "$name is ready: $url" -ForegroundColor Green
            return $true
        }
        Start-Sleep -Seconds 1
    }
    Write-Host "$name is still starting. Check logs in: $logs" -ForegroundColor Yellow
    return $false
}

$backendArguments = @()
$backendArguments += $pythonArgs
$backendArguments += @('-m', 'uvicorn', 'app.main:app', '--host', '127.0.0.1', '--port', '8000')
$frontendArguments = @($vite, '--host', '127.0.0.1')

$backendProcess = Start-ServiceProcess -name 'Backend' -file $python -arguments $backendArguments -workingDirectory $backend
Wait-HttpReady -name 'Backend' -url 'http://127.0.0.1:8000/health' -process $backendProcess -seconds 20 | Out-Null

$frontendProcess = Start-ServiceProcess -name 'Frontend' -file $node -arguments $frontendArguments -workingDirectory $frontend
Wait-HttpReady -name 'Frontend' -url 'http://127.0.0.1:5173' -process $frontendProcess -seconds 20 | Out-Null
@($backendProcess.Id, $frontendProcess.Id) | Set-Content -LiteralPath $pidFile -Encoding ASCII

Write-Host ''
Write-Host 'Agent Video is starting...' -ForegroundColor Green
Write-Host 'Backend:  http://127.0.0.1:8000'
Write-Host 'API docs: http://127.0.0.1:8000/docs'
Write-Host 'Frontend: http://127.0.0.1:5173'
Write-Host "Logs:     $logs"
Write-Host ''
Write-Host 'Keep this window open while using the app.' -ForegroundColor Yellow
Write-Host 'Press Enter in this window to stop Backend and Frontend.' -ForegroundColor Yellow
Write-Host 'If this window was closed by mistake, run stop_agent_video.bat.' -ForegroundColor Yellow

try { Start-Process 'http://127.0.0.1:5173' } catch {}

try {
    Read-Host 'Press Enter to stop services'
} finally {
    Write-Host ''
    Write-Host 'Stopping services...' -ForegroundColor Yellow
    Stop-ServiceProcesses @($frontendProcess, $backendProcess)
    Write-Host 'Stopped.' -ForegroundColor Green
}
