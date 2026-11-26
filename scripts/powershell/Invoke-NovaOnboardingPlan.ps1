#Requires -Version 5.1
<#
.SYNOPSIS
    Generate employee onboarding plan (dry-run) via Python workflow — no tenant writes.
#>
[CmdletBinding(SupportsShouldProcess = $true)]
param(
    [Parameter(Mandatory = $true)]
    [ValidatePattern('^STAFF-SYN-\d{5}$')]
    [string]$EmployeeId,

    [Parameter(Mandatory = $true)]
    [string]$RequestId,

    [switch]$WhatIfOnly
)

$python = Get-Command python3 -ErrorAction SilentlyContinue
if (-not $python) {
    Write-Warning "python3 not available; PowerShell-only plan generation not implemented."
    exit 2
}

$script = @"
from m365.onboarding.workflow import OnboardingWorkflow
import json
wf = OnboardingWorkflow()
plan = wf.plan(request_id='$RequestId', employee_id='$EmployeeId', hr_approved=True, dry_run=True)
print(json.dumps(plan.to_dict(), indent=2))
"@

if ($PSCmdlet.ShouldProcess($EmployeeId, "Generate onboarding plan")) {
    & python3 -c $script
}