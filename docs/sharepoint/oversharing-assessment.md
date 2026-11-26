# SharePoint Oversharing Assessment (M8)

**Status:** tested simulation

## Checks

- Excessive permissions (`everyone_link`, broad groups)
- Anonymous sharing links
- Inappropriate external guest access
- Sensitive documents exposed to broad groups
- Missing classifications
- Orphaned resource ownership

Engine: `sharepoint/oversharing/engine.py`. Overlays: `sharepoint/data/permission_overlays.json`.

## Remediation register

Findings produce prioritised recommendations with `authorized_execution: false`. Permission changes require human IG approval and are not executed in M8.