#Requires -Version 5.1
<#
.SYNOPSIS
    Read-only tenant inventory via Microsoft Graph (live) or local JSON (mock).
.DESCRIPTION
    Default mode is Mock — reads enterprise/output/m365_inventory_report.json.
    Live mode requires -LiveGraph and NOVA_M365_LIVE_ENABLED=true. Write operations disabled.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [ValidateSet('Mock', 'Live')]
    [string]$Mode = 'Mock',

    [switch]$LiveGraph
)

if ($PSCmdlet.ShouldProcess("Tenant inventory", "Report generation")) {
    if ($Mode -eq 'Live' -or $LiveGraph) {
        if ($env:NOVA_M365_LIVE_ENABLED -ne 'true') {
            Write-Error "Live Graph disabled. Set NOVA_M365_LIVE_ENABLED=true only with IG approval."
            exit 1
        }
        Write-Error "Live Graph inventory not implemented in M5. Use -Mode Mock."
        exit 1
    }

    $reportPath = Join-Path $PSScriptRoot '..' '..' 'm365' 'output' 'm365_inventory_report.json'
    if (-not (Test-Path $reportPath)) {
        Write-Error "Run python3 -m m365 first to generate $reportPath"
        exit 1
    }
    Get-Content $reportPath -Raw | ConvertFrom-Json | ConvertTo-Json -Depth 8
}