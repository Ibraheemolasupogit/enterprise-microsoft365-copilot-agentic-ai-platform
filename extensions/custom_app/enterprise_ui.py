"""Enterprise browser UI for M26 agent workspace — stdlib templates only."""

from __future__ import annotations

import html
import json
from typing import Any


def _esc(value: Any) -> str:
    return html.escape(str(value))


def render_enterprise_shell(
    *,
    environment_label: str,
    runtime_mode: str,
    authenticated: bool,
    employee_id: str | None,
    role_id: str | None,
    csrf_token: str,
    active_section: str,
    message: str = "",
    error: str = "",
    chat_reply: str = "",
    trace_rows: list[dict[str, str]] | None = None,
    approvals: list[dict[str, Any]] | None = None,
    health: dict[str, Any] | None = None,
    extra_result: dict[str, Any] | None = None,
) -> str:
    trace_rows = trace_rows or []
    approvals = approvals or []
    nav_items = [
        ("overview", "Overview"),
        ("agent", "Agent workspace"),
        ("approvals", "Human approval"),
        ("operations", "Operations"),
        ("business", "Business value"),
    ]
    nav_html = []
    for key, label in nav_items:
        cls = "active" if key == active_section else ""
        nav_html.append(f'<a class="{cls}" href="/ui?section={key}">{_esc(label)}</a>')

    auth_block = ""
    if authenticated:
        auth_block = (
            f"<p class=\"status-ok\">Signed in as {_esc(employee_id or 'unknown')} "
            f"({_esc(role_id or 'unmapped')})</p>"
            f"<form method=\"post\" action=\"/ui/logout\">"
            f"<input type=\"hidden\" name=\"csrf_token\" value=\"{_esc(csrf_token)}\" />"
            f"<button type=\"submit\">End session</button></form>"
        )
    elif runtime_mode == "local":
        auth_block = (
            f"<form method=\"post\" action=\"/ui/login\">"
            f"<label>Fixture token (local only) "
            f"<input name=\"fixture_token\" type=\"password\" autocomplete=\"off\" /></label>"
            f"<button type=\"submit\">Establish session</button></form>"
        )
    else:
        auth_block = "<p class=\"status-warn\">Cloud mode requires Microsoft Entra authentication at ingress.</p>"

    trace_block = ""
    if trace_rows:
        rows = "".join(
            f"<tr><td>{_esc(r.get('phase', ''))}</td><td><code>{_esc(r.get('detail', ''))}</code></td></tr>"
            for r in trace_rows
        )
        trace_block = f"<h3>Execution trace</h3><table class=\"trace\"><thead><tr><th>Phase</th><th>Detail</th></tr></thead><tbody>{rows}</tbody></table>"

    approval_block = ""
    if active_section == "approvals":
        if approvals:
            items = []
            for row in approvals:
                items.append(
                    f"<li><strong>{_esc(row.get('approval_id'))}</strong> — "
                    f"requester {_esc(row.get('requester_employee_id'))} "
                    f"(fingerprint <code>{_esc((row.get('fingerprint') or '')[:16])}…</code>)</li>"
                )
            approval_block = "<ul>" + "".join(items) + "</ul>"
        else:
            approval_block = "<p>No pending approvals in runtime state.</p>"
        if authenticated:
            approval_block += (
                f"<form method=\"post\" action=\"/ui/approval-decide\">"
                f"<input type=\"hidden\" name=\"csrf_token\" value=\"{_esc(csrf_token)}\" />"
                f"<label>Approval ID <input name=\"approval_id\" required /></label>"
                f"<label>Fingerprint <input name=\"fingerprint\" required /></label>"
                f"<label>Decision <select name=\"decision\"><option value=\"approve\">Approve</option>"
                f"<option value=\"reject\">Reject</option></select></label>"
                f"<button type=\"submit\">Submit decision</button></form>"
                f"<p class=\"hint\">Approver authority is bound to your authenticated identity — UI cannot elevate privileges.</p>"
            )

    agent_block = ""
    if active_section == "agent" and authenticated:
        agent_block = (
            f"<form method=\"post\" action=\"/ui/agent\">"
            f"<input type=\"hidden\" name=\"csrf_token\" value=\"{_esc(csrf_token)}\" />"
            f"<label>Request<textarea name=\"message\" rows=\"4\" cols=\"60\" required "
            f"placeholder=\"e.g. What is the compliance status of my assigned device?\"></textarea></label>"
            f"<button type=\"submit\">Submit to Operations Concierge</button></form>"
            f"<p class=\"hint\">Responses use deterministic governed orchestration unless labelled otherwise.</p>"
        )
        if chat_reply:
            agent_block += f"<div class=\"chat-reply\"><strong>Agent</strong><p>{_esc(chat_reply)}</p></div>"
        agent_block += trace_block

    health_block = ""
    if health:
        health_block = f"<pre class=\"health\">{_esc(json.dumps(health, indent=2, sort_keys=True))}</pre>"

    extra = ""
    if extra_result:
        extra = f"<pre>{_esc(json.dumps(extra_result, indent=2, sort_keys=True)[:4000])}</pre>"

    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>NOVA Healthcare — Enterprise Agent Workspace</title>
  <style>
    :root {{ font-family: "Segoe UI", system-ui, sans-serif; color: #1a1a1a; }}
    * {{ margin: 0; padding: 0; box-sizing: border-box; }}
    body {{ max-width: 1100px; margin: 0 auto; padding: 1.5rem; background: #f6f8fa; }}
    header {{ background: #0b3d4a; color: #fff; padding: 1rem 1.25rem; border-radius: 6px; margin-bottom: 1rem; }}
    header h1 {{ font-size: 1.35rem; margin: 0 0 0.35rem; }}
    .badge {{ display: inline-block; background: #e8f4f8; color: #0b3d4a; padding: 0.15rem 0.5rem;
      border-radius: 4px; font-size: 0.8rem; margin-right: 0.35rem; }}
    nav {{ display: flex; gap: 0.75rem; flex-wrap: wrap; margin: 1rem 0; }}
    nav a {{ text-decoration: none; color: #0b3d4a; padding: 0.35rem 0.6rem; border-radius: 4px;
      background: #fff; border: 1px solid #c9d6df; }}
    nav a.active {{ background: #0b3d4a; color: #fff; }}
    main {{ background: #fff; padding: 1.25rem; border-radius: 6px; border: 1px solid #dde3e8; }}
    .status-ok {{ color: #0d6b34; }}
    .status-warn {{ color: #8b5a00; }}
    .hint {{ font-size: 0.9rem; color: #555; }}
    table.trace {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; }}
    table.trace th, table.trace td {{ border: 1px solid #ddd; padding: 0.35rem; vertical-align: top; }}
    .chat-reply {{ background: #f0f7ff; padding: 0.75rem; border-radius: 4px; margin-top: 1rem; }}
    .error {{ color: #8b0000; }}
  </style>
</head>
<body>
  <header>
    <h1>NOVA Healthcare Services</h1>
    <p>Enterprise operations workspace · <span class="badge">Synthetic data</span>
    <span class="badge">{_esc(environment_label)}</span>
    <span class="badge">Mode: {_esc(runtime_mode)}</span></p>
    <p class="hint">NOVA M18 Extension Portal — evolved enterprise workspace (not published to Microsoft 365).</p>
  </header>
  <nav>{"".join(nav_html)}</nav>
  <main>
    <section id="auth">{auth_block}</section>
    <p>{_esc(message)}</p>
    <p class="error">{_esc(error)}</p>
    {agent_block}
    {approval_block if active_section == "approvals" else ""}
    {health_block if active_section == "overview" else ""}
    {extra}
  </main>
</body>
</html>"""