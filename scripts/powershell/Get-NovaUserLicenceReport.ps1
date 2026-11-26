#Requires -Version 5.1
<#
.SYNOPSIS
    Licence assignment report from synthetic canonical dataset (read-only).
#>
[CmdletBinding()]
param(
    [string]$CanonicalDatasetPath = (Join-Path $PSScriptRoot '..' '..' 'enterprise' 'output' 'canonical_dataset.json')
)

if (-not (Test-Path $CanonicalDatasetPath)) {
    Write-Error "Canonical dataset not found at $CanonicalDatasetPath"
    exit 1
}

$data = Get-Content $CanonicalDatasetPath -Raw | ConvertFrom-Json
$data.identity.licence_assignments | Select-Object assignment_id, sku, copilot_eligible, copilot_assigned