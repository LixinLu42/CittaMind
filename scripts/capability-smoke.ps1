$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$env:PYTHONPATH = $Root
$BundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"

function Resolve-Python {
    $venvPython = Join-Path $Root ".venv\Scripts\python.exe"
    if (Test-Path $venvPython) { return $venvPython }
    $cmd = Get-Command python -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    if (Test-Path $BundledPython) { return $BundledPython }
    throw "python not found"
}

Write-Host "Running capability engine smoke checks in safe sandbox mode..."

$code = @'
import asyncio

from backend.app.adapters.capability_engine.client import CapabilityEngineClient
from backend.app.config import get_settings


async def main() -> None:
    client = CapabilityEngineClient(get_settings())
    results = [
        await client.understand_image(prompt="describe image", image_url="sandbox://image"),
        await client.image_generation("workspace"),
        await client.video_generation("workflow"),
        await client.speech("status"),
        await client.music("focus"),
        await client.web_research("commercial agent platform"),
    ]
    print([item["capability"] for item in results])
    assert all(item["mode"] == "sandbox" for item in results)


asyncio.run(main())
'@

$Python = Resolve-Python
$code | & $Python -

Write-Host "Capability engine sandbox smoke checks passed."
