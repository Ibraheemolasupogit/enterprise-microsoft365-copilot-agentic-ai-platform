"""Minimal server-rendered HTML interface — stdlib only."""

from __future__ import annotations

import html
from typing import Any


def render_portal(
    *,
    message: str = "",
    result: dict[str, Any] | None = None,
    error: str = "",
    csrf_token: str = "",
    authenticated: bool = False,
) -> str:
    safe_message = html.escape(message)
    safe_error = html.escape(error)
    result_block = ""
    if result is not None:
        lines = []
        for key, value in sorted(result.items()):
            lines.append(f"{html.escape(str(key))}: {html.escape(str(value))}")
        result_block = "<pre>" + "\n".join(lines) + "</pre>"
    return f"""<!DOCTYPE html>
<html lang="en-GB">
<head>
  <meta charset="utf-8" />
  <title>NOVA Extension Portal (synthetic)</title>
</head>
<body>
  <h1>NOVA M18 Extension Portal</h1>
  <p><strong>Synthetic local application</strong> — not published to Microsoft 365.</p>
  <p>{safe_message}</p>
  <p style="color:#8b0000">{safe_error}</p>
  <h2>Authenticate</h2>
  {"<p>Synthetic session active — fixture token not rendered.</p>" if authenticated else ""}
  {"<form method=\"post\" action=\"/ui/logout\"><input type=\"hidden\" name=\"csrf_token\" value=\"" + html.escape(csrf_token) + "\" /><button type=\"submit\">End session</button></form>" if authenticated else ""}
  <form method="post" action="/ui/login">
    <label>Fixture token (login only) <input name="fixture_token" type="password" autocomplete="off" /></label>
    <button type="submit">Establish session</button>
  </form>
  <form method="post" action="/ui/analytical">
    <input type="hidden" name="csrf_token" value="{html.escape(csrf_token)}" />
    <label>Business question
      <select name="question_key">
        <option value="endpoint_compliance_position">Endpoint compliance</option>
        <option value="copilot_rollout_evidence">Copilot rollout evidence</option>
        <option value="operational_sla_at_risk">SLA at risk</option>
        <option value="procurement_commitments_attention">Procurement attention</option>
      </select>
    </label>
    <button type="submit">Run governed enquiry</button>
  </form>
  <h2>Operations dashboard (M22)</h2>
  <form method="post" action="/ui/operations">
    <input type="hidden" name="csrf_token" value="{html.escape(csrf_token)}" />
    <button type="submit">Open role-aware operations view</button>
  </form>
  <h2>Business value dashboard (M23)</h2>
  <form method="post" action="/ui/business-value">
    <input type="hidden" name="csrf_token" value="{html.escape(csrf_token)}" />
    <button type="submit">Open business value view (forecast only)</button>
  </form>
  <h2>Operational support</h2>
  <form method="post" action="/ui/support">
    <input type="hidden" name="csrf_token" value="{html.escape(csrf_token)}" />
    <label>Request type <input name="request_type" value="general" /></label>
    <button type="submit">Submit request (approval required)</button>
  </form>
  <h2>Result</h2>
  {result_block}
</body>
</html>"""