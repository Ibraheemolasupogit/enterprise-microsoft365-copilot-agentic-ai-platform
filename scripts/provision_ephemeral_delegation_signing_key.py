#!/usr/bin/env python3
"""Generate ephemeral NOVA_A2A_DELEGATION_SIGNING_KEY material for CI job boundaries.

Does not print signing material unless explicitly requested for masked shell bootstrap.
"""

from __future__ import annotations

import argparse
import os
import secrets
import sys


def generate_signing_key() -> str:
    return f"SYNTHETIC-EPHEMERAL-{secrets.token_hex(32)}"


def _shell_single_quote(value: str) -> str:
    return "'" + value.replace("'", "'\"'\"'") + "'"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--shell-snippet",
        action="store_true",
        help="Print shell lines to mask and export into GITHUB_ENV (never echoes the key alone).",
    )
    parser.add_argument(
        "--write-github-env",
        action="store_true",
        help="Append NOVA_A2A_DELEGATION_SIGNING_KEY to GITHUB_ENV without printing the value.",
    )
    args = parser.parse_args()
    key = generate_signing_key()

    if args.shell_snippet:
        quoted = _shell_single_quote(key)
        print(f"NOVA_A2A_SIGNING_MATERIAL={quoted}")
        print('echo "::add-mask::$NOVA_A2A_SIGNING_MATERIAL"')
        print('echo "NOVA_A2A_DELEGATION_SIGNING_KEY=$NOVA_A2A_SIGNING_MATERIAL" >> "$GITHUB_ENV"')
        print("unset NOVA_A2A_SIGNING_MATERIAL")
        return 0

    if args.write_github_env:
        path = os.environ.get("GITHUB_ENV", "").strip()
        if not path:
            print("GITHUB_ENV is not set", file=sys.stderr)
            return 1
        # GitHub Actions masks this directive; omit locally to avoid echoing material to terminals.
        if os.environ.get("GITHUB_ACTIONS", "").lower() == "true":
            print(f"::add-mask::{key}", file=sys.stderr)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(f"NOVA_A2A_DELEGATION_SIGNING_KEY={key}\n")
        print("Provisioned ephemeral delegation signing material for job boundary.", file=sys.stderr)
        return 0

    parser.error("Specify --shell-snippet or --write-github-env")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
