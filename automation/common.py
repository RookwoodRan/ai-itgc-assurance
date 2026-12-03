"""Shared helpers for the automated control tests."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str], out_file: Path | None = None, timeout: int = 900) -> subprocess.CompletedProcess:
    """Run a command, optionally saving stdout+stderr verbatim as raw evidence."""
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if out_file is not None:
        out_file.write_text(
            f"# command: {' '.join(cmd)}\n# captured_at: {utc_now()}\n# exit_code: {proc.returncode}\n"
            f"# --- stdout ---\n{proc.stdout}\n# --- stderr ---\n{proc.stderr}"
        )
    return proc


def host_facts() -> dict:
    facts = {"hostname": socket.gethostname(), "kernel": platform.release()}
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                facts["os"] = line.split("=", 1)[1].strip('"')
    except OSError:
        facts["os"] = platform.platform()
    return facts


def require_root() -> None:
    if os.geteuid() != 0:
        raise SystemExit("This test reads root-only configuration. Re-run with sudo.")


def write_result(out_dir: Path, result: dict) -> Path:
    """Write the machine-readable result and hash every raw evidence file beside it."""
    result["evidence_files"] = [
        {"file": p.name, "sha256": sha256_file(p)}
        for p in sorted(out_dir.iterdir())
        if p.is_file() and not p.name.endswith("_result.json")
    ]
    path = out_dir / f"{result['control_id']}_result.json"
    path.write_text(json.dumps(result, indent=2))
    return path
