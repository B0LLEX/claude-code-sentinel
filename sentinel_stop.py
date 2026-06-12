#!/usr/bin/env python3
# Usage: python3 sentinel_stop.py  (leser stdin JSON fra Claude Code Stop-hook)
# Stop-hook — lagrer checkpoint, oppdaterer ui_state, fletter inn lærdommer

import json, datetime, pathlib, sys

VAULT = pathlib.Path.home() / "ObsidianVault"
now   = datetime.datetime.now()
today = now.strftime("%Y-%m-%d")

# Les hook-input
try:
    data = json.loads(sys.stdin.read())
except Exception:
    data = {}

stop_reason = data.get("stop_reason", "")
if stop_reason in ("clear", "compact"):
    sys.exit(0)

# ── CHECKPOINT ────────────────────────────────────────────────────────────────
ckpt_path = VAULT / "raw" / "checkpoint.json"
ckpt_path.parent.mkdir(parents=True, exist_ok=True)
ckpt_path.write_text(json.dumps({
    "timestamp":   now.isoformat(),
    "last_op":     "session_end",
    "stop_reason": stop_reason,
}, indent=2))

# ── UI STATE ──────────────────────────────────────────────────────────────────
ui_path = VAULT / "ui_state.json"
try:
    state = json.loads(ui_path.read_text()) if ui_path.exists() else {}
except Exception:
    state = {}
state["last_op"]    = "session_end"
state["updated_at"] = now.isoformat()
ui_path.write_text(json.dumps(state, indent=2))

# ── FLETT INN PENDING LEARNINGS ───────────────────────────────────────────────
log_path = VAULT / "wiki" / "claude_learnings.md"
if log_path.exists():
    content = log_path.read_text()
    marker  = f"Siste sesjon: {today}"
    if marker not in content[:500]:
        if "Siste sesjon:" in content:
            content = content.replace("Siste sesjon:", marker, 1)
        else:
            content = f"{marker}\n\n{content}"
    pending_path = VAULT / "raw" / "pending_learnings.md"
    if pending_path.exists():
        pc = pending_path.read_text().strip()
        if pc:
            content += f"\n\n---\n\n## Ny laerdom – {today}\n\n{pc}\n"
        pending_path.unlink()
    log_path.write_text(content)
