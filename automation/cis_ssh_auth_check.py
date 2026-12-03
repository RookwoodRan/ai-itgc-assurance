#!/usr/bin/env python3
"""
ITGC-AC-04  Server authentication hardening (CIS-aligned)

Test logic
    1. Capture the *effective* SSH daemon configuration with `sshd -T`
       (this resolves defaults and Include files, unlike reading sshd_config).
    2. Capture /etc/login.defs and the permissions of /etc/ssh/sshd_config.
    3. Evaluate each check below against the captured evidence.

Pass/fail rule
    The control PASSES only if every check passes. Any single failed check
    fails the control and is listed in the result for the findings log.

Checks are aligned to the SSH Server and password-aging recommendations of the
CIS Ubuntu Linux 24.04 LTS Benchmark. Recommendation numbers change between
benchmark versions, so the check titles are used instead of numbers; confirm
them against the benchmark PDF version you download.

Usage
    sudo python3 automation/cis_ssh_auth_check.py --out evidence/automated/<run>
    python3 automation/cis_ssh_auth_check.py --out DIR --sshd-t FILE --login-defs FILE --config-mode 600
        (parse-only mode, used by the unit tests; no root needed)
"""
from __future__ import annotations

import argparse
import os
import shutil
import stat
from pathlib import Path

from common import host_facts, require_root, run, utc_now, write_result

CONTROL_ID = "ITGC-AC-04"

# id, title, source, key, rule, expected (human-readable)
CHECKS = [
    ("SSH-01", "SSH root login is disabled", "sshd", "permitrootlogin", lambda v: v == "no", "no"),
    ("SSH-02", "SSH empty passwords are not permitted", "sshd", "permitemptypasswords", lambda v: v == "no", "no"),
    ("SSH-03", "SSH MaxAuthTries is 4 or less", "sshd", "maxauthtries", lambda v: v.isdigit() and int(v) <= 4, "<= 4"),
    ("SSH-04", "SSH LoginGraceTime is 1 to 60 seconds", "sshd", "logingracetime",
     lambda v: v.isdigit() and 1 <= int(v) <= 60, "1-60"),
    ("SSH-05", "SSH X11 forwarding is disabled", "sshd", "x11forwarding", lambda v: v == "no", "no"),
    ("SSH-06", "SSH IgnoreRhosts is enabled", "sshd", "ignorerhosts", lambda v: v == "yes", "yes"),
    ("SSH-07", "SSH host-based authentication is disabled", "sshd", "hostbasedauthentication",
     lambda v: v == "no", "no"),
    ("SSH-08", "SSH LogLevel is INFO or VERBOSE", "sshd", "loglevel", lambda v: v.upper() in ("INFO", "VERBOSE"),
     "INFO or VERBOSE"),
    ("SSH-09", "SSH idle timeout is configured", "sshd", "clientaliveinterval",
     lambda v: v.isdigit() and 1 <= int(v) <= 900, "1-900 seconds"),
    ("SSH-10", "sshd_config is not writable or readable by group/other", "file", "sshd_config_mode",
     lambda v: v != "" and (int(v, 8) & 0o077) == 0, "600 or stricter"),
    ("PWD-01", "Password maximum age is 365 days or less", "logindefs", "PASS_MAX_DAYS",
     lambda v: v.isdigit() and int(v) <= 365, "<= 365"),
    ("PWD-02", "Password minimum age is 1 day or more", "logindefs", "PASS_MIN_DAYS",
     lambda v: v.isdigit() and int(v) >= 1, ">= 1"),
]


def parse_sshd_t(text: str) -> dict:
    cfg = {}
    for line in text.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        cfg.setdefault(parts[0].lower(), parts[1].strip() if len(parts) > 1 else "")
    return cfg


def parse_login_defs(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            out[parts[0]] = parts[1].strip()
    return out


def evaluate(sshd: dict, logindefs: dict, files: dict) -> list[dict]:
    sources = {"sshd": sshd, "logindefs": logindefs, "file": files}
    results = []
    for cid, title, src, key, rule, expected in CHECKS:
        actual = sources[src].get(key, "")
        try:
            ok = bool(rule(actual))
        except (ValueError, TypeError):
            ok = False
        results.append({"check_id": cid, "title": title, "setting": key, "expected": expected,
                        "actual": actual if actual != "" else "(not set)", "result": "PASS" if ok else "FAIL"})
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path, help="evidence directory for this run")
    ap.add_argument("--sshd-t", type=Path, help="parse an existing `sshd -T` capture instead of running it")
    ap.add_argument("--login-defs", type=Path, help="parse an existing login.defs copy")
    ap.add_argument("--config-mode", help="octal mode of sshd_config (parse-only mode)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    parse_only = args.sshd_t is not None
    if parse_only:
        sshd_text = args.sshd_t.read_text()
        defs_text = args.login_defs.read_text() if args.login_defs else ""
        mode = args.config_mode or ""
    else:
        require_root()
        Path("/run/sshd").mkdir(exist_ok=True)  # sshd -T needs its privilege-separation dir
        proc = run(["sshd", "-T"], args.out / "sshd_T_raw.txt")
        if proc.returncode != 0:
            raise SystemExit(f"sshd -T failed (exit {proc.returncode}); see {args.out / 'sshd_T_raw.txt'}")
        sshd_text = proc.stdout
        shutil.copyfile("/etc/login.defs", args.out / "login_defs_raw.txt")
        defs_text = (args.out / "login_defs_raw.txt").read_text()
        st = os.stat("/etc/ssh/sshd_config")
        mode = oct(stat.S_IMODE(st.st_mode))[2:]
        run(["stat", "/etc/ssh/sshd_config"], args.out / "sshd_config_stat_raw.txt")

    checks = evaluate(parse_sshd_t(sshd_text), parse_login_defs(defs_text), {"sshd_config_mode": mode})
    failed = [c for c in checks if c["result"] == "FAIL"]
    result = {
        "control_id": CONTROL_ID,
        "control_name": "Server authentication hardening (CIS-aligned SSH and password aging)",
        "run_at_utc": utc_now(),
        "mode": "parse-only" if parse_only else "live",
        "host": host_facts(),
        "pass_rule": "All checks must pass; any failed check fails the control.",
        "checks_total": len(checks),
        "checks_failed": len(failed),
        "result": "FAIL" if failed else "PASS",
        "checks": checks,
    }
    path = write_result(args.out, result)

    print(f"{CONTROL_ID}: {result['result']}  ({len(checks) - len(failed)}/{len(checks)} checks passed)")
    for c in failed:
        print(f"  FAIL {c['check_id']} {c['title']}: expected {c['expected']}, found {c['actual']}")
    print(f"Result: {path}")


if __name__ == "__main__":
    main()
