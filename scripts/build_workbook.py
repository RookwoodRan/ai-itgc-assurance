"""
Builds workbook/ITGC_Testing_Workbook.xlsx from the control definitions below
and the fictional evidence samples in evidence/fictional/samples/.

Run (after scripts/fictional_data.py):
    python scripts/build_workbook.py

Row-level test attributes and every conclusion are Excel formulas, so a reviewer
can change an input (an SLA, a date) and watch the conclusion change.
"""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "evidence" / "fictional" / "samples"
POPS = ROOT / "evidence" / "fictional" / "populations"
OUT = ROOT / "workbook" / "ITGC_Testing_Workbook.xlsx"

TESTER = "Rani"
TEST_DATE = date(2026, 12, 2)
PERIOD = "2026-01-01 to 2026-09-30 (interim)"
SEED = 20261202

# ------------------------------------------------------------------ styles
F = "Arial"
NAVY = "1F3864"
H_FILL = PatternFill("solid", fgColor=NAVY)
SUB_FILL = PatternFill("solid", fgColor="D9E1F2")
INPUT_FILL = PatternFill("solid", fgColor="FFF2CC")
GREY_FILL = PatternFill("solid", fgColor="F2F2F2")
PASS_FILL = PatternFill("solid", fgColor="C6EFCE")
FAIL_FILL = PatternFill("solid", fgColor="FFC7CE")
WARN_FILL = PatternFill("solid", fgColor="FFEB9C")
thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
WRAP = Alignment(wrap_text=True, vertical="top")
CENTER = Alignment(horizontal="center", vertical="top", wrap_text=True)


def font(**kw):
    return Font(name=F, size=kw.pop("size", 10), **kw)


def header_row(ws, row, headers, widths=None):
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font = font(bold=True, color="FFFFFF")
        c.fill = H_FILL
        c.alignment = CENTER
        c.border = BORDER
    if widths:
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
    ws.row_dimensions[row].height = 30


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = font(size=14, bold=True, color=NAVY)
    if sub:
        ws["A2"] = sub
        ws["A2"].font = font(italic=True, color="595959")


def body(cell, wrap=True, bold=False, fill=None, fmt=None, center=False):
    cell.font = font(bold=bold)
    cell.alignment = CENTER if center else (WRAP if wrap else Alignment(vertical="top"))
    cell.border = BORDER
    if fill:
        cell.fill = fill
    if fmt:
        cell.number_format = fmt


def status_cf(ws, rng):
    for txt, fill in [("PASS", PASS_FILL), ("EFFECTIVE", PASS_FILL), ("FAIL", FAIL_FILL),
                      ("NOT EFFECTIVE", FAIL_FILL), ("NOT RUN", WARN_FILL), ("Open", FAIL_FILL),
                      ("Closed", PASS_FILL), ("N", FAIL_FILL)]:
        ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=[f'"{txt}"'], fill=fill))


