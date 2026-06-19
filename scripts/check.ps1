$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$SourceCcMini = "F:\code\cc-mini-main"
$ExpectedSourceDigest = "718b840b223d51c78c2cca902174e21d03ff479e2873f2e7fdc68b1ef021ef92"
$SafeRoot = ($Root -replace "\\", "/")
$Failures = New-Object System.Collections.Generic.List[string]
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$BundledNode = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\bin\node.exe"
$BundledPnpm = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\node\node_modules\pnpm\bin\pnpm.cjs"
if (Test-Path $BundledNode) {
    $env:PATH = "$(Split-Path $BundledNode);$env:PATH"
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

function Add-Check {
    param(
        [string]$Name,
        [bool]$Ok,
        [string]$Detail = ""
    )

    $status = if ($Ok) { "PASS" } else { "FAIL" }
    if ($Detail) {
        Write-Host "[$status] $Name - $Detail"
    } else {
        Write-Host "[$status] $Name"
    }

    if (-not $Ok) {
        $Failures.Add($Name) | Out-Null
    }
}

function Test-RequiredFile {
    param([string]$Path)
    $fullPath = Join-Path $Root $Path
    Add-Check $Path (Test-Path $fullPath)
}

function Get-TreeDigest {
    param([string]$Path)

    $excludeDirs = @(".git", "__pycache__", ".venv", "venv", "node_modules", "dist", "build", ".pytest_cache", ".mypy_cache", ".ruff_cache")
    $files = Get-ChildItem -Path $Path -Force -Recurse -File | Where-Object {
        $relativeParts = $_.FullName.Substring($Path.Length).TrimStart("\") -split "[\\/]"
        -not ($relativeParts | Where-Object { $excludeDirs -contains $_ })
    } | Sort-Object FullName

    $lines = foreach ($file in $files) {
        $relative = $file.FullName.Substring($Path.Length).TrimStart("\").Replace("\", "/")
        $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $file.FullName).Hash.ToLowerInvariant()
        "$relative`t$hash"
    }

    $text = $lines -join "`n"
    $sha256 = [System.Security.Cryptography.SHA256]::Create()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($text)
    $digest = $sha256.ComputeHash($bytes)
    return ([System.BitConverter]::ToString($digest) -replace "-", "").ToLowerInvariant()
}

Write-Host "CittaMind check starting..."

$requiredFiles = @(
    "README.md",
    ".env.example",
    ".gitignore",
    "package.json",
    "pnpm-workspace.yaml",
    "docs\architecture.md",
    "docs\roadmap.md",
    "docs\runtime-integration.md",
    "docs\capability-token-plan.md",
    "frontend\package.json",
    "frontend\src\app\page.tsx",
    "backend\app\main.py",
    "backend\app\adapters\engineering_runtime\client.py",
    "backend\app\adapters\capability_engine\client.py",
    "integration\runtime_wrapper\runner.py",
    "patches\runtime\README.md"
)

foreach ($file in $requiredFiles) {
    Test-RequiredFile $file
}

Add-Check "local runtime copy exists" (Test-Path (Join-Path $Root "vendor\cc-mini"))

if (Test-Path $SourceCcMini) {
    $actualDigest = Get-TreeDigest $SourceCcMini
    Add-Check "source runtime unchanged" ($actualDigest -eq $ExpectedSourceDigest) "digest=$actualDigest"
} else {
    Add-Check "source runtime unchanged" $false "source path missing"
}

$env:PYTHONPATH = $Root
$Python = Resolve-Python
$PnpmCommand = Resolve-PnpmCommand
$PnpmExe = $PnpmCommand[0]
$PnpmScript = if ($PnpmCommand.Count -gt 1) { $PnpmCommand[1] } else { $null }
try {
    & $Python -c "from backend.app.config import get_settings; from backend.app.agent_runtime.runtime import AgentRuntime; print('backend import ok')" | Out-Null
    Add-Check "backend Python basic import" ($LASTEXITCODE -eq 0)
} catch {
    Add-Check "backend Python basic import" $false $_.Exception.Message
}

$frontendPath = Join-Path $Root "frontend"
if (Test-Path (Join-Path $frontendPath "node_modules")) {
    if ($PnpmScript) {
        & $PnpmExe $PnpmScript --filter @cittamind/frontend typecheck
    } else {
        & $PnpmExe --filter @cittamind/frontend typecheck
    }
    Add-Check "frontend TypeScript" ($LASTEXITCODE -eq 0)
} else {
    Add-Check "frontend TypeScript" $false "frontend/node_modules missing; run pnpm install"
}

try {
    & git -c "safe.directory=$SafeRoot" -C $Root ls-files --error-unmatch .env 2>$null | Out-Null
    Add-Check ".env is not tracked by git" $false ".env is tracked"
} catch {
    Add-Check ".env is not tracked by git" $true
}

if ($Failures.Count -gt 0) {
    Write-Host "Checks failed: $($Failures -join ', ')"
    exit 1
}

Write-Host "All checks passed."
