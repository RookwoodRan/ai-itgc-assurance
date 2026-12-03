#!/usr/bin/env python3
"""
Append automated test results to the workbook.

For each *_result.json given:
  - adds a row to 'Automated Runs' (with the SHA-256 of the result JSON, so the
    row can be tied back to the exact evidence it came from)
  - if the result is FAIL, adds an Open finding to 'Findings Log' (unless an
    Open finding already exists for that control, in which case the run is
    noted against it instead of creating a duplicate)

The Results Summary picks up the newest run per control through formulas.
Open the workbook in Excel afterwards; it recalculates on load.

Usage
    python3 automation/update_workbook.py evidence/automated/<run>/*/*_result.json
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from common import sha256_file

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_WB = ROOT / "workbook" / "ITGC_Testing_Workbook.xlsx"
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
FONT = Font(name="Arial", size=10)
WRAP = Alignment(wrap_text=True, vertical="top")
OWNERS = {"ITGC-AC-04": "Infrastructure Lead", "ITGC-PM-01": "Infrastructure Lead"}
CRITERIA = {
    "ITGC-AC-04": "All 12 CIS-aligned SSH and password-aging checks pass (control ITGC-AC-04).",
    "ITGC-PM-01": "No vulnerable packages per Lynis and no pending -security upgrades per apt (control ITGC-PM-01).",
}


def next_row(ws, col=1, start=5):
    r = start
    while ws.cell(row=r, column=col).value not in (None, ""):
        r += 1
    return r


def style(ws, r, ncols, date_cols=()):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=r, column=c)
        cell.font = FONT
        cell.border = BORDER
        cell.alignment = WRAP
        if c in date_cols:
            cell.number_format = "yyyy-mm-dd"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="+", type=Path)
    ap.add_argument("--workbook", type=Path, default=DEFAULT_WB)
    args = ap.parse_args()

    wb = load_workbook(args.workbook)
    runs, findings = wb["Automated Runs"], wb["Findings Log"]

    for res_path in args.results:
        res = json.loads(res_path.read_text())
        cid = res["control_id"]
        failed = [c for c in res["checks"] if c["result"] == "FAIL"]
        failed_txt = "; ".join(f"{c['check_id']} {c['title']} (found {c['actual']})" for c in failed) or "-"
        kpi = res.get("kpi")
        kpi_txt = (f"Hardening index {kpi['hardening_index']} vs target {kpi['hardening_index_target']}"
                   if kpi else "")
        run_id = f"{cid}-{res['run_at_utc'].replace(':', '').replace('-', '')[:15]}"
        try:
            evidence_dir = str(res_path.parent.resolve().relative_to(ROOT))
        except ValueError:
            evidence_dir = str(res_path.parent.resolve())

        r = next_row(runs)
        row = [run_id, cid, res["run_at_utc"].replace("T", " ").replace("+00:00", ""),
               res["host"].get("hostname", ""), res["host"].get("os", ""), res["mode"],
               res["checks_total"], res["checks_failed"], res["result"], evidence_dir,
               sha256_file(res_path), failed_txt, kpi_txt]
        for c, v in enumerate(row, 1):
            runs.cell(row=r, column=c, value=v)
        style(runs, r, len(row))
        print(f"Automated Runs row {r}: {cid} {res['result']}")

        existing = None
        for fr in range(5, next_row(findings)):
            if findings.cell(row=fr, column=2).value == cid and findings.cell(row=fr, column=12).value != "Closed":
                existing = fr
        if res["result"] != "FAIL":
            if existing:
                # record the retest; closing the finding stays a human decision
                findings.cell(row=existing, column=13, value=date.today()).number_format = "yyyy-mm-dd"
                findings.cell(row=existing, column=14, value=f"PASS ({run_id})")
                print(f"Findings Log row {existing}: retest PASS recorded; set Status to Closed after review")
            continue
        # one open finding per control; later failing runs are noted, not duplicated
        if existing:
            note = findings.cell(row=existing, column=14)
            note.value = f"Run {run_id}: still FAIL ({res['checks_failed']} checks)"
            print(f"Findings Log row {existing}: existing open finding updated")
            continue
        fr = next_row(findings)
        n = fr - 4
        fid = f"F-{date.today().year}-{n:03d}"
        frow = [fid, cid, date.today(), "Automated test",
                f"{res['checks_failed']} of {res['checks_total']} checks failed on {res['host'].get('hostname', '')}: {failed_txt}",
                CRITERIA.get(cid, ""), "Deficiency (not significant)", "To be determined with control owner",
                OWNERS.get(cid, ""), "To be agreed with control owner", None, "Open", None, None,
                f"{evidence_dir}/{res_path.name}"]
        for c, v in enumerate(frow, 1):
            findings.cell(row=fr, column=c, value=v)
        style(findings, fr, len(frow), date_cols=(3, 11, 13))
        findings.row_dimensions[fr].height = 90
        print(f"Findings Log row {fr}: {fid} opened for {cid}")

    wb.calculation.fullCalcOnLoad = True
    wb.save(args.workbook)
    print(f"Saved {args.workbook}")


if __name__ == "__main__":
    main()
