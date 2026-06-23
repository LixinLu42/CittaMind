$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$SourceCcMini = "F:\code\cc-mini-main"
$VendorCcMini = Join-Path $Root "vendor\cc-mini"
$EnvFile = Join-Path $Root ".env"
$EnvExample = Join-Path $Root ".env.example"
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$BundledNode = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
$BundledPnpm = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\pnpm\bin\pnpm.cjs"

function Normalize-PathEnvironment {
    $pathValue = [System.Environment]::GetEnvironmentVariable("Path", "Process")
    if (-not $pathValue) {
        $pathValue = [System.Environment]::GetEnvironmentVariable("PATH", "Process")
    }
    if (Test-Path $BundledNode) {
        $pathValue = "$(Split-Path $BundledNode);$pathValue"
    }
    [System.Environment]::SetEnvironmentVariable("PATH", $null, "Process")
    [System.Environment]::SetEnvironmentVariable("Path", $pathValue, "Process")
}

function Resolve-Python {
    $venvPython = Join-Path $Root ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) { return $venvPython }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    if (Test-Path $BundledPython) { return $BundledPython }
    throw "python not found"
}

function Resolve-PnpmCommand {
    $cmd = Get-Command pnpm -ErrorAction SilentlyContinue
    if ($cmd) { return @($cmd.Source) }
    if ((Test-Path $BundledNode) -and (Test-Path $BundledPnpm)) { return @($BundledNode, $BundledPnpm) }
    throw "pnpm not found"
}

function Test-ServiceReady {
    param([string]$Url)

    try {
        return (Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 2).StatusCode -eq 200
    } catch {
        return $false
    }
}

function Copy-CcMiniVendor {
    if (Test-Path $VendorCcMini) {
        return
    }

    if (-not (Test-Path $SourceCcMini)) {
        throw "Local runtime source path not found."
    }

    New-Item -ItemType Directory -Force -Path $VendorCcMini | Out-Null
    $excludeDirs = @(".git", "__pycache__", ".venv", "venv", "node_modules", "dist", "build", ".pytest_cache", ".mypy_cache", ".ruff_cache")
    $excludeFiles = @("*.log", "*.tmp", "*.cache")

    & robocopy $SourceCcMini $VendorCcMini /E /XD $excludeDirs /XF $excludeFiles /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -gt 7) {
        throw "Failed to copy local runtime. robocopy exit code: $LASTEXITCODE"
    }
}

if (-not (Test-Path $EnvFile)) {
    Copy-Item -LiteralPath $EnvExample -Destination $EnvFile
    Write-Host "Created local .env from .env.example"
}

Copy-CcMiniVendor
Normalize-PathEnvironment

$BackendHost = if ($env:BACKEND_HOST) { $env:BACKEND_HOST } else { "127.0.0.1" }
$BackendPort = if ($env:BACKEND_PORT) { $env:BACKEND_PORT } else { "8100" }
$FrontendPort = if ($env:FRONTEND_PORT) { $env:FRONTEND_PORT } else { "10003" }
$Python = Resolve-Python
$PnpmCommand = Resolve-PnpmCommand
$PnpmExe = $PnpmCommand[0]
$PnpmArgs = @()
if ($PnpmCommand.Count -gt 1) {
    $PnpmArgs += $PnpmCommand[1]
}

Write-Host "Backend:  http://$BackendHost`:$BackendPort"
Write-Host "Frontend: http://127.0.0.1:$FrontendPort"

$backendCommand = "cd `"$Root`"; `"$Python`" -m uvicorn backend.app.main:app --host $BackendHost --port $BackendPort --reload"
$frontendCommand = "cd `"$Root`"; `"$PnpmExe`" $($PnpmArgs -join ' ') --filter @cittamind/frontend exec next dev --hostname 127.0.0.1 --port $FrontendPort"

if (Test-ServiceReady "http://$BackendHost`:$BackendPort/api/health") {
    Write-Host "Backend is already running."
} else {
    Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", $backendCommand
}

if (Test-ServiceReady "http://127.0.0.1:$FrontendPort") {
    Write-Host "Frontend is already running."
} else {
    Start-Process powershell -WindowStyle Hidden -ArgumentList "-NoExit", "-Command", $frontendCommand
}
