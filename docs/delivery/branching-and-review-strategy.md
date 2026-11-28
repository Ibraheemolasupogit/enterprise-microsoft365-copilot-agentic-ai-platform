# Branching and review strategy

## Repository model

| Practice | Repository configuration | Requires GitHub admin |
| --- | --- | --- |
| Protected `main` | Documented requirement | Yes |
| Short-lived feature branches | Contributor practice | No |
| Pull requests with review | CONTRIBUTING.md | Yes (branch protection) |
| Required status checks | CI workflow jobs | Yes |
| CODEOWNERS | `.github/CODEOWNERS` | Yes (enforcement) |
| Conventional commits | CONTRIBUTING.md guidance | No |
| Semantic versioning / release tags | Release manifest + CHANGELOG | No (tags need write access) |
| Hotfix / emergency | `release_approval_matrix.json` change classes | Process |

## Separation of duties

- Authors must not self-approve production promotions (`forbid_self_approval` in approval matrix).
- Automated agents cannot approve production deployment (enforced in `platform_alm/approval.py`).

No remote branch protection is modified in M21 without explicit authorisation.