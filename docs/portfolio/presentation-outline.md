# Executive and technical presentation outline

**Format:** Markdown slide narrative (no fabricated PowerPoint or screenshots)
**Duration:** ~45–60 minutes with demonstrations

Use [architecture-diagrams.md](architecture-diagrams.md) figures as visual anchors.

---

## Slide narrative

1. **Customer context** — Fictional NOVA, 48 FTE, NHS-style (not live NHS).
2. **Business challenges** — Maturity **1.15/5**, **26** blockers, **13** gaps; baseline KPI table.
3. **Current-state assessment** — M2 gate failed; evidence JSON snapshot.
4. **Enterprise target architecture** — Diagram 2; M365 centre.
5. **Microsoft 365 and security foundation** — M5–M8 simulation scope.
6. **Copilot and agent architecture** — M9–M12; zero Copilot assignments.
7. **Connected business operations** — Scenario B overview (Diagram 5).
8. **MCP and A2A interoperability** — Diagram 6; Scenario F summary.
9. **Security and human approval** — Diagram 7; M19 gate.
10. **Demonstration Scenario B** — Linked milestones; path A vs B ([scenario-b-walkthrough.md](scenario-b-walkthrough.md)).
11. **Demonstration Scenario F** — A2A + MCP live commands ([scenario-f-walkthrough.md](scenario-f-walkthrough.md)).
12. **Engineering assurance** — M20 evaluation, M21 release manifest.
13. **Operational governance** — M22 cadence, Diagram 9.
14. **Financial investment assessment** — TCO, NPV, bounded option; Diagram 10.
15. **Governed rollout recommendation** — Remediation + pilot prep only; pilot **not** authorised.
16. **Limitations and next steps** — [residual-limitations.md](residual-limitations.md), verification debt.

---

## Demo checklist (presenter)

- [ ] `export PYTHONPATH=.`
- [ ] `./scripts/portfolio-demo.sh quick`
- [ ] Show `assessment/output/current_state_report.json` maturity line
- [ ] Show Scenario B and F output `passed` flags
- [ ] Show `financial_model.json` NPV and null realised ROI

---

## What not to claim

- Live NHS deployment
- CI badge pass on public GitHub unless you verify your fork
- 100% production readiness
- Positive ROI or payback
