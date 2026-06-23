$ErrorActionPreference = "Stop"

$Root = $PSScriptRoot
$DevScript = Join-Path $Root "scripts\dev.ps1"

& $DevScript

$BackendUrl = "http://127.0.0.1:8100/api/health"
$FrontendUrl = "http://127.0.0.1:10003"
$Deadline = (Get-Date).AddSeconds(60)
$BackendReady = $false
$FrontendReady = $false

Write-Host "Waiting for CittaMind services..."

while ((Get-Date) -lt $Deadline -and (-not $BackendReady -or -not $FrontendReady)) {
    if (-not $BackendReady) {
        try {
            $BackendReady = (Invoke-WebRequest -UseBasicParsing $BackendUrl -TimeoutSec 2).StatusCode -eq 200
        } catch {
            $BackendReady = $false
        }
    }

    if (-not $FrontendReady) {
        try {
            $FrontendReady = (Invoke-WebRequest -UseBasicParsing $FrontendUrl -TimeoutSec 2).StatusCode -eq 200
        } catch {
            $FrontendReady = $false
        }
    }

    if (-not $BackendReady -or -not $FrontendReady) {
        Start-Sleep -Seconds 2
    }
}

if (-not $BackendReady -or -not $FrontendReady) {
    throw "CittaMind startup timed out. Run scripts\check.ps1 and retry."
}

Write-Host "CittaMind is ready."
Write-Host "Frontend: http://127.0.0.1:10003"
Write-Host "Backend:  http://127.0.0.1:8100"
