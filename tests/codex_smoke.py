"""Exercise the installed Codex CLI without changing the user's configuration."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def smoke():
    with tempfile.TemporaryDirectory(dir=ROOT) as folder:
        home = Path(folder)
        env = dict(os.environ, CODEX_HOME=str(home))
        for args in (["marketplace", "add", str(ROOT)], ["add", "pstack@pstack-local"]):
            subprocess.run(["codex", "plugin", *args], env=env, cwd=ROOT, check=True, timeout=90)
        cached, = home.glob("plugins/cache/pstack-local/pstack/*/skills/pstack/SKILL.md")
        assert cached.read_bytes() == (ROOT / "pstack/skills/pstack/SKILL.md").read_bytes()
        print("Codex installed the local plugin")
        repo = home / "repo"
        repo.mkdir()
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["python3", ROOT / "install.py", "--opt-in", repo], check=True)
        requests = [
            {"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "smoke", "version": "1"}}},
            {"method": "initialized", "params": {}},
            {"id": 2, "method": "skills/list", "params": {"cwds": [str(repo)], "forceReload": True}},
        ]
        data = "".join(json.dumps(item) + "\n" for item in requests)
        with subprocess.Popen(["codex", "app-server"], cwd=repo, env=env,
                              stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as server:
            from threading import Timer
            timer = Timer(45, server.kill)
            timer.start()
            try:
                server.stdin.write(data)
                server.stdin.flush()
                reply = next((msg for msg in map(json.loads, server.stdout) if msg.get("id") == 2), None)
                assert reply and "result" in reply, reply
            finally:
                server.terminate()
                timer.cancel()
        skills = reply["result"]["data"][0]["skills"]
        matches = [item for item in skills if item["name"] == "pstack"]
        assert any(str(repo) in item["path"] for item in matches), matches
        print("Codex discovered the repository skill")


if __name__ == "__main__":
    smoke()
