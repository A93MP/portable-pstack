"""Optional adapter for isolated Codex CLI behavioral trials."""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import time
from pathlib import Path
from typing import Any


def run_trial(
    repo: Path,
    prompt: str,
    artifacts: Path,
    *,
    model: str = "gpt-6-luna",
    effort: str = "medium",
    timeout: int = 300,
    evidence_dir: Path | None = None,
) -> dict[str, Any]:
    """Run one Codex trial, retaining its event stream and stderr in artifacts."""
    repo = Path(repo).resolve()
    artifacts = Path(artifacts).resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    events_path = artifacts / "events.jsonl"
    stderr_path = artifacts / "stderr.txt"
    answer_path = artifacts / "final.txt"
    cli = shutil.which("codex")
    result: dict[str, Any] = {
        "status": "missing_cli" if not cli else "failed",
        "exit_code": None,
        "timed_out": False,
        "elapsed_seconds": 0.0,
        "session_id": None,
        "usage": None,
        "answer": None,
        "trace_status": "missing",
        "malformed_events": 0,
        "model": model,
        "effort": effort,
        "command": [],
        "cli_version": None,
    }
    if not cli:
        events_path.write_text("", encoding="utf-8")
        stderr_path.write_text("codex executable not found\n", encoding="utf-8")
        return result

    command = [cli, "exec", "--ephemeral", "--ignore-user-config", "--json",
               "-C", str(repo), "-s", "workspace-write", "-m", model,
               "-c", f"model_reasoning_effort={json.dumps(effort)}",
               "-c", 'approval_policy="never"', "-"]
    result["command"] = command
    try:
        version = subprocess.run([cli, "--version"], capture_output=True, text=True, timeout=10)
        result["cli_version"] = (version.stdout or version.stderr).strip() or None
    except (OSError, subprocess.SubprocessError):
        pass

    start = time.monotonic()
    child_env = os.environ.copy()
    child_env.pop("PSTACK_EVIDENCE_DIR", None)
    if evidence_dir is not None:
        child_env["PSTACK_EVIDENCE_DIR"] = str(Path(evidence_dir).resolve())
    with events_path.open("w", encoding="utf-8") as events, stderr_path.open("w", encoding="utf-8") as err:
        try:
            proc = subprocess.Popen(command, cwd=repo, env=child_env, stdin=subprocess.PIPE, stdout=events,
                                    stderr=err, text=True, start_new_session=(os.name == "posix"))
            try:
                proc.communicate(prompt, timeout=timeout)
            except subprocess.TimeoutExpired:
                result["timed_out"] = True
                if os.name == "posix":
                    os.killpg(proc.pid, signal.SIGTERM)
                else:
                    proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    if os.name == "posix": os.killpg(proc.pid, signal.SIGKILL)
                    else: proc.kill()
                    proc.wait()
            result["exit_code"] = proc.returncode
        except OSError as exc:
            err.write(f"{exc}\n")
            result["status"] = "launch_error"
    result["elapsed_seconds"] = round(time.monotonic() - start, 3)
    if result["status"] != "launch_error":
        result["status"] = "timeout" if result["timed_out"] else ("succeeded" if result["exit_code"] == 0 else "failed")

    usage: list[dict[str, Any]] = []
    seen = False
    completed = False
    with events_path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                event = json.loads(line)
            except (json.JSONDecodeError, TypeError):
                result["malformed_events"] += 1
                continue
            if not isinstance(event, dict):
                result["malformed_events"] += 1
                continue
            seen = True
            if event.get("type") == "thread.started":
                result["session_id"] = event.get("thread_id") or result["session_id"]
            if event.get("type") == "item.completed":
                item = event.get("item")
                if not isinstance(item, dict):
                    result["malformed_events"] += 1
                    continue
                if item.get("type") == "agent_message" and item.get("phase") == "final_answer":
                    result["answer"] = item.get("text")
            if event.get("type") == "turn.completed":
                completed = True
                if isinstance(event.get("usage"), dict):
                    usage.append(event["usage"])
    result["trace_status"] = "complete" if completed else ("partial" if seen else "missing_or_invalid")
    if usage:
        result["usage"] = usage
    if result["answer"] is not None:
        answer_path.write_text(str(result["answer"]), encoding="utf-8")
    return result