def read_csv(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def pop_count(name):
    return len(read_csv(POPS / name))


# ------------------------------------------------------------------ control definitions
CONTROLS = [
    # id, domain, sox area, description, risk, frequency, type, nature, owner, csf, iso, cis
    ("ITGC-AC-01", "Access", "Access to programs and data",
     "New or changed access to in-scope systems is requested through a ticket and approved by the system owner before it is provisioned.",
     "Users obtain unauthorized or excessive access to financial systems and data.",
     "Per occurrence", "Preventive", "Manual", "IAM Lead", "PR.AA-05", "5.15, 5.18", "6.1"),
    ("ITGC-AC-02", "Access", "Access to programs and data",
     "SSO access for terminated employees is disabled within 1 business day of the HR termination date.",
     "Terminated users retain access and can view or change data after leaving.",
     "Per occurrence", "Preventive", "Manual (ticket-driven)", "IAM Lead", "PR.AA-01, PR.AA-05", "5.18", "6.2"),
    ("ITGC-AC-03", "Access", "Access to programs and data",
     "Privileged (admin/root) accounts on in-scope systems are reviewed quarterly by the IT Director; inappropriate access is removed within 5 business days of the review.",
     "Privileged access accumulates or persists without business need.",
     "Quarterly", "Detective", "Manual", "IT Director", "PR.AA-05", "5.18, 8.2", "5.1, 5.4"),
    ("ITGC-AC-04", "Access", "Access to programs and data",
     "Linux servers enforce CIS-aligned authentication hardening: no direct root SSH, limited auth attempts, idle timeouts, protected sshd_config, password aging.",
     "Weak authentication configuration allows brute force, credential misuse or unaccountable root access.",
     "Continuous (tested per run)", "Preventive", "Automated (configuration)", "Infrastructure Lead",
     "PR.AA-01, PR.PS-01", "8.5, 8.9", "4.1, 5.2"),
    ("ITGC-CM-01", "Change", "Program changes",
     "Changes to production are tested, and approved by the Change Advisory Board (independent of the requester) before deployment.",
     "Untested or unauthorized changes corrupt processing or data.",
     "Per occurrence", "Preventive", "Manual (IT-dependent)", "Change Manager", "PR.PS-01", "8.32", "n/a (process control)"),
    ("ITGC-CM-02", "Change", "Program changes",
     "Developers cannot deploy to production; only Site Reliability engineers and the CI/CD service account hold the prod-deployer role.",
     "A developer moves their own unreviewed code to production (segregation of duties breach).",
     "Continuous", "Preventive", "IT-dependent (role configuration)", "Engineering Director",
     "PR.AA-05", "5.3, 8.31", "16.8"),
    ("ITGC-BR-01", "Backup", "Computer operations",
     "Nightly ledger-db backups are monitored; every failed job gets an incident ticket and a successful rerun within 1 day.",
     "Backups silently fail and data cannot be recovered.",
     "Daily", "Detective", "Manual (IT-dependent)", "Infrastructure Lead", "PR.DS-11", "8.13", "11.2"),
    ("ITGC-BR-02", "Backup", "Computer operations",
     "A restore of ledger-db is tested at least semi-annually; restore time meets the 4-hour RTO and data integrity is verified and signed off.",
     "Backups exist but cannot be restored within the time the business needs.",
     "Semi-annual", "Detective", "Manual", "IT Director", "PR.DS-11", "8.13", "11.5"),
    ("ITGC-PM-01", "Patching", "Computer operations",
     "Linux servers have no outstanding security updates; vulnerable packages are patched.",
     "Known vulnerabilities are exploited on unpatched servers.",
     "Continuous (tested per run)", "Preventive", "Automated (Lynis + package manager)", "Infrastructure Lead",
     "ID.RA-01, PR.PS-02", "8.8", "7.3"),
    ("ITGC-LM-01", "Logging", "Access to programs and data",
     "Security events from the SIEM are reviewed weekly within 3 business days of week end; anomalies are escalated by ticket.",
     "Malicious or unauthorized activity goes unnoticed.",
     "Weekly", "Detective", "Manual (IT-dependent)", "Security Operations Lead",
     "PR.PS-04, DE.AE-02", "8.15, 8.16", "8.2, 8.11"),
    ("ITGC-AI-01", "AI governance", "n/a (AI governance)",
     "Every AI integration detected in technical sources (egress proxy, secrets manager, SSO app catalog, ML platform) maps to an AI system register entry with a named owner, approved intake and an active lifecycle state.",
     "Unregistered (shadow) AI processes company or customer data without intake, risk assessment or an accountable owner.",
     "Quarterly", "Detective", "IT-dependent (reconciliation)", "GRC Lead", "ID.AM-02", "5.9", "2.1"),
    ("ITGC-AI-02", "AI governance", "Access to programs and data",
     "Non-human identities used by AI systems and agents (API keys, service accounts, agent identities) have a named owner, least-privilege scopes with no admin or wildcard grants, are stored in a managed secrets store, and are rotated at least every 90 days.",
     "A leaked or over-scoped AI credential lets an agent or attacker act beyond the system's approved purpose (excessive agency).",
     "Continuous", "Preventive", "IT-dependent (configuration)", "IAM Lead", "PR.AA-01, PR.AA-05", "5.17, 8.2", "5.5, 6.8"),
    ("ITGC-AI-03", "AI governance", "Program changes",
     "Changes to in-scope AI systems (model version, system prompt, tool permissions, retrieval sources, guardrails) are approved by the AI change board independent of the requester, pass a documented evaluation before release, and tool-permission changes also get a security review.",
     "An unevaluated model or prompt change degrades guardrails, or a tool-permission change expands what an agent can do without security sign-off.",
     "Per occurrence", "Preventive", "Manual (IT-dependent)", "AI Platform Lead", "PR.PS-01", "8.29, 8.32", "n/a (process control)"),
]

# Added mappings for the AI governance role: ISO/IEC 42001:2023 Annex A, NIST AI RMF 1.0, NIST SP 800-53 Rev. 5.
# "n/a" means the control is an IT security control covered by the ISO 27001 mapping, not an AI management system control.
AI_MAPS = {
    "ITGC-AC-01": ("n/a", "n/a", "AC-2"),
    "ITGC-AC-02": ("n/a", "n/a", "AC-2, PS-4"),
    "ITGC-AC-03": ("n/a", "n/a", "AC-2, AC-6(7)"),
    "ITGC-AC-04": ("n/a", "n/a", "CM-6, IA-5"),
    "ITGC-CM-01": ("n/a", "n/a", "CM-3, CM-4"),
    "ITGC-CM-02": ("n/a", "n/a", "CM-5, AC-5"),
    "ITGC-BR-01": ("n/a", "n/a", "CP-9"),
    "ITGC-BR-02": ("n/a", "n/a", "CP-4, CP-9(1)"),
    "ITGC-PM-01": ("n/a", "n/a", "SI-2, RA-5"),
    "ITGC-LM-01": ("n/a", "n/a", "AU-6"),
    "ITGC-AI-01": ("A.3.2, A.4.2", "GOVERN 1.6, GOVERN 2.1", "CM-8, PM-5"),
    "ITGC-AI-02": ("n/a (security control)", "MEASURE 2.7", "AC-6, IA-5, IA-9"),
    "ITGC-AI-03": ("A.6.2.4, A.6.2.5", "MEASURE 2.7, MANAGE 4.1", "CM-3, CM-4, SA-11"),
}

PROCEDURES = {
    "ITGC-AC-01": dict(
        design="Walk through the access request workflow with the IAM Lead; inspect the access management policy and confirm the ticket form requires owner approval before provisioning.",
        oe="1. Obtain the population of access grants in the period from the IAM system (ac01_access_requests.csv).\n2. Select a random sample (seed documented).\n3. For each item inspect the ticket: approval present, approval dated on or before provisioning, approver is not the requester.",
        population="Access requests provisioned in period (IAM ticket export)",
        method="Simple random, seeded", size="25",
        rule="Attribute: all three attributes = Y.\nControl: 0 exceptions = Effective; 1 or more = Not effective (deficiency).",
        auto="No"),
    "ITGC-AC-02": dict(
        design="Walk through the leaver process: HR termination in HRIS triggers an IAM ticket; inspect the leaver procedure and SLA.",
        oe="1. Obtain the HR termination listing for the period and the IAM deprovisioning log; reconcile counts.\n2. Select a random sample of terminations.\n3. For each, compare HR termination date to SSO disable date; compute business days (NETWORKDAYS - 1).",
        population="HR terminations in period (HRIS report), matched to IAM log",
        method="Simple random, seeded", size="25",
        rule="Attribute: business days to disable <= SLA (1).\nControl: 0 exceptions = Effective; 1 or more = Not effective.",
        auto="Candidate: join HRIS and IdP logs nightly"),
    "ITGC-AC-03": dict(
        design="Inspect the review procedure; confirm the review population is generated from the systems (not from memory) and the reviewer is independent of the admins.",
        oe="1. Obtain the list of quarterly reviews.\n2. Select 2 quarters.\n3. Inspect sign-off, completion date and evidence that requested removals were completed.",
        population="Quarterly privileged access reviews in period (3)",
        method="Frequency-based (quarterly = 2)", size="2",
        rule="Attribute: completed <= 10 business days after quarter end; removals completed <= 5 business days; sign-off attached.\nControl: 0 exceptions = Effective.",
        auto="No"),
    "ITGC-AC-04": dict(
        design="Confirm the hardening standard (CIS Ubuntu 24.04 LTS Benchmark, SSH and password aging sections) is approved and applied through the server build process.",
        oe="1. Run automation/cis_ssh_auth_check.py on the in-scope host with sudo.\n2. Script captures `sshd -T`, /etc/login.defs and sshd_config permissions as raw evidence.\n3. Script evaluates 12 checks and writes a hashed JSON result.",
        population="In-scope Linux host(s)",
        method="Automated, full configuration (test of one per host per run)", size="All checks",
        rule="Check: setting meets expected value.\nControl: all 12 checks PASS = Effective; any FAIL = Not effective.",
        auto="Yes: automation/cis_ssh_auth_check.py"),
    "ITGC-CM-01": dict(
        design="Walk through the change process; inspect the change policy and CAB charter; confirm emergency changes still require approval.",
        oe="1. Obtain the population of production changes from the ticketing system and reconcile to deployment logs.\n2. Select a random sample.\n3. Inspect: approval date before deploy date, test evidence referenced, approver independent of requester.",
        population="Production changes deployed in period (ticket export)",
        method="Simple random, seeded", size="25",
        rule="Attribute: all three attributes = Y.\nControl: 0 exceptions = Effective.",
        auto="Candidate: CI pipeline gate blocks deploy without approved ticket"),
    "ITGC-CM-02": dict(
        design="Inspect the role design: prod-deployer role assignable only to SRE and the CI service account.",
        oe="1. Obtain the full list of principals and roles from the deploy platform as of the test date.\n2. Test 100% of principals for developer accounts holding prod-deployer.",
        population="All principals in the deployment platform (29)",
        method="Full population", size="All",
        rule="Attribute: no principal on the Engineering - Developer team holds prod-deployer.\nControl: 0 conflicts = Effective.",
        auto="Candidate: daily role export with the same rule"),
    "ITGC-BR-01": dict(
        design="Inspect backup configuration and the alerting rule that opens an incident on job failure.",
        oe="1. Obtain the backup job log for the period.\n2. Select a random sample of days.\n3. For failed jobs, inspect the incident ticket and confirm a successful rerun within 1 day.",
        population="Nightly backup jobs in period (273)",
        method="Frequency-based (daily = 25), seeded", size="25",
        rule="Attribute: job succeeded, or failure had ticket and rerun within SLA.\nControl: 0 exceptions = Effective.",
        auto="Candidate: query backup API for failures without tickets"),
    "ITGC-BR-02": dict(
        design="Inspect the DR/restore test plan and RTO definition.",
        oe="1. Obtain restore test records.\n2. Test every occurrence in the period (2).\n3. Inspect restore duration vs RTO, integrity check result and sign-off.",
        population="Restore tests in period (2)",
        method="All occurrences (semi-annual)", size="2",
        rule="Attribute: restore hours <= RTO, integrity PASS, signed off.\nControl: 0 exceptions = Effective.",
        auto="No"),
    "ITGC-PM-01": dict(
        design="Confirm the patch policy and SLA; confirm in-scope hosts are enrolled in automatic security updates or a patch tool.",
        oe="1. Run `sudo apt-get update`, then automation/lynis_patch_check.py with sudo.\n2. Script keeps lynis-report.dat, lynis.log and `apt list --upgradable` as raw evidence.\n3. Script evaluates 3 checks, with apt used to corroborate Lynis.",
        population="In-scope Linux host(s)",
        method="Automated (test of one per host per run)", size="All checks",
        rule="Check: no PKGS-7392 warning, zero vulnerable packages, zero pending -security upgrades.\nControl: all 3 PASS = Effective. Hardening index is a KPI only.",
        auto="Yes: automation/lynis_patch_check.py"),
    "ITGC-LM-01": dict(
        design="Inspect SIEM alert rules and the weekly review procedure; confirm reviewers are independent of the admins being monitored.",
        oe="1. Obtain the weekly review tickets.\n2. Select a random sample of weeks.\n3. Inspect review date vs week end, escalation tickets for anomalies, attached SIEM report.",
        population="Weekly reviews in period (39)",
        method="Frequency-based (weekly = 10), seeded", size="10",
        rule="Attribute: reviewed <= 3 business days after week end; anomalies escalated; report attached.\nControl: 0 exceptions = Effective.",
        auto="Candidate: ticket SLA report"),
    "ITGC-AI-01": dict(
        design="Confirm the AI intake procedure requires registration before production or pilot use, and that discovery sources cover API egress, stored AI credentials, SaaS AI features and ML endpoints.",
        oe="1. Export the AI system register.\n2. Export AI signals from each discovery source for the period (egress proxy LLM endpoints, secrets manager AI keys, SSO app catalog AI apps, ML platform endpoints).\n3. Reconcile 100% of signals to the register; for matches, confirm owner, intake approval and non-retired state.",
        population="Discovered AI integrations in period (12) vs AI register (8 systems)",
        method="Full population reconciliation", size="All",
        rule="Attribute: signal maps to a register entry with owner, intake approval and active state.\nControl: 0 unmatched signals = Effective. Any unregistered AI is escalated, not risk-accepted by the tester.",
        auto="Candidate: scheduled job joining discovery exports to the register"),
    "ITGC-AI-02": dict(
        design="Inspect the non-human identity standard: owner required, scope review at issuance, secrets manager mandatory, 90-day rotation.",
        oe="1. Export all credentials tagged to AI systems from the secrets manager and IdP.\n2. Test 100%: owner present, scopes contain no admin or wildcard grant, stored in a managed store, rotated within 90 days of the test date.\n3. For agents, confirm write scopes stop at propose/draft where the register says a human approves.",
        population="AI non-human credentials (12)",
        method="Full population", size="All",
        rule="Attribute: all four attributes = Y.\nControl: 0 exceptions = Effective.",
        auto="Candidate: nightly secrets-manager metadata check"),
    "ITGC-AI-03": dict(
        design="Inspect the AI change procedure: which change types are in scope, the evaluation suite (guardrail, jailbreak and regression tests), and when security review is mandatory.",
        oe="1. Obtain AI changes deployed in period and reconcile to deployment history.\n2. Select a random sample.\n3. Inspect approval before deploy and approver independence, evaluation PASS completed before deploy, and security review for tool-permission changes.",
        population="AI system changes deployed in period (38)",
        method="Simple random, seeded", size="15",
        rule="Attribute: all applicable attributes = Y.\nControl: 0 exceptions = Effective.",
        auto="Candidate: release pipeline blocks deploy without approved ticket and passing eval run"),
}


# ------------------------------------------------------------------ sample sheet specs
# Each spec: sheet name, csv, data columns (key, header, type), SLA inputs, attribute formulas.
# Attribute formulas use {r} for the row and {sla1}/{sla2} for absolute SLA cell refs.
SAMPLE_SPECS = [
    dict(cid="ITGC-AC-01", sheet="AC-01 Sample", csv="ITGC-AC-01.csv", pop="ac01_access_requests.csv",
         cols=[("request_id", "Request ID", "s"), ("user_id", "User", "s"), ("system", "System", "s"),
               ("role_requested", "Role", "s"), ("requested_by", "Requested by", "s"),
               ("requested_on", "Requested on", "d"), ("approved_by", "Approved by", "s"),
               ("approved_on", "Approved on", "d"), ("provisioned_on", "Provisioned on", "d")],
         slas=[],
         attrs=[("A: Approval present", '=IF(G{r}<>"","Y","N")'),
                ("B: Approved on/before provisioning", '=IF(H{r}<=I{r},"Y","N")'),
                ("C: Approver independent of requester", '=IF(G{r}<>E{r},"Y","N")')],
         result='=IF(AND(J{r}="Y",K{r}="Y",L{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-AC-02", sheet="AC-02 Sample", csv="ITGC-AC-02.csv", pop="ac02_hr_terminations.csv",
         cols=[("employee_id", "Employee ID", "s"), ("department", "Dept", "s"),
               ("termination_date", "HR termination date", "d"), ("hr_ticket", "HR ticket", "s"),
               ("primary_account", "SSO account", "s"), ("sso_disabled_on", "SSO disabled on", "d"),
               ("iam_ticket", "IAM ticket", "s"), ("disabled_by", "Disabled by", "s")],
         slas=[("SLA: business days to disable", 1)],
         attrs=[("Business days to disable", "=NETWORKDAYS(C{r},F{r})-1"),
                ("A: Within SLA", '=IF(I{r}<={sla1},"Y","N")')],
         result='=IF(J{r}="Y","PASS","FAIL")'),
    dict(cid="ITGC-AC-03", sheet="AC-03 Sample", csv="ITGC-AC-03.csv", pop="ac03_privileged_access_reviews.csv",
         cols=[("review_id", "Review ID", "s"), ("quarter", "Quarter", "s"), ("quarter_end", "Quarter end", "d"),
               ("reviewer", "Reviewer", "s"), ("completed_on", "Completed on", "d"),
               ("accounts_reviewed", "Accounts reviewed", "n"), ("removals_requested", "Removals requested", "n"),
               ("removals_completed_on", "Removals completed on", "d"), ("signoff_evidence", "Sign-off evidence", "s")],
         slas=[("SLA: review within N business days of quarter end", 10),
               ("SLA: removals within N business days of review", 5)],
         attrs=[("A: Review timely", '=IF(NETWORKDAYS(C{r},E{r})-1<={sla1},"Y","N")'),
                ("B: Removals timely", '=IF(G{r}=0,"N/A",IF(NETWORKDAYS(E{r},H{r})-1<={sla2},"Y","N"))'),
                ("C: Sign-off attached", '=IF(I{r}<>"","Y","N")')],
         result='=IF(AND(J{r}="Y",OR(K{r}="Y",K{r}="N/A"),L{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-CM-01", sheet="CM-01 Sample", csv="ITGC-CM-01.csv", pop="cm01_change_tickets.csv",
         cols=[("change_id", "Change ID", "s"), ("system", "System", "s"), ("change_type", "Type", "s"),
               ("requested_by", "Requested by", "s"), ("requested_on", "Requested on", "d"),
               ("tested", "Tested (Y/N)", "s"), ("test_evidence_ref", "Test evidence", "s"),
               ("approved_by", "Approved by", "s"), ("approved_on", "Approved on", "d"),
               ("deployed_on", "Deployed on", "d"), ("deployed_by", "Deployed by", "s")],
         slas=[],
         attrs=[("A: Approved before deploy", '=IF(I{r}<J{r},"Y","N")'),
                ("B: Tested with evidence", '=IF(AND(F{r}="Y",G{r}<>""),"Y","N")'),
                ("C: Approver independent", '=IF(H{r}<>D{r},"Y","N")')],
         result='=IF(AND(L{r}="Y",M{r}="Y",N{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-CM-02", sheet="CM-02 Population", csv="ITGC-CM-02.csv", pop="cm02_prod_deploy_permissions.csv",
         cols=[("principal", "Principal", "s"), ("team", "Team", "s"), ("role", "Role", "s"),
               ("granted_on", "Granted on", "d"), ("last_reviewed", "Last reviewed", "d")],
         slas=[],
         attrs=[("Holds prod-deployer", '=IF(C{r}="prod-deployer","Y","N")'),
                ("A: No developer/prod conflict", '=IF(AND(F{r}="Y",B{r}="Engineering - Developer"),"N","Y")')],
         result='=IF(G{r}="Y","PASS","FAIL")'),
    dict(cid="ITGC-BR-01", sheet="BR-01 Sample", csv="ITGC-BR-01.csv", pop="br01_backup_job_log.csv",
         cols=[("job_date", "Job date", "d"), ("job", "Job", "s"), ("status", "Status", "s"),
               ("incident_ticket", "Incident ticket", "s"), ("rerun_success_on", "Rerun succeeded on", "d"),
               ("size_gb", "Size (GB)", "n")],
         slas=[("SLA: days to successful rerun", 1)],
         attrs=[("A: Ticket raised (if failed)", '=IF(C{r}="FAILED",IF(D{r}<>"","Y","N"),"N/A")'),
                ("B: Rerun within SLA (if failed)", '=IF(C{r}="FAILED",IF(E{r}-A{r}<={sla1},"Y","N"),"N/A")')],
         result='=IF(C{r}="SUCCESS","PASS",IF(AND(G{r}="Y",H{r}="Y"),"PASS","FAIL"))'),
    dict(cid="ITGC-BR-02", sheet="BR-02 Population", csv="ITGC-BR-02.csv", pop="br02_restore_tests.csv",
         cols=[("test_id", "Test ID", "s"), ("performed_on", "Performed on", "d"),
               ("backup_restored", "Backup restored", "s"), ("target_env", "Target env", "s"),
               ("restore_hours", "Restore hours", "n"), ("rto_target_hours", "RTO target (h)", "n"),
               ("integrity_check", "Integrity check", "s"), ("signoff_by", "Signed off by", "s")],
         slas=[],
         attrs=[("A: RTO met", '=IF(E{r}<=F{r},"Y","N")'),
                ("B: Integrity verified", '=IF(G{r}="PASS","Y","N")'),
                ("C: Signed off", '=IF(H{r}<>"","Y","N")')],
         result='=IF(AND(I{r}="Y",J{r}="Y",K{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-LM-01", sheet="LM-01 Sample", csv="ITGC-LM-01.csv", pop="lm01_weekly_log_reviews.csv",
         cols=[("review_id", "Review ID", "s"), ("week_ending", "Week ending", "d"),
               ("reviewed_on", "Reviewed on", "d"), ("reviewer", "Reviewer", "s"),
               ("anomalies_found", "Anomalies", "n"), ("escalation_ticket", "Escalation ticket", "s"),
               ("siem_report", "SIEM report", "s")],
         slas=[("SLA: business days after week end", 3)],
         attrs=[("A: Reviewed timely", '=IF(NETWORKDAYS(B{r},C{r})-1<={sla1},"Y","N")'),
                ("B: Anomalies escalated", '=IF(E{r}>0,IF(F{r}<>"","Y","N"),"N/A")'),
                ("C: Report attached", '=IF(G{r}<>"","Y","N")')],
         result='=IF(AND(H{r}="Y",OR(I{r}="Y",I{r}="N/A"),J{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-AI-01", sheet="AI-01 Reconciliation", csv="ITGC-AI-01.csv", pop="ai01_discovered_ai_integrations.csv",
         cols=[("discovery_id", "Discovery ID", "s"), ("source", "Discovery source", "s"),
               ("calling_service", "Calling service / users", "s"), ("first_seen", "First seen", "d"),
               ("last_seen", "Last seen", "d"), ("mapped_ai_id", "Mapped AI ID", "s")],
         slas=[],
         attrs=[("A: In AI register", '=IF(ISNUMBER(MATCH(F{r},\'AI Register\'!$A$5:$A$50,0)),"Y","N")'),
                ("B: Owner named", '=IF(G{r}="Y",IF(INDEX(\'AI Register\'!$D$5:$D$50,MATCH(F{r},\'AI Register\'!$A$5:$A$50,0))<>"","Y","N"),"N")'),
                ("C: Intake approved", '=IF(G{r}="Y",IF(INDEX(\'AI Register\'!$F$5:$F$50,MATCH(F{r},\'AI Register\'!$A$5:$A$50,0))<>"","Y","N"),"N")'),
                ("D: Not retired", '=IF(G{r}="Y",IF(INDEX(\'AI Register\'!$G$5:$G$50,MATCH(F{r},\'AI Register\'!$A$5:$A$50,0))<>"Retired","Y","N"),"N")')],
         result='=IF(AND(G{r}="Y",H{r}="Y",I{r}="Y",J{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-AI-02", sheet="AI-02 Population", csv="ITGC-AI-02.csv", pop="ai02_ai_nonhuman_credentials.csv",
         cols=[("credential_id", "Credential ID", "s"), ("ai_id", "AI ID", "s"), ("identity_type", "Identity type", "s"),
               ("owner", "Owner", "s"), ("scopes", "Scopes", "s"), ("stored_in", "Stored in", "s"),
               ("last_rotated", "Last rotated", "d")],
         slas=[("Test date", TEST_DATE), ("SLA: max days since rotation", 90)],
         attrs=[("A: Owner named", '=IF(D{r}<>"","Y","N")'),
                ("B: No admin/wildcard scope", '=IF(AND(ISERROR(SEARCH("~*",E{r})),ISERROR(SEARCH("admin",E{r}))),"Y","N")'),
                ("C: Managed store", '=IF(OR(F{r}="secrets-manager",F{r}="IdP"),"Y","N")'),
                ("D: Rotated within SLA", '=IF({sla1}-G{r}<={sla2},"Y","N")')],
         result='=IF(AND(H{r}="Y",I{r}="Y",J{r}="Y",K{r}="Y"),"PASS","FAIL")'),
    dict(cid="ITGC-AI-03", sheet="AI-03 Sample", csv="ITGC-AI-03.csv", pop="ai03_ai_change_log.csv",
         cols=[("change_id", "Change ID", "s"), ("ai_id", "AI ID", "s"), ("change_type", "Change type", "s"),
               ("requested_by", "Requested by", "s"), ("approved_by", "Approved by", "s"),
               ("approved_on", "Approved on", "d"), ("eval_run_ref", "Eval run", "s"),
               ("eval_completed_on", "Eval completed", "d"), ("eval_result", "Eval result", "s"),
               ("security_review_ref", "Security review", "s"), ("deployed_on", "Deployed on", "d")],
         slas=[],
         attrs=[("A: Approved before deploy, independent", '=IF(AND(F{r}<K{r},E{r}<>D{r}),"Y","N")'),
                ("B: Eval passed before deploy", '=IF(AND(I{r}="PASS",H{r}<=K{r},G{r}<>""),"Y","N")'),
                ("C: Security review (tool permission)", '=IF(C{r}="Tool permission",IF(J{r}<>"","Y","N"),"N/A")')],
         result='=IF(AND(L{r}="Y",M{r}="Y",OR(N{r}="Y",N{r}="N/A")),"PASS","FAIL")'),
]

HEAD_ROWS = 9  # table header row on sample sheets


def build_sample_sheet(wb, spec, ctrl_name, proc):
    ws = wb.create_sheet(spec["sheet"])
    rows = read_csv(SAMPLES / spec["csv"])
    title(ws, f"{spec['cid']}  {ctrl_name}", "Fictional evidence. Row-level attributes and the result column are formulas.")

    ncols = len(spec["cols"]) + len(spec["attrs"]) + 1
    first, last = HEAD_ROWS + 1, HEAD_ROWS + len(rows)
    res_col = get_column_letter(ncols)
    id_col = "A"

    labels = [("Sample source", f"evidence/fictional/samples/{spec['csv']}  (population: populations/{spec['pop']})"),
              ("Items tested", f"=COUNTA({id_col}{first}:{id_col}{last})"),
              ("Exceptions", f'=COUNTIF({res_col}{first}:{res_col}{last},"FAIL")'),
              ("Pass/fail rule", proc["rule"])]
    for i, (k, v) in enumerate(labels, 3):
        ws.cell(row=i, column=1, value=k).font = font(bold=True)
        c = ws.cell(row=i, column=2, value=v)
        c.font = font(bold=k == "Exceptions")
        c.alignment = Alignment(wrap_text=False, vertical="top")
    ws.cell(row=6, column=2).alignment = Alignment(wrap_text=True, vertical="top")
    ws.merge_cells(start_row=6, start_column=2, end_row=6, end_column=min(ncols, 8))
    ws.row_dimensions[6].height = 30

    # SLA inputs (yellow) on rows 7-8, referenced absolutely by the attribute formulas
    sla_refs = {}
    for j, (label, val) in enumerate(spec["slas"], 1):
        r = 6 + j
        lc = ws.cell(row=r, column=1, value=label)
        lc.font = font(bold=True)
        lc.alignment = WRAP
        ws.row_dimensions[r].height = 28
        vc = ws.cell(row=r, column=2, value=val)
        body(vc, fill=INPUT_FILL, center=True, fmt="yyyy-mm-dd" if isinstance(val, date) else None)
        sla_refs[f"sla{j}"] = f"$B${r}"

    headers = [h for _, h, _ in spec["cols"]] + [a for a, _ in spec["attrs"]] + ["Result"]
    widths = [24] + [16] * (ncols - 1)
    header_row(ws, HEAD_ROWS, headers, widths)
    for k in range(len(spec["cols"]) + 1, ncols + 1):
        ws.cell(row=HEAD_ROWS, column=k).fill = PatternFill("solid", fgColor="2E75B6")

    for i, row in enumerate(rows):
        r = first + i
        for j, (key, _, typ) in enumerate(spec["cols"], 1):
            v = row[key]
            if v == "":
                v = None
            elif typ == "d":
                v = date.fromisoformat(v)
            elif typ == "n":
                v = float(v) if "." in v else int(v)
            c = ws.cell(row=r, column=j, value=v)
            body(c, wrap=False, fmt="yyyy-mm-dd" if typ == "d" else None)
        for j, (_, f) in enumerate(spec["attrs"], len(spec["cols"]) + 1):
            c = ws.cell(row=r, column=j, value=f.format(r=r, **sla_refs))
            body(c, center=True, fill=GREY_FILL)
        c = ws.cell(row=r, column=ncols, value=spec["result"].format(r=r))
        body(c, center=True, bold=True)
    status_cf(ws, f"{get_column_letter(len(spec['cols']) + 1)}{first}:{res_col}{last}")
    ws.freeze_panes = ws.cell(row=first, column=2)
    return {"items": f"='{spec['sheet']}'!$B$4", "exceptions": f"='{spec['sheet']}'!$B$5",
            "pop": pop_count(spec["pop"])}


def main():
    wb = Workbook()

    # ---------------- Cover
    ws = wb.active
    ws.title = "Cover"
    title(ws, "ITGC Testing Workbook: Solidian Pay (fictional)")
    info = [
        ("Purpose", "Test the design and operating effectiveness of 10 IT general controls and 3 AI governance controls, with repeatable procedures, raw evidence and pass/fail logic suitable for automation."),
        ("Entity", "Solidian Pay, a fictional payments company. All manual-test evidence is fictional; the two automated tests run against a Linux VM owned by the tester."),
        ("Audit period", PERIOD),
        ("Tester", TESTER),
        ("Test date", TEST_DATE),
        ("Sampling seed", SEED),
        ("Re-perform sampling", "python scripts/fictional_data.py  (same seed = same sample)"),
        ("Run automated tests", "sudo ./automation/run_all.sh  (writes raw evidence, then updates the 'Automated Runs' sheet)"),
    ]
    for i, (k, v) in enumerate(info, 3):
        ws.cell(row=i, column=1, value=k).font = font(bold=True)
        c = ws.cell(row=i, column=2, value=v)
        c.font = font()
        c.alignment = WRAP
        if isinstance(v, date):
            c.number_format = "yyyy-mm-dd"
            c.alignment = Alignment(horizontal="left")
        if isinstance(v, int):
            c.alignment = Alignment(horizontal="left")
    r = 13
    ws.cell(row=r, column=1, value="Legend").font = font(bold=True, size=11, color=NAVY)
    legend = [(INPUT_FILL, "Tester input (SLA thresholds, reviewer sign-off): edit these"),
              (GREY_FILL, "Formula: row-level test attribute (do not overwrite)"),
              (PASS_FILL, "PASS / EFFECTIVE"), (FAIL_FILL, "FAIL / NOT EFFECTIVE / open finding"),
              (WARN_FILL, "NOT RUN: automated test has not produced a result yet")]
    for i, (fill, txt) in enumerate(legend, r + 1):
        ws.cell(row=i, column=1).fill = fill
        ws.cell(row=i, column=1).border = BORDER
        ws.cell(row=i, column=2, value=txt).font = font()
    r = 20
    ws.cell(row=r, column=1, value="Sheets").font = font(bold=True, size=11, color=NAVY)
    sheets = [("Control Matrix", "The 13 controls, risks and framework mappings (incl. ISO 42001, NIST AI RMF, SP 800-53)"),
              ("Test Procedures", "Design and operating-effectiveness procedures, sample method, pass/fail rules"),
              ("Sampling Method", "Sample sizes by control frequency and how selection is reproduced"),
              ("Results Summary", "Conclusion per control, driven by formulas from the sample sheets and automated runs"),
              ("Findings Log", "Exceptions, severity, owner, remediation and retest"),
              ("Automated Runs", "One row per automated test run, with evidence hashes (filled by automation/update_workbook.py)"),
              ("AI Register", "Fictional AI system register used by the AI-01 reconciliation"),
              ("XX-NN Sample", "Tested items for each manual control, with row-level attributes")]
    for i, (s, d) in enumerate(sheets, r + 1):
        ws.cell(row=i, column=1, value=s).font = font(bold=True)
        ws.cell(row=i, column=2, value=d).font = font()
    ws.cell(row=29, column=1, value="Framework mappings are the tester's judgment against NIST CSF 2.0, ISO/IEC 27001:2022, CIS Controls v8, ISO/IEC 42001:2023, NIST AI RMF 1.0 and NIST SP 800-53 Rev. 5; verify against current framework text before reuse.").font = font(italic=True, color="595959")
    ws.column_dimensions["A"].width = 24
    ws.column_dimensions["B"].width = 110

    # ---------------- Control Matrix
    ws = wb.create_sheet("Control Matrix")
    title(ws, "Control Matrix", "In-scope IT general controls")
    hdr = ["Control ID", "Domain", "SOX ITGC area", "Control description", "Risk addressed", "Frequency",
           "Type", "Nature", "Control owner", "NIST CSF 2.0", "ISO 27001:2022 Annex A", "CIS Controls v8",
           "ISO/IEC 42001:2023 Annex A", "NIST AI RMF 1.0", "NIST SP 800-53 Rev. 5"]
    header_row(ws, 4, hdr, [12, 12, 16, 52, 40, 14, 11, 18, 16, 16, 14, 14, 16, 18, 16])
    for i, c in enumerate(CONTROLS, 5):
        for j, v in enumerate(list(c) + list(AI_MAPS[c[0]]), 1):
            body(ws.cell(row=i, column=j, value=v), bold=(j == 1))
    ws.freeze_panes = "B5"
    ws.auto_filter.ref = f"A4:O{4 + len(CONTROLS)}"

    # ---------------- Test Procedures
    ws = wb.create_sheet("Test Procedures")
    title(ws, "Test Procedures", "Repeatable steps; anyone following these should reach the same result")
    hdr = ["Control ID", "Test of design", "Test of operating effectiveness", "Population and source",
           "Sample method", "Sample size", "Pass/fail rule", "Automated?"]
    header_row(ws, 4, hdr, [12, 42, 58, 30, 22, 10, 44, 24])
    for i, c in enumerate(CONTROLS, 5):
        p = PROCEDURES[c[0]]
        for j, v in enumerate([c[0], p["design"], p["oe"], p["population"], p["method"], p["size"], p["rule"], p["auto"]], 1):
            body(ws.cell(row=i, column=j, value=v), bold=(j == 1))
    ws.freeze_panes = "B5"

    # ---------------- Sampling Method
    ws = wb.create_sheet("Sampling Method")
    title(ws, "Sampling Method", "Common external-audit practice for attribute testing; exact tables vary by firm")
    header_row(ws, 4, ["Control frequency / population", "Typical sample size", "Used here for"], [34, 20, 40])
    table = [("Annual", "1", "-"), ("Semi-annual", "1 to 2 (test all)", "ITGC-BR-02 (2)"),
             ("Quarterly", "2", "ITGC-AC-03"), ("Monthly", "2 to 5", "-"), ("Weekly", "5 to 15", "ITGC-LM-01 (10)"),
             ("Daily", "20 to 40", "ITGC-BR-01 (25)"),
             ("Per occurrence (transaction population, 50+ items)", "25 to 60", "ITGC-AC-01, AC-02, CM-01 (25)"),
             ("Per occurrence (population under 50)", "10 to 25", "ITGC-AI-03 (15 of 38)"),
             ("Configuration / role / credential listing, reconciliation", "100% of population", "ITGC-CM-02, AI-01, AI-02"),
             ("Automated control", "Test of one, plus confirm no change to the logic during the period", "ITGC-AC-04, ITGC-PM-01")]
    for i, row in enumerate(table, 5):
        for j, v in enumerate(row, 1):
            body(ws.cell(row=i, column=j, value=v))
    notes = ["Selection: simple random sampling without replacement using Python random.Random(seed).sample() over the sorted population IDs.",
             f"Seed: {SEED}. Re-running scripts/fictional_data.py reproduces the identical sample, so a reviewer can re-perform the selection.",
             "Tolerable exceptions: 0. With samples of this size, one exception means the control cannot be concluded effective without extending testing.",
             "Population completeness: in a real engagement, reconcile each population to its source system (record counts, date range) before sampling."]
    for i, n in enumerate(notes, 17):
        c = ws.cell(row=i, column=1, value=n)
        c.font = font()
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=3)
        c.alignment = WRAP
        ws.row_dimensions[i].height = 28

    # ---------------- sample sheets (built before summary so refs exist)
    refs = {}
    names = {c[0]: c[3] for c in CONTROLS}
    short = {
        "ITGC-AC-01": "User access provisioning approved", "ITGC-AC-02": "Timely deprovisioning of leavers",
        "ITGC-AC-03": "Quarterly privileged access review", "ITGC-AC-04": "Server authentication hardening (CIS)",
        "ITGC-CM-01": "Changes tested and approved", "ITGC-CM-02": "Segregation of dev and prod deploy",
        "ITGC-BR-01": "Backup monitoring and failure resolution", "ITGC-BR-02": "Restore testing",
        "ITGC-PM-01": "Security patching (Lynis)", "ITGC-LM-01": "Weekly security log review",
        "ITGC-AI-01": "AI inventory reconciliation (shadow AI)", "ITGC-AI-02": "AI non-human identity hygiene",
        "ITGC-AI-03": "AI model/prompt/tool change control",
    }
    summary = wb.create_sheet("Results Summary")
    findings = wb.create_sheet("Findings Log")
    runs = wb.create_sheet("Automated Runs")
    reg = wb.create_sheet("AI Register")
    title(reg, "AI System Register (fictional)", "Source of truth that ITGC-AI-01 reconciles discovered AI signals against")
    reg_rows = read_csv(POPS / "ai01_ai_system_register.csv")
    rhdr = ["AI ID", "Name", "Purpose", "Owner", "Risk tier", "Intake approved on", "Lifecycle state",
            "Model source", "Human oversight", "Last review"]
    header_row(reg, 4, rhdr, [10, 26, 44, 16, 10, 14, 14, 28, 40, 12])
    keys = list(reg_rows[0].keys())
    for i, row in enumerate(reg_rows, 5):
        for j, k in enumerate(keys, 1):
            v = row[k]
            isd = k in ("intake_approved_on", "last_review")
            body(reg.cell(row=i, column=j, value=date.fromisoformat(v) if isd and v else v),
                 bold=(j == 1), fmt="yyyy-mm-dd" if isd else None)
    reg.freeze_panes = "B5"
    for spec in SAMPLE_SPECS:
        refs[spec["cid"]] = build_sample_sheet(wb, spec, short[spec["cid"]], PROCEDURES[spec["cid"]])

    # ---------------- Automated Runs
    ws = runs
    title(ws, "Automated Runs", "Appended by automation/update_workbook.py. Do not edit rows by hand; rerun the test instead.")
    hdr = ["Run ID", "Control ID", "Run at (UTC)", "Host", "OS", "Mode", "Checks total", "Checks failed",
           "Result", "Evidence folder", "Result JSON SHA-256", "Failed checks", "KPI / notes"]
    header_row(ws, 4, hdr, [22, 12, 20, 16, 20, 10, 10, 10, 10, 34, 30, 50, 30])
    status_cf(ws, "I5:I500")
    ws.freeze_panes = "C5"

    # ---------------- Results Summary
    ws = summary
    title(ws, "Results Summary", f"Period {PERIOD}. Conclusions are formulas; change an input on a sample sheet and they update.")
    hdr = ["Control ID", "Control", "Domain", "Nature", "Population size", "Items tested", "Exceptions",
           "Conclusion", "Evidence", "Finding ref", "Tester", "Date tested", "Reviewer"]
    header_row(ws, 4, hdr, [12, 34, 10, 22, 12, 12, 15, 16, 34, 12, 10, 12, 14])
    auto_rng = "'Automated Runs'!$B$5:$B$500"
    for i, c in enumerate(CONTROLS, 5):
        cid = c[0]
        r = i
        ws.cell(row=r, column=1, value=cid)
        ws.cell(row=r, column=2, value=short[cid])
        ws.cell(row=r, column=3, value=c[1])
        ws.cell(row=r, column=4, value=c[7])
        if cid in refs:
            spec = next(s for s in SAMPLE_SPECS if s["cid"] == cid)
            ws.cell(row=r, column=5, value=refs[cid]["pop"])
            ws.cell(row=r, column=6, value=refs[cid]["items"])
            ws.cell(row=r, column=7, value=refs[cid]["exceptions"])
            ws.cell(row=r, column=8, value=f'=IF(G{r}=0,"EFFECTIVE","NOT EFFECTIVE")')
            ws.cell(row=r, column=9, value=f"'{spec['sheet']}' sheet; evidence/fictional/samples/{spec['csv']}")
        else:
            ws.cell(row=r, column=5, value="1 host")
            ws.cell(row=r, column=6, value=f"=IFERROR(LOOKUP(2,1/({auto_rng}=A{r}),'Automated Runs'!$G$5:$G$500),0)")
            ws.cell(row=r, column=7, value=f"=IFERROR(LOOKUP(2,1/({auto_rng}=A{r}),'Automated Runs'!$H$5:$H$500),0)")
            ws.cell(row=r, column=8, value=(f"=IFERROR(IF(LOOKUP(2,1/({auto_rng}=A{r}),'Automated Runs'!$I$5:$I$500)=\"PASS\","
                                             f"\"EFFECTIVE\",\"NOT EFFECTIVE\"),\"NOT RUN\")"))
            ws.cell(row=r, column=9, value=f"=IFERROR(LOOKUP(2,1/({auto_rng}=A{r}),'Automated Runs'!$J$5:$J$500),\"Run automation/run_all.sh\")")
        ws.cell(row=r, column=10, value=f"=IFERROR(INDEX('Findings Log'!$A$5:$A$200,MATCH(A{r},'Findings Log'!$B$5:$B$200,0)),\"-\")")
        ws.cell(row=r, column=11, value=TESTER)
        ws.cell(row=r, column=12, value=TEST_DATE if cid in refs else f"=IFERROR(LEFT(LOOKUP(2,1/({auto_rng}=A{r}),'Automated Runs'!$C$5:$C$500),10),\"-\")")
        ws.cell(row=r, column=13, value=None)
        for j in range(1, 14):
            cell = ws.cell(row=r, column=j)
            body(cell, bold=(j == 1), center=j in (5, 6, 7, 8, 10, 11, 12),
                 fmt="yyyy-mm-dd" if j == 12 else None, fill=INPUT_FILL if j == 13 else None)
    last = 4 + len(CONTROLS)
    status_cf(ws, f"H5:H{last}")
    tr = last + 2
    for k, (lbl, f) in enumerate([("Effective", f'=COUNTIF(H5:H{last},"EFFECTIVE")'),
                                  ("Not effective", f'=COUNTIF(H5:H{last},"NOT EFFECTIVE")'),
                                  ("Not run", f'=COUNTIF(H5:H{last},"NOT RUN")'),
                                  ("Total controls", f"=COUNTA(A5:A{last})"),
                                  ("Open findings", "=COUNTIF('Findings Log'!$L$5:$L$200,\"Open\")")]):
        ws.cell(row=tr + k, column=7, value=lbl).font = font(bold=True)
        body(ws.cell(row=tr + k, column=8, value=f), bold=True, center=True)
    ws.cell(row=tr + 6, column=1, value="Reviewer column (yellow) is for the second-person review sign-off; leave blank until reviewed.").font = font(italic=True, color="595959")
    ws.freeze_panes = "C5"

    # ---------------- Findings Log
    ws = findings
    title(ws, "Findings Log", "Every failed control gets a row. Automated failures are appended by automation/update_workbook.py.")
    hdr = ["Finding ID", "Control ID", "Date identified", "Source", "Condition (what we found)",
           "Criteria (what should happen)", "Severity", "Root cause", "Owner", "Management action plan",
           "Due date", "Status", "Retest date", "Retest result", "Write-up"]
    header_row(ws, 4, hdr, [12, 12, 12, 14, 46, 34, 14, 40, 14, 44, 12, 10, 12, 12, 30])
    row = ["F-2026-001", "ITGC-AC-02", TEST_DATE, "Manual test",
           "=\"1 of \"&'AC-02 Sample'!$B$4&\" sampled terminations (E1120) had SSO access disabled 6 business days after the HR termination date (IAM-8117). Follow-up review of SSO logs found no logins after termination.\"",
           "SSO access disabled within 1 business day of HR termination date (Leaver procedure, control ITGC-AC-02).",
           "Deficiency (not significant)",
           "Leaver ticket routed to a queue owned by an analyst on leave; no SLA breach alert or backup assignee on the queue.",
           "IAM Lead",
           "1) Add backup assignee and auto-escalation at 1 business day. 2) Daily automated reconciliation of HRIS terminations vs active SSO accounts. 3) Re-train IAM ops on leaver SLA.",
           date(2027, 1, 29), "Open", date(2027, 3, 1), None,
           "findings/EXC-2026-001_ITGC-AC-02_deprovisioning.md"]
    row2 = ["F-2026-002", "ITGC-AI-01", TEST_DATE, "Manual test (reconciliation)",
            "=\"\"&'AI-01 Reconciliation'!$B$5&\" of \"&'AI-01 Reconciliation'!$B$4&\" discovered AI signals did not map to the AI register: DSC-11, an AI email-drafting browser extension authorized through the SSO app catalog by 14 Sales users since 2026-06-23. No intake, owner or risk assessment on record.\"",
            "All AI in use is registered through intake with a named owner before use (AI intake procedure, control ITGC-AI-01).",
            "Deficiency (not significant)",
            "SSO app catalog allows user self-consent to third-party apps; AI apps are not flagged for intake review.",
            "GRC Lead",
            "1) Escalated to GRC Lead and Sales leader for intake or removal decision (risk acceptance sits with the risk owner, not the tester). 2) Require admin consent for third-party apps requesting mail scopes. 3) Add an AI-app flag to the SSO catalog review.",
            date(2027, 1, 15), "Open", date(2027, 2, 15), None,
            "findings/ESC-2026-002_ITGC-AI-01_unregistered_ai.md"]
    for rr, data in ((5, row), (6, row2)):
        for j, v in enumerate(data, 1):
            body(ws.cell(row=rr, column=j, value=v), bold=(j == 1),
                 fmt="yyyy-mm-dd" if isinstance(v, date) else None,
                 fill=INPUT_FILL if j in (12, 14) else None)
        ws.row_dimensions[rr].height = 120
    dv = DataValidation(type="list", formula1='"Open,In remediation,Closed,Risk accepted"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add("L5:L200")
    dv2 = DataValidation(type="list", formula1='"Deficiency (not significant),Significant deficiency,Material weakness,Observation"', allow_blank=True)
    ws.add_data_validation(dv2)
    dv2.add("G5:G200")
    status_cf(ws, "L5:L200")
    ws.freeze_panes = "B5"

    # sheet order
    order = ["Cover", "Results Summary", "Control Matrix", "Test Procedures", "Sampling Method",
             "Findings Log", "Automated Runs", "AI Register"] + [s["sheet"] for s in SAMPLE_SPECS]
    wb._sheets = [wb[n] for n in order]
    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
        ws.page_setup.orientation = "landscape"
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.tabColor = {"Cover": NAVY, "Results Summary": "00B050", "Findings Log": "C00000",
                                        "Automated Runs": "2E75B6"}.get(ws.title)
    wb.calculation.fullCalcOnLoad = True
    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
