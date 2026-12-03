#!/usr/bin/env python3
"""
Reconcile the two patch-evidence sources used by ITGC-PM-01.

Why this exists
    ITGC-PM-01 reports two totals: vulnerable packages per Lynis and pending
    -security upgrades per apt. Two totals that differ by N do not mean N
    missing findings; each tool can list packages the other does not. This
    script compares the package-level sets so a reviewer can see exactly
    which packages each source flagged, and why the unmatched ones differ.

What it reads (raw evidence, never modified)
    <pm01-dir>/lynis-report.dat        vulnerable_package[] lines, scan start/end
    <pm01-dir>/apt_upgradable_raw.txt  apt list --upgradable capture, captured_at

What it writes (derived analysis, kept apart from the raw files)
    <pm01-dir>/reconciliation/patch_source_reconciliation.csv   one row per package
    <pm01-dir>/reconciliation/reconciliation_summary.json       counts and how the totals break down

Classifications
    BOTH        flagged by Lynis and listed by apt as a pending -security upgrade
    LYNIS_ONLY  flagged by Lynis, not a pending -security upgrade in apt
    APT_ONLY    pending -security upgrade in apt, not flagged by Lynis

Usage (only Python 3 needed, no installs, no sudo)
    python3 automation/reconcile_patch_sources.py evidence/automated/<run>/ITGC-PM-01
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from datetime import datetime
from pathlib import Path


def read_lynis(path: Path) -> tuple[Counter, dict]:
    """Return (package -> number of times listed, scan metadata)."""
    pkgs: Counter = Counter()
    meta = {}
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("vulnerable_package[]="):
            name = line.split("=", 1)[1].strip()
            if name:
                pkgs[name] += 1
        elif line.startswith(("report_datetime_start=", "report_datetime_end=", "lynis_version=", "hostname=")):
            k, v = line.split("=", 1)
            meta[k] = v.strip()
    return pkgs, meta


def read_apt(path: Path) -> tuple[dict, dict]:
    """Return (package -> {pockets, candidate, installed}, capture metadata)."""
    pkgs, meta = {}, {}
    for line in path.read_text(errors="replace").splitlines():
        if line.startswith("# captured_at:"):
            meta["captured_at"] = line.split(":", 1)[1].strip()
        if "[upgradable from:" not in line or "/" not in line:
            continue
        # name/pocket1,pocket2 candidate arch [upgradable from: installed]
        name, rest = line.split("/", 1)
        fields = rest.split()
        pockets = fields[0].split(",")
        candidate = fields[1] if len(fields) > 1 else ""
        installed = line.rsplit("[upgradable from:", 1)[1].rstrip("]").strip()
        pkgs[name] = {"pockets": pockets, "candidate": candidate, "installed": installed,
                      "security": any(p.endswith("-security") for p in pockets)}
    return pkgs, meta


def classify(lynis: Counter, apt: dict) -> list[dict]:
    apt_security = {n for n, v in apt.items() if v["security"]}
    rows = []
    for name in sorted(set(lynis) | apt_security):
        in_l, in_s = name in lynis, name in apt_security
        a = apt.get(name)
        if in_l and in_s:
            cls, reason = "BOTH", "Flagged by both sources."
        elif in_l and a:
            cls = "LYNIS_ONLY"
            reason = (f"apt lists an upgrade, but only from {','.join(a['pockets'])} (no -security pocket). "
                      "Check whether a security notice covers this version.")
        elif in_l:
            cls = "LYNIS_ONLY"
            reason = ("Not in apt's upgradable list at capture time. Possible causes: upgraded or held back "
                      "(e.g. phased update) between the two scans, or a package-name mismatch. Check manually.")
        else:
            cls = "APT_ONLY"
            reason = ("Pending -security upgrade that Lynis did not list. Possible causes: Lynis and apt "
                      "evaluate updates differently, or the list changed between scans. Check manually.")
        if lynis.get(name, 0) > 1:
            reason += f" Listed {lynis[name]} times in lynis-report.dat (duplicate entry inflates the Lynis total)."
        rows.append({
            "package": name,
            "classification": cls,
            "lynis_flagged": "Y" if in_l else "N",
            "lynis_entries": lynis.get(name, 0),
            "apt_pending": "Y" if a else "N",
            "apt_security_pocket": "Y" if in_s else "N",
            "apt_pockets": ",".join(a["pockets"]) if a else "",
            "installed_version": a["installed"] if a else "",
            "candidate_version": a["candidate"] if a else "",
            "reason": reason,
        })
    return rows


def seconds_between(a: str, b: str) -> int | None:
    try:
        ta = datetime.fromisoformat(a.replace(" ", "T"))
        tb = datetime.fromisoformat(b.replace(" ", "T"))
        if (ta.tzinfo is None) != (tb.tzinfo is None):
            return None  # one has a timezone and one doesn't; don't guess
        return int(abs((tb - ta).total_seconds()))
    except (ValueError, TypeError):
        return None


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pm01_dir", type=Path, help="the ITGC-PM-01 folder of one automated run")
    args = ap.parse_args()

    lynis_path = args.pm01_dir / "lynis-report.dat"
    apt_path = args.pm01_dir / "apt_upgradable_raw.txt"
    for p in (lynis_path, apt_path):
        if not p.exists():
            raise SystemExit(f"Missing {p}. Point this at an ITGC-PM-01 run folder.")

    lynis, lmeta = read_lynis(lynis_path)
    apt, ameta = read_apt(apt_path)
    rows = classify(lynis, apt)

    out = args.pm01_dir / "reconciliation"
    out.mkdir(exist_ok=True)
    scan_cols = {"lynis_scan_start": lmeta.get("report_datetime_start", ""),
                 "apt_captured_at": ameta.get("captured_at", "")}
    with (out / "patch_source_reconciliation.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()) + list(scan_cols) if rows else ["package"])
        w.writeheader()
        for r in rows:
            w.writerow({**r, **scan_cols})

    c = Counter(r["classification"] for r in rows)
    lynis_raw = sum(lynis.values())
    apt_sec = sum(1 for v in apt.values() if v["security"])
    dupes = {n: k for n, k in lynis.items() if k > 1}
    summary = {
        "evidence": {"lynis_report": lynis_path.name, "apt_capture": apt_path.name},
        "scan_times": {
            "lynis_start": lmeta.get("report_datetime_start"),
            "lynis_end": lmeta.get("report_datetime_end"),
            "apt_captured_at_utc": ameta.get("captured_at"),
            "note": "Lynis times are local to the scanned host; the apt capture time is UTC.",
        },
        "totals_as_reported": {"lynis_vulnerable_entries": lynis_raw, "apt_pending_security": apt_sec},
        "package_level": {
            "lynis_unique_packages": len(lynis),
            "both": c.get("BOTH", 0),
            "lynis_only": c.get("LYNIS_ONLY", 0),
            "apt_only": c.get("APT_ONLY", 0),
            "lynis_duplicate_entries": dupes,
        },
        "how_the_totals_break_down": (
            f"Lynis {lynis_raw} = {c.get('BOTH', 0)} both + {c.get('LYNIS_ONLY', 0)} Lynis-only"
            f" + {lynis_raw - len(lynis)} duplicate entries; "
            f"apt {apt_sec} = {c.get('BOTH', 0)} both + {c.get('APT_ONLY', 0)} apt-only."
        ),
        "apt_pending_non_security": sum(1 for v in apt.values() if not v["security"]),
    }
    (out / "reconciliation_summary.json").write_text(json.dumps(summary, indent=2))

    print(f"Lynis entries: {lynis_raw} ({len(lynis)} unique)   apt pending -security: {apt_sec}")
    print(f"BOTH: {c.get('BOTH', 0)}   LYNIS_ONLY: {c.get('LYNIS_ONLY', 0)}   APT_ONLY: {c.get('APT_ONLY', 0)}"
          f"   duplicate Lynis entries: {lynis_raw - len(lynis)}")
    print(summary["how_the_totals_break_down"])
    for r in rows:
        if r["classification"] != "BOTH":
            print(f"  {r['classification']:<10} {r['package']}: {r['reason']}")
    print(f"Wrote {out / 'patch_source_reconciliation.csv'}")
    print(f"Wrote {out / 'reconciliation_summary.json'}")


if __name__ == "__main__":
    main()
