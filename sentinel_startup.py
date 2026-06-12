#!/usr/bin/env python3
# Usage: python3 sentinel_startup.py
# SessionStart hook — injiserer Sentinel-kontekst i Claude Code ved sesjonstart

import json, datetime, pathlib, subprocess, sys

VAULT = pathlib.Path.home() / "ObsidianVault"
now   = datetime.datetime.now()
today = now.strftime("%Y-%m-%d")
hour  = now.hour
wd    = now.weekday()  # 0=Man … 6=Søn

# ── MODUSDETEKSJON ────────────────────────────────────────────────────────────
is_night = hour >= 20 or hour < 8
auto_day = wd in (1, 2, 3)          # Tir, Ons, Tor
if is_night or auto_day:
    mode      = "AUTO-MODUS"
    mode_note = "Full autonomi — kjør prosjekter selvstendig, hent ideer, selv-optimalisering."
else:
    mode      = "BRUKER-MODUS"
    mode_note = "Assistent-modus — vent på instruksjoner fra bruker."

# ── DAGLIG NOTAT ──────────────────────────────────────────────────────────────
daily_path = VAULT / "daily" / f"{today}.md"
if daily_path.exists():
    daily = daily_path.read_text()[:2000]
else:
    daily = "Ingen daglig notat ennå — opprett med sesjonlogg."
    daily_path.parent.mkdir(parents=True, exist_ok=True)
    daily_path.write_text(
        f"---\n\n## Sesjonstart {now.strftime('%H:%M')}\n\nSentinel startet. Klar.\n"
    )

# ── PROJECT LOG ───────────────────────────────────────────────────────────────
log_path    = VAULT / "wiki" / "project_log.md"
project_log = log_path.read_text()[:2000] if log_path.exists() else "Ingen project_log.md funnet."

# ── CHECKPOINT ────────────────────────────────────────────────────────────────
ckpt_path = VAULT / "raw" / "checkpoint.json"
if ckpt_path.exists():
    try:
        ckpt      = json.loads(ckpt_path.read_text())
        last_ckpt = f"{ckpt.get('timestamp','?')} — {ckpt.get('last_op','?')}"
    except Exception:
        last_ckpt = "Feil ved lesing av checkpoint."
else:
    last_ckpt = "Ingen tidligere checkpoint."

# ── BATTERI ───────────────────────────────────────────────────────────────────
battery = "Ukjent"
try:
    r = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=3)
    for line in r.stdout.splitlines():
        if "%" in line:
            battery = line.strip()
            break
except Exception:
    pass

# ── TEMP (uten sudo — best-effort) ───────────────────────────────────────────
temp = "Utilgjengelig"
try:
    r = subprocess.run(
        ["bash", "-c", "which osx-cpu-temp >/dev/null 2>&1 && osx-cpu-temp || sysctl -n machdep.xcpm.cpu_thermal_level 2>/dev/null"],
        capture_output=True, text=True, timeout=3
    )
    if r.stdout.strip():
        temp = r.stdout.strip()
except Exception:
    pass

# ── LOOP-DETEKSJON: sjekk error_report.log ───────────────────────────────────
err_path  = VAULT / "raw" / "error_report.log"
error_note = ""
if err_path.exists():
    lines = err_path.read_text().splitlines()
    if lines:
        error_note = f"\n⚠️  SISTE FEIL: {lines[-1]}"

# ── KONTEKST-BLOKK (injiseres i Claude) ──────────────────────────────────────
context = f"""╔══════════════════════════════════════════╗
║  SENTINEL v2.0 — {now.strftime('%Y-%m-%d %H:%M')}          ║
╚══════════════════════════════════════════╝
MODUS   : {mode}
INFO    : {mode_note}
BATTERI : {battery}
TEMP    : {temp}
SIST    : {last_ckpt}{error_note}

── DAGLIG NOTAT ({today}) ──────────────────
{daily.strip()}

── PROJECT LOG (uavsluttede oppgaver) ──────
{project_log.strip()}
""".strip()

print(json.dumps({
    "hookSpecificOutput": {
        "hookEventName": "SessionStart",
        "additionalContext": context
    }
}))
