#!/usr/bin/env python3
"""
ITGC-PM-01  Security patches applied (Lynis + package manager)

Test logic
    1. Run a full Lynis system audit and keep the machine-readable report
       (lynis-report.dat) and the full log as raw evidence.
    2. Independently list pending upgrades from the package manager
       (`apt list --upgradable`) and count those from the *-security pocket.
    3. Parse both and apply the pass/fail rule.

Pass/fail rule (all three must hold)
    a. Lynis raised no PKGS-7392 warning ("vulnerable packages found").
    b. lynis-report.dat lists zero vulnerable_package[] entries.
    c. apt reports zero pending upgrades from a *-security pocket.

    Rule (c) is an independent second source: if Lynis and apt disagree,
    the control fails and the disagreement is noted, because an auditor
    should not rely on one tool that could be misconfigured.

KPI (reported, not part of the pass rule)
    Lynis hardening index, compared to the target in --hi-target (default 70).

Usage
    sudo apt-get update            # refresh package lists first, or (c) is stale
    sudo python3 automation/lynis_patch_check.py --out evidence/automated/<run>
    python3 automation/lynis_patch_check.py --out DIR --report FILE [--apt-list FILE]
        (parse-only mode, used by the unit tests)
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from common import host_facts, require_root, run, utc_now, write_result

CONTROL_ID = "ITGC-PM-01"


def parse_lynis_report(text: str) -> dict:
    """lynis-report.dat is key=value; keys ending in [] repeat."""
    data: dict = {"warning": [], "suggestion": [], "vulnerable_package": [], "installed_package": []}
    for line in text.splitlines():
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        if key.endswith("[]"):
            data.setdefault(key[:-2], []).append(val)
        else:
            data[key] = val
    return data


def parse_apt_upgradable(text: str) -> list[str]:
    """Return pending upgrades that come from a *-security pocket."""
    # Line format: name/pocket1,pocket2 version arch [upgradable from: old]
    sec = []
    for line in text.splitlines():
        if "[upgradable from:" not in line or "/" not in line:
            continue
        name, rest = line.split("/", 1)
        pockets = rest.split(" ", 1)[0].split(",")
        if any(p.endswith("-security") for p in pockets):
            sec.append(name)
    return sorted(set(sec))


def evaluate(report: dict, apt_security: list[str] | None) -> list[dict]:
    pkgs_warnings = [w for w in report.get("warning", []) if w.startswith("PKGS-7392")]
    vulns = report.get("vulnerable_package", [])
    checks = [
        {"check_id": "PM-01a", "title": "Lynis raised no PKGS-7392 vulnerable-package warning",
         "expected": "0 warnings", "actual": f"{len(pkgs_warnings)} warning(s)",
         "result": "PASS" if not pkgs_warnings else "FAIL", "detail": pkgs_warnings},
        {"check_id": "PM-01b", "title": "Lynis report lists no vulnerable packages",
         "expected": "0 packages", "actual": f"{len(vulns)} package(s)",
         "result": "PASS" if not vulns else "FAIL", "detail": vulns},
    ]
    if apt_security is None:
        checks.append({"check_id": "PM-01c", "title": "Package manager shows no pending security upgrades",
                       "expected": "0 packages", "actual": "not captured", "result": "FAIL",
                       "detail": ["apt evidence missing; cannot corroborate Lynis"]})
    else:
        checks.append({"check_id": "PM-01c", "title": "Package manager shows no pending security upgrades",
                       "expected": "0 packages", "actual": f"{len(apt_security)} package(s)",
                       "result": "PASS" if not apt_security else "FAIL", "detail": apt_security})
    return checks


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--report", type=Path, help="parse an existing lynis-report.dat instead of running Lynis")
    ap.add_argument("--apt-list", type=Path, help="parse an existing `apt list --upgradable` capture")
    ap.add_argument("--hi-target", type=int, default=70, help="hardening index target (KPI only)")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    parse_only = args.report is not None
    if parse_only:
        report_text = args.report.read_text()
        apt_text = args.apt_list.read_text() if args.apt_list else None
    else:
        require_root()
        if not shutil.which("lynis"):
            raise SystemExit("Lynis not found. Install with: sudo apt-get install -y lynis")
        report_path = args.out / "lynis-report.dat"
        run(["lynis", "audit", "system", "--quick", "--no-colors",
             "--report-file", str(report_path), "--log-file", str(args.out / "lynis.log")],
            args.out / "lynis_console_raw.txt", timeout=1800)
        if not report_path.exists():
            raise SystemExit(f"Lynis did not write a report; see {args.out / 'lynis_console_raw.txt'}")
        report_text = report_path.read_text()
        run(["apt", "list", "--upgradable"], args.out / "apt_upgradable_raw.txt")
        apt_text = (args.out / "apt_upgradable_raw.txt").read_text()

    report = parse_lynis_report(report_text)
    apt_security = parse_apt_upgradable(apt_text) if apt_text is not None else None
    checks = evaluate(report, apt_security)
    failed = [c for c in checks if c["result"] == "FAIL"]

    hi = int(report["hardening_index"]) if str(report.get("hardening_index", "")).isdigit() else None
    result = {
        "control_id": CONTROL_ID,
        "control_name": "Security patches applied (Lynis + package manager corroboration)",
        "run_at_utc": utc_now(),
        "mode": "parse-only" if parse_only else "live",
        "host": host_facts() | {"lynis_hostname": report.get("hostname", ""), "lynis_os": report.get("os_name", "")},
        "lynis_version": report.get("lynis_version", ""),
        "pass_rule": "PM-01a, PM-01b and PM-01c must all pass.",
        "checks_total": len(checks),
        "checks_failed": len(failed),
        "result": "FAIL" if failed else "PASS",
        "checks": checks,
        "kpi": {
            "hardening_index": hi,
            "hardening_index_target": args.hi_target,
            "meets_target": (hi is not None and hi >= args.hi_target),
            "lynis_warnings_total": len(report.get("warning", [])),
            "lynis_suggestions_total": len(report.get("suggestion", [])),
        },
    }
    path = write_result(args.out, result)

    print(f"{CONTROL_ID}: {result['result']}  ({len(checks) - len(failed)}/{len(checks)} checks passed)")
    for c in failed:
        print(f"  FAIL {c['check_id']} {c['title']}: {c['actual']}")
    print(f"Hardening index: {hi} (target {args.hi_target})")
    print(f"Result: {path}")


if __name__ == "__main__":
    main()
