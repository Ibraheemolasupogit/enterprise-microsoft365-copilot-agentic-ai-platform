"""Offline Bicep compilation validation for M26."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from extensions.paths import REPO_ROOT

BICEP_MAIN = REPO_ROOT / "infrastructure" / "bicep" / "main.bicep"


def _which(cmd: str) -> str | None:
    return shutil.which(cmd)


def validate_bicep_offline() -> dict[str, Any]:
    az = _which("az")
    bicep_cli = _which("bicep")
    result: dict[str, Any] = {
        "milestone": "M26",
        "synthetic": True,
        "bicep_file": str(BICEP_MAIN.relative_to(REPO_ROOT)),
        "available": False,
        "compiler": None,
        "compiled": False,
        "exit_code": None,
        "note": "Compilation does not prove successful cloud deployment.",
    }
    if not BICEP_MAIN.is_file():
        result["failures"] = ["BICEP_MAIN_MISSING"]
        return result

    if az:
        proc = subprocess.run(
            ["az", "bicep", "build", "--file", str(BICEP_MAIN), "--stdout"],
            capture_output=True,
            text=True,
            check=False,
        )
        result["compiler"] = "az_bicep"
        result["available"] = True
        result["exit_code"] = proc.returncode
        result["compiled"] = proc.returncode == 0
        if proc.returncode != 0:
            result["stderr_tail"] = proc.stderr.strip()[-500:]
        else:
            try:
                json.loads(proc.stdout)
                result["arm_json_valid"] = True
            except json.JSONDecodeError:
                result["arm_json_valid"] = False
        return result

    if bicep_cli:
        proc = subprocess.run(
            [bicep_cli, "build", str(BICEP_MAIN), "--stdout"],
            capture_output=True,
            text=True,
            check=False,
        )
        result["compiler"] = "bicep_cli"
        result["available"] = True
        result["exit_code"] = proc.returncode
        result["compiled"] = proc.returncode == 0
        if proc.returncode != 0:
            result["stderr_tail"] = proc.stderr.strip()[-500:]
        return result

    result["failures"] = ["BICEP_COMPILER_UNAVAILABLE"]
    return result