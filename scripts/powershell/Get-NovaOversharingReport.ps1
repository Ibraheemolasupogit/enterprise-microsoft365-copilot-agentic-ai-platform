#Requires -Version 7.0
<#
.SYNOPSIS
  Design-only helper — lists M8 oversharing assessment output paths (no live SharePoint calls).
#>
[CmdletBinding()]
param(
    [string]$RepoRoot = (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
)

$reportPath = Join-Path $RepoRoot "defender/output/oversharing_assessment_report.json"
if (-not (Test-Path -LiteralPath $reportPath)) {
    Write-Warning "Run python3 -m defender first. Expected: $reportPath"
    exit 1
}

Get-Content -LiteralPath $reportPath -Raw | Write-Output