#!/usr/bin/env python3
# Usage: python3 sentinel_startup.py
# SessionStart hook — injects Sentinel context into Claude Code at session start

import json, datetime, os, pathlib, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sentinel_paths import vault

VAULT = vault()

now   = datetime.datetime.now()
today = now.strftime("%Y-%m-%d")
hour  = now.hour
wd    = now.weekday()  # 0=Mon ... 6=Sun

# Autonomy schedule — override via env if your rhythm differs (Mon=0).
def _env_schedule():
    import sys as _sys
    try:
        days = {int(d) for d in os.environ.get("SENTINEL_AUTO_DAYS", "1,2,3").split(",") if d.strip()}
        night_start = int(os.environ.get("SENTINEL_NIGHT_START", "20"))
        night_end = int(os.environ.get("SENTINEL_NIGHT_END", "8"))
    except ValueError:
        _sys.stderr.write("sentinel: invalid schedule env value, using defaults (AUTO_DAYS=1,2,3 NIGHT=20-8)\n")
        days, night_start, night_end = {1, 2, 3}, 20, 8
    if not days:
        _sys.stderr.write("sentinel: SENTINEL_AUTO_DAYS is empty — no autonomous days scheduled\n")
    return days, night_start, night_end

AUTO_DAYS, NIGHT_START, NIGHT_END = _env_schedule()

# ── MODE DETECTION ────────────────────────────────────────────────────────────
is_night = hour >= NIGHT_START or hour < NIGHT_END
auto_day = wd in AUTO_DAYS
if is_night or auto_day:
    mode      = "AUTO MODE"
    mode_note = "Full autonomy — run projects independently, self-optimize."
else:
    mode      = "ASSISTANT MODE"
    mode_note = "Wait for user instructions."

# ── DAILY NOTE ────────────────────────────────────────────────────────────────
daily_path = VAULT / "daily" / f"{today}.md"
if daily_path.exists():
    daily = daily_path.read_text()[:2000]
else:
    daily = "No daily note yet — created one."
    daily_path.parent.mkdir(parents=True, exist_ok=True)
    daily_path.write_text(
        f"---\n\n## Session start {now.strftime('%H:%M')}\n\nSentinel started. Ready.\n"
    )

# ── PROJECT LOG ───────────────────────────────────────────────────────────────
log_path    = VAULT / "wiki" / "project_log.md"
project_log = log_path.read_text()[:2000] if log_path.exists() else "No project_log.md found."

# ── CHECKPOINT ────────────────────────────────────────────────────────────────
ckpt_path = VAULT / "raw" / "checkpoint.json"
if ckpt_path.exists():
    try:
        ckpt      = json.loads(ckpt_path.read_text())
        last_ckpt = f"{ckpt.get('timestamp','?')} — {ckpt.get('last_op','?')}"
    except Exception:
        last_ckpt = "Error reading checkpoint."
else:
    last_ckpt = "No previous checkpoint."

# ── BATTERY ───────────────────────────────────────────────────────────────────
battery = "Unknown"
try:
    r = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=3)
    for line in r.stdout.splitlines():
        if "%" in line:
            battery = line.strip()
            break
except Exception:
    pass

# ── TEMP (no sudo — best-effort) ─────────────────────────────────────────────
temp = "Unavailable"
try:
    r = subprocess.run(
        ["bash", "-c", "which osx-cpu-temp >/dev/null 2>&1 && osx-cpu-temp || sysctl -n machdep.xcpm.cpu_thermal_level 2>/dev/null"],
        capture_output=True, text=True, timeout=3
    )
    if r.stdout.strip():
        temp = r.stdout.strip()
except Exception:
    pass

# ── LOOP DETECTION: check error_report.log ───────────────────────────────────
err_path   = VAULT / "raw" / "error_report.log"
error_note = ""
if err_path.exists():
    lines = err_path.read_text().splitlines()
    if lines:
        error_note = f"\nLAST ERROR: {lines[-1]}"

# ── CONTEXT BLOCK (injected into Claude) ──────────────────────────────────────
context = f"""╔══════════════════════════════════════════╗
║  SENTINEL v2.0 — {now.strftime('%Y-%m-%d %H:%M')}          ║
╚══════════════════════════════════════════╝
MODE    : {mode}
INFO    : {mode_note}
BATTERY : {battery}
TEMP    : {temp}
LAST    : {last_ckpt}{error_note}

── DAILY NOTE ({today}) ──────────────────
{daily.strip()}

── PROJECT LOG (open tasks) ──────────────
{project_log.strip()}
""".strip()

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": context
    }
}))
