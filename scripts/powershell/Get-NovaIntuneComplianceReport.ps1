#Requires -Version 5.1
<#
.SYNOPSIS
    NOVA synthetic Intune compliance inventory report (local/mock-first).

.DESCRIPTION
    Reads enterprise/output/canonical_dataset.json and intune/data/device_overlays.json
    when present; emits a summary object suitable for CI or manual inspection.
    Does not call Microsoft Graph unless NOVA_USE_LIVE_GRAPH is explicitly set (not supported in M7).
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$canonicalPath = Join-Path $RepoRoot 'enterprise/output/canonical_dataset.json'
$overlayPath = Join-Path $RepoRoot 'intune/data/device_overlays.json'

if (-not (Test-Path -LiteralPath $canonicalPath)) {
    throw "Canonical dataset not found: $canonicalPath"
}

$dataset = Get-Content -LiteralPath $canonicalPath -Raw | ConvertFrom-Json
$overlays = @{}
if (Test-Path -LiteralPath $overlayPath) {
    $overlayJson = Get-Content -LiteralPath $overlayPath -Raw | ConvertFrom-Json
    $overlays = $overlayJson.devices
}

$devices = @($dataset.digital_workplace.devices)
$summary = [ordered]@{
    synthetic           = $true
    generated_at_utc    = (Get-Date).ToUniversalTime().ToString('o')
    device_count        = $devices.Count
    non_compliant_count = @($devices | Where-Object { $_.compliance_state -eq 'non_compliant' }).Count
    managed_count       = @($devices | Where-Object { $_.managed_by_intune -eq $true }).Count
    scenario_b_device   = 'DEV-SYN-00007'
    overlay_applied     = ($null -ne $overlays.'DEV-SYN-00007')
    disclaimer          = 'Simulated report — not live Intune export.'
}

Write-Output $summary