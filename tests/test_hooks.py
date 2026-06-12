# Usage: python3 tests/test_hooks.py
import json, os, subprocess, sys, tempfile, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def run(script, stdin_data=None, vault=None):
    env = dict(os.environ)
    if vault: env["SENTINEL_VAULT"] = vault
    return subprocess.run([sys.executable, str(ROOT / script)],
                          input=stdin_data, capture_output=True, text=True, timeout=20, env=env)

def test_startup_honors_custom_vault():
    with tempfile.TemporaryDirectory() as tmp:
        r = run("sentinel_startup.py", vault=tmp)
        data = json.loads(r.stdout)
        ctx = data["hookSpecificOutput"]["additionalContext"]
        assert "SENTINEL" in ctx, ctx[:200]
        assert (pathlib.Path(tmp) / "daily").exists(), "daily note not created in custom vault"

def test_stop_writes_checkpoint_to_custom_vault():
    with tempfile.TemporaryDirectory() as tmp:
        r = run("sentinel_stop.py", stdin_data='{"stop_reason":"end_turn"}', vault=tmp)
        assert r.returncode == 0, r.stderr
        ckpt = pathlib.Path(tmp) / "raw" / "checkpoint.json"
        assert ckpt.exists(), "checkpoint.json not in custom vault"
        assert json.loads(ckpt.read_text())["last_op"] == "session_end"

def test_stop_noop_on_clear():
    with tempfile.TemporaryDirectory() as tmp:
        r = run("sentinel_stop.py", stdin_data='{"stop_reason":"clear"}', vault=tmp)
        assert r.returncode == 0
        assert not (pathlib.Path(tmp) / "raw" / "checkpoint.json").exists()

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print(f"PASS {name}")
    print("ALL TESTS PASS")
