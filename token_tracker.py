# Usage: python3 token_tracker.py --op "description" --tokens 1234
# Updates ui_state.json with token usage. Call after Claude Code operations.
import argparse
import json
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from sentinel_paths import vault

VAULT = vault()
STATE_FILE = VAULT / "ui_state.json"
CONTEXT_LIMIT = 200_000


def chars_to_tokens(n: int) -> int:
    return max(1, n // 4)


def vault_token_estimate() -> dict:
    totals = {}
    for subdir in ["daily", "wiki", "raw", "projects", "content"]:
        d = VAULT / subdir
        if not d.exists():
            totals[subdir] = 0
            continue
        size = sum(f.stat().st_size for f in d.rglob("*.md") if f.is_file())
        totals[subdir] = chars_to_tokens(size)
    return totals


def update(op: str, tokens_used: int = 0):
    state = json.loads(STATE_FILE.read_text()) if STATE_FILE.exists() else {}

    today = datetime.date.today().isoformat()
    token_data = state.get("tokens", {
        "session_total": 0,
        "today_date": today,
        "today_total": 0,
        "context_used": 0,
        "context_limit": CONTEXT_LIMIT,
        "history": [],
    })

    if token_data.get("today_date") != today:
        token_data["today_total"] = 0
        token_data["today_date"] = today

    token_data["session_total"] += tokens_used
    token_data["today_total"] += tokens_used
    token_data["context_used"] = tokens_used
    token_data["context_limit"] = CONTEXT_LIMIT
    token_data["vault_estimate"] = vault_token_estimate()

    history = token_data.get("history", [])
    history.append({
        "ts": datetime.datetime.now().strftime("%H:%M"),
        "op": op[:40],
        "tokens": tokens_used,
    })
    token_data["history"] = history[-20:]

    state["last_op"] = op
    state["updated_at"] = datetime.datetime.now().isoformat()
    state["vault"] = str(VAULT)
    state["tokens"] = token_data

    STATE_FILE.write_text(json.dumps(state, indent=2))
    print(f"[token_tracker] op='{op}' tokens={tokens_used} today={token_data['today_total']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--op", required=True, help="Operation description")
    p.add_argument("--tokens", type=int, default=0, help="Tokens used")
    args = p.parse_args()
    update(args.op, args.tokens)
