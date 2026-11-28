# Fresh environment quickstart

**Status:** implemented (reproducibility guide)
**Verified context:** macOS/Linux with Python 3.10+ (adjust if your `python3 --version` differs)

This guide enables a **clean local checkout** without live Microsoft 365 credentials, paid cloud services, or personal absolute paths.

---

## 1. Prerequisites

- Git
- Python 3.10 or newer
- Standard library only for core milestones; optional extra requirements for MCP/A2A SDK paths

---

## 2. Clone and enter repository

```bash
git clone <your-fork-or-mirror-url> enterprise-microsoft365-copilot-agentic-ai-platform
cd enterprise-microsoft365-copilot-agentic-ai-platform
```

Use any directory; instructions are repository-relative.

---

## 3. Virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
python -m pip install --upgrade pip
```

### Optional protocol dependencies

```bash
pip install -r integration/requirements-mcp.txt
pip install -r multi_agent/requirements-a2a.txt
pip install pytest   # for targeted reliability/security tests
```

---

## 4. PYTHONPATH

Many modules expect the repository root on `PYTHONPATH`:

```bash
export PYTHONPATH="$(pwd)${PYTHONPATH:+:${PYTHONPATH}}"
```

Or prefix per command:

```bash
PYTHONPATH=. python3 -m portfolio_assurance
```

---

## 5. Environment configuration

| Variable | Required? | Notes |
| --- | --- | --- |
| Live tenant credentials | **No** | Must not be set for default validation |
| `PYTHONPATH` | Recommended | Set to repo root |
| Cloud API keys | **No** | Foundry/LLM providers use fixtures |

**No live creds** are required for `./scripts/validate-repo.sh` through M24 portfolio gate checks.

---

## 6. Synthetic dataset validation

```bash
python3 -m enterprise.generator
python3 -m enterprise.validator
```

Canonical checksum is enforced by `portfolio_assurance` and `validate-repo.sh`.

---

## 7. Repository validation

```bash
./scripts/validate-repo.sh
```

Expect several minutes on first run. Subprocess failures should not be hidden — fix or inspect the failing module.

---

## 8. Portfolio demonstration

```bash
./scripts/portfolio-demo.sh quick
./scripts/portfolio-demo.sh evidence
PYTHONPATH=. python3 -m portfolio_assurance
```

---

## 9. Selected module commands

```bash
python3 -m assessment.engine
python3 -m m365
python3 -m copilot
PYTHONPATH=. python3 -m multi_agent
PYTHONPATH=. python3 -m extensions
```

---

## 10. Cleanup

```bash
deactivate
rm -rf .venv
```

Generated `*/output/*.json` may be regenerated; do not commit secrets. SQLite workflow databases under module data dirs are local runtime state — safe to delete for a clean re-run unless you are debugging persistence.

---

## 11. Troubleshooting

| Issue | Action |
| --- | --- |
| `ModuleNotFoundError` | Set `PYTHONPATH=.` |
| MCP/A2A import errors | Install optional requirements files |
| M4 checksum failure | Do not edit canonical `enterprise/data/` sources |
| Stale output confusion | Re-run module; check `synthetic` flags in JSON |

---

## 12. OS notes

- **PowerShell admin scripts** in docs may be reference-only if `pwsh` is not installed — not claimed as executed here.
- **GitHub Actions** workflows are structural references; remote CI execution is unverified unless you enable it on your fork with your own tokens (not required).

---

## 13. What this does not do

- Mutate a live Microsoft 365 tenant
- Purchase Copilot licences (assignments remain **zero** in model)
- Connect to NHS production systems
