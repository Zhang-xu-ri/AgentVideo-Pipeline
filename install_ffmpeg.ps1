$launcherRoot = $PSScriptRoot
if (-not $launcherRoot) { $launcherRoot = Split-Path -Parent $MyInvocation.MyCommand.Path }

$toolsRoot = Join-Path $launcherRoot 'tools'
$downloadRoot = Join-Path $toolsRoot 'downloads'
$extractRoot = Join-Path $toolsRoot 'ffmpeg-extract'
$ffmpegRoot = Join-Path $toolsRoot 'ffmpeg'
$binRoot = Join-Path $ffmpegRoot 'bin'
$zipPath = Join-Path $downloadRoot 'ffmpeg-release-essentials.zip'
$url = 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip'

function Stop-WithMessage($message) {
    Write-Host ''
    Write-Host $message -ForegroundColor Red
    Write-Host ''
    Read-Host 'Press Enter to close'
    exit 1
}

Write-Host ''
Write-Host 'Installing local FFmpeg for Agent Video...' -ForegroundColor Cyan
Write-Host "Target: $binRoot"

if ((Test-Path -LiteralPath (Join-Path $binRoot 'ffmpeg.exe')) -and (Test-Path -LiteralPath (Join-Path $binRoot 'ffprobe.exe'))) {
    Write-Host 'FFmpeg is already installed in this project.' -ForegroundColor Green
    exit 0
}

New-Item -ItemType Directory -Force -Path $downloadRoot, $extractRoot, $binRoot | Out-Null

Write-Host ''
Write-Host 'Downloading FFmpeg. This may take a few minutes...' -ForegroundColor Yellow
try {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest -Uri $url -OutFile $zipPath -UseBasicParsing
} catch {
    Stop-WithMessage "Download failed: $($_.Exception.Message)"
}

Write-Host 'Extracting FFmpeg...' -ForegroundColor Yellow
try {
    Remove-Item -LiteralPath $extractRoot -Recurse -Force -ErrorAction SilentlyContinue
    New-Item -ItemType Directory -Force -Path $extractRoot | Out-Null
    Expand-Archive -LiteralPath $zipPath -DestinationPath $extractRoot -Force
} catch {
    Stop-WithMessage "Extract failed: $($_.Exception.Message)"
}

$ffmpegExe = Get-ChildItem -LiteralPath $extractRoot -Filter ffmpeg.exe -Recurse -File | Select-Object -First 1
$ffprobeExe = Get-ChildItem -LiteralPath $extractRoot -Filter ffprobe.exe -Recurse -File | Select-Object -First 1

if (-not $ffmpegExe -or -not $ffprobeExe) {
    Stop-WithMessage 'The downloaded package did not contain ffmpeg.exe and ffprobe.exe.'
}

Copy-Item -LiteralPath $ffmpegExe.FullName -Destination (Join-Path $binRoot 'ffmpeg.exe') -Force
Copy-Item -LiteralPath $ffprobeExe.FullName -Destination (Join-Path $binRoot 'ffprobe.exe') -Force

Write-Host ''
Write-Host 'FFmpeg installed successfully.' -ForegroundColor Green
Write-Host "ffmpeg:  $(Join-Path $binRoot 'ffmpeg.exe')"
Write-Host "ffprobe: $(Join-Path $binRoot 'ffprobe.exe')"
Write-Host ''
Write-Host 'Restart start_agent_video.bat if the app is already running.' -ForegroundColor Yellow
