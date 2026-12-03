"""
Fictional evidence generator and reproducible sample selector.

Everything here is FICTIONAL. Solidian Pay is an invented fintech; no record
below describes a real person, system or company.

Run:
    python scripts/fictional_data.py

Writes:
    evidence/fictional/populations/*.csv   full populations (what the auditee hands over)
    evidence/fictional/samples/*.csv       the items selected for testing

Sample selection is seeded, so anyone who reruns this gets the same sample.
That is the point: a reviewer can re-perform the selection and confirm the
tester did not cherry-pick items.
"""
from __future__ import annotations

import csv
import random
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POP_DIR = ROOT / "evidence" / "fictional" / "populations"
SAMPLE_DIR = ROOT / "evidence" / "fictional" / "samples"

PERIOD_START = date(2026, 1, 1)
PERIOD_END = date(2026, 9, 30)
SAMPLE_SEED = 20261202  # documented in the workbook so the selection can be re-performed

# Sample sizes by control frequency / population type. See docs/sampling_methodology.md
SAMPLE_SIZES = {
    "ITGC-AC-01": 25,  # transaction-based population (access requests)
    "ITGC-AC-02": 25,  # transaction-based population (terminations)
    "ITGC-AC-03": 2,   # quarterly control
    "ITGC-CM-01": 25,  # transaction-based population (changes)
    "ITGC-CM-02": None,  # full population (configuration inspection, test of one listing)
    "ITGC-BR-01": 25,  # daily control
    "ITGC-BR-02": None,  # semi-annual control, test every occurrence in period
    "ITGC-LM-01": 10,  # weekly control
    "ITGC-AI-01": None,  # full population (every discovered AI integration reconciled to the register)
    "ITGC-AI-02": None,  # full population (every AI non-human credential)
    "ITGC-AI-03": 15,  # transaction-based population under 50 items (AI changes)
}

SYSTEMS = ["payments-core", "ledger-db", "merchant-portal", "okta-sso", "aws-prod"]


# ---------------------------------------------------------------- helpers
def select_sample(ids: list[str], n: int | None, seed: int = SAMPLE_SEED) -> list[str]:
    """Simple random sample without replacement, seeded and order-independent."""
    ids = sorted(ids)
    if n is None or n >= len(ids):
        return ids
    return sorted(random.Random(seed).sample(ids, n))


def business_days_after(d: date, n: int) -> date:
    while n > 0:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def weekday_on_or_after(d: date) -> date:
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def rand_date(rng: random.Random, start: date = PERIOD_START, end: date = PERIOD_END) -> date:
    return weekday_on_or_after(start + timedelta(days=rng.randint(0, (end - start).days - 3)))


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def iso(d) -> str:
    return d.isoformat() if d else ""


# ---------------------------------------------------------------- populations
def gen_access_requests(rng):
    rows = []
    for i in range(1, 181):
        req = rand_date(rng)
        appr = business_days_after(req, rng.choice([0, 0, 1, 1, 2]))
        prov = business_days_after(appr, rng.choice([0, 1, 1, 2]))
        requester = f"mgr.{rng.randint(1, 30):03d}"
        approver = f"own.{rng.randint(1, 8):02d}"  # system owners, never the requester
        rows.append({
            "request_id": f"REQ-{2600 + i}",
            "user_id": f"u{rng.randint(1000, 1999)}",
            "system": rng.choice(SYSTEMS),
            "role_requested": rng.choice(["read-only", "analyst", "operator", "support"]),
            "requested_by": requester,
            "requested_on": iso(req),
            "approved_by": approver,
            "approved_on": iso(appr),
            "provisioned_on": iso(prov),
        })
    return rows


def gen_terminations(rng):
    hr, iam = [], []
    for i in range(1, 65):
        emp = f"E{1100 + i}"
        term = rand_date(rng)
        disabled = business_days_after(term, rng.choice([0, 0, 0, 1]))
        hr.append({"employee_id": emp, "department": rng.choice(
            ["Finance", "Engineering", "Support", "Risk", "Sales", "Operations"]),
            "termination_date": iso(term), "hr_ticket": f"HR-{5000 + i}"})
        iam.append({"employee_id": emp, "primary_account": f"{emp.lower()}@solidianpay.example",
                    "sso_disabled_on": iso(disabled), "iam_ticket": f"IAM-{8000 + i}",
                    "disabled_by": rng.choice(["iam.ops01", "iam.ops02", "iam.ops03"])})
    return hr, iam


def gen_priv_reviews(rng):
    rows = []
    for q, q_end in [("2026-Q1", date(2026, 3, 31)), ("2026-Q2", date(2026, 6, 30)),
                     ("2026-Q3", date(2026, 9, 30))]:
        completed = business_days_after(q_end, rng.randint(4, 9))
        removals = rng.randint(0, 3)
        rows.append({
            "review_id": f"PAR-{q}", "quarter": q, "quarter_end": iso(q_end),
            "scope": "All admin/root accounts: payments-core, ledger-db, aws-prod",
            "reviewer": "it.director", "completed_on": iso(completed),
            "accounts_reviewed": rng.randint(28, 41), "removals_requested": removals,
            "removals_completed_on": iso(business_days_after(completed, rng.randint(1, 5))) if removals else "",
            "signoff_evidence": f"PAR-{q}-signed.pdf",
        })
    return rows


def gen_changes(rng):
    rows = []
    for i in range(1, 141):
        req = rand_date(rng)
        appr = business_days_after(req, rng.choice([1, 1, 2, 3]))
        deploy = business_days_after(appr, rng.choice([1, 2, 2, 3, 5]))
        rows.append({
            "change_id": f"CHG-{40100 + i}",
            "system": rng.choice(SYSTEMS[:4]),
            "change_type": rng.choice(["standard", "normal", "normal", "normal", "emergency"]),
            "requested_by": f"dev.{rng.randint(1, 25):03d}",
            "requested_on": iso(req),
            "tested": "Y",
            "test_evidence_ref": f"CI-RUN-{rng.randint(100000, 999999)}",
            "approved_by": f"cab.{rng.randint(1, 5):02d}",
            "approved_on": iso(appr),
            "deployed_on": iso(deploy),
            "deployed_by": rng.choice(["release.bot", "sre.01", "sre.02"]),
        })
    return rows


def gen_deploy_permissions(rng):
    rows = []
    for u in ["sre.01", "sre.02", "sre.03", "release.bot"]:
        rows.append({"principal": u, "team": "Site Reliability" if u != "release.bot" else "CI/CD service account",
                     "role": "prod-deployer", "granted_on": "2025-11-04", "last_reviewed": "2026-07-08"})
    for i in range(1, 26):
        rows.append({"principal": f"dev.{i:03d}", "team": "Engineering - Developer",
                     "role": rng.choice(["staging-deployer", "read-only"]),
                     "granted_on": "2025-11-04", "last_reviewed": "2026-07-08"})
    return rows


def gen_backup_log(rng):
    rows = []
    d = PERIOD_START
    inc = 700
    while d <= PERIOD_END:
        failed = rng.random() < 0.04
        if failed:
            inc += 1
        rows.append({
            "job_date": iso(d), "job": "nightly-full-ledger-db", "status": "FAILED" if failed else "SUCCESS",
            "incident_ticket": f"INC-{inc}" if failed else "",
            "rerun_success_on": iso(d + timedelta(days=1)) if failed else "",
            "size_gb": round(rng.uniform(410, 470), 1),
        })
        d += timedelta(days=1)
    return rows


def gen_restore_tests(rng):
    return [
        {"test_id": "RST-2026-H1", "performed_on": "2026-03-19", "backup_restored": "ledger-db 2026-03-17",
         "target_env": "dr-sandbox", "restore_hours": 2.6, "rto_target_hours": 4, "integrity_check": "PASS",
         "signoff_by": "it.director"},
        {"test_id": "RST-2026-H2", "performed_on": "2026-09-10", "backup_restored": "ledger-db 2026-09-08",
         "target_env": "dr-sandbox", "restore_hours": 3.1, "rto_target_hours": 4, "integrity_check": "PASS",
         "signoff_by": "it.director"},
    ]


def gen_log_reviews(rng):
    rows = []
    week_end = date(2026, 1, 4)  # first Sunday
    n = 0
    while week_end <= PERIOD_END:
        n += 1
        anomalies = rng.choice([0, 0, 0, 1, 2])
        rows.append({
            "review_id": f"LR-2026-W{n:02d}", "week_ending": iso(week_end),
            "reviewed_on": iso(business_days_after(week_end, rng.choice([1, 1, 2, 3]))),
            "reviewer": rng.choice(["secops.01", "secops.02"]),
            "anomalies_found": anomalies,
            "escalation_ticket": f"SEC-{3000 + n}" if anomalies else "",
            "siem_report": f"siem-weekly-{iso(week_end)}.pdf",
        })
        week_end += timedelta(days=7)
    return rows


# ---------------------------------------------------------------- AI governance populations
AI_REGISTER = [
    # ai_id, name, purpose, owner, risk_tier, intake_approved_on, lifecycle_state, model_source, human_oversight, last_review
    ("AI-001", "Dispute Assist", "GenAI drafts chargeback dispute responses for support agents", "support.lead", "High",
     "2026-02-10", "Production", "Third-party LLM API (Vendor A)", "Agent approves every draft before sending", "2026-08-14"),
    ("AI-002", "Fraud Triage Agent", "Agent pulls transaction history and proposes account holds", "riskops.lead", "High",
     "2026-04-02", "Production", "Third-party LLM API (Vendor A) + tools", "Analyst approves every proposed hold", "2026-09-03"),
    ("AI-003", "Merchant Onboarding Summarizer", "Summarizes KYB documents for onboarding analysts", "onboarding.lead", "Medium",
     "2026-03-05", "Production", "Third-party LLM API (Vendor B)", "Analyst reviews summary against source docs", "2026-07-22"),
    ("AI-004", "Engineering Code Assistant", "IDE coding assistant for engineering", "eng.director", "Medium",
     "2026-01-20", "Production", "Vendor SaaS", "Code review required before merge", "2026-07-30"),
    ("AI-005", "Policy Q&A", "RAG chatbot over internal policies", "grc.lead", "Low",
     "2026-05-12", "Pilot", "Third-party LLM API (Vendor B)", "Answers cite source policy; not authoritative", "2026-08-01"),
    ("AI-006", "Meeting Notes", "Vendor AI feature in video conferencing", "it.director", "Low",
     "2026-02-28", "Production", "Vendor SaaS feature", "Organizer reviews notes before sharing", "2026-06-18"),
    ("AI-007", "Chargeback Forecast Model", "ML model forecasting monthly chargeback volume", "finance.lead", "Medium",
     "2026-01-15", "Production", "In-house ML model", "Forecast reviewed by finance before use", "2026-07-09"),
    ("AI-008", "KYC OCR Pilot", "Document OCR pilot for KYC", "onboarding.lead", "Medium",
     "2025-10-01", "Retired", "Vendor SaaS", "n/a (retired)", "2026-03-31"),
]


def gen_ai_register():
    keys = ["ai_id", "name", "purpose", "owner", "risk_tier", "intake_approved_on", "lifecycle_state",
            "model_source", "human_oversight", "last_review"]
    return [dict(zip(keys, r)) for r in AI_REGISTER]


def gen_ai_discovered():
    # Signals gathered from three independent sources, each mapped to a register entry where one exists.
    rows = [
        ("egress proxy: LLM Vendor A API", "dispute-assist-svc", "2026-02-17", "2026-09-30", "AI-001"),
        ("secrets manager: LLM API key", "dispute-assist-svc", "2026-02-12", "2026-09-30", "AI-001"),
        ("egress proxy: LLM Vendor A API", "fraud-triage-agent", "2026-04-09", "2026-09-30", "AI-002"),
        ("IdP: agent service identity", "fraud-triage-agent", "2026-04-07", "2026-09-30", "AI-002"),
        ("egress proxy: LLM Vendor B API", "onboarding-svc", "2026-03-11", "2026-09-29", "AI-003"),
        ("SSO app catalog: coding assistant", "engineering (112 users)", "2026-01-26", "2026-09-30", "AI-004"),
        ("egress proxy: LLM Vendor B API", "policy-qa-svc", "2026-05-19", "2026-09-30", "AI-005"),
        ("SSO app catalog: conferencing AI notes", "all staff", "2026-03-02", "2026-09-30", "AI-006"),
        ("ML platform: model endpoint", "finance-forecast", "2026-01-21", "2026-09-28", "AI-007"),
        ("secrets manager: LLM API key", "fraud-triage-agent", "2026-04-07", "2026-09-30", "AI-002"),
        ("SSO app catalog: AI email-drafting browser extension", "sales (14 users)", "2026-06-23", "2026-09-30", ""),
        ("egress proxy: LLM Vendor A API", "dispute-assist-svc (staging)", "2026-02-15", "2026-09-30", "AI-001"),
    ]
    keys = ["discovery_id", "source", "calling_service", "first_seen", "last_seen", "mapped_ai_id"]
    return [dict(zip(keys, (f"DSC-{i:02d}",) + r)) for i, r in enumerate(rows, 1)]


def gen_ai_credentials():
    rows = [
        ("AI-001", "API key", "llm-vendor-a:inference", "2026-09-15"),
        ("AI-001", "Service account", "tickets:read; drafts:write", "2026-10-02"),
        ("AI-002", "Agent identity", "transactions:read; holds:propose", "2026-09-20"),
        ("AI-002", "API key", "llm-vendor-a:inference", "2026-09-20"),
        ("AI-002", "Service account", "case-mgmt:read; case-notes:write", "2026-10-11"),
        ("AI-003", "API key", "llm-vendor-b:inference", "2026-09-08"),
        ("AI-003", "Service account", "kyb-docs:read", "2026-09-08"),
        ("AI-005", "API key", "llm-vendor-b:inference", "2026-10-20"),
        ("AI-005", "Service account", "policy-library:read", "2026-10-20"),
        ("AI-007", "Service account", "ledger-analytics:read", "2026-09-29"),
        ("AI-007", "Model endpoint key", "forecast-endpoint:invoke", "2026-09-29"),
        ("AI-004", "SSO app grant", "repos:read (org-scoped)", "2026-11-03"),
    ]
    owners = {r[0]: r[3] for r in AI_REGISTER}
    out = []
    for i, (ai, typ, scopes, rot) in enumerate(rows, 1):
        out.append({"credential_id": f"NHI-{i:02d}", "ai_id": ai, "identity_type": typ, "owner": owners[ai],
                    "scopes": scopes, "stored_in": "secrets-manager" if typ != "SSO app grant" else "IdP",
                    "last_rotated": rot})
    return out


def gen_ai_changes(rng):
    types = ["Model version", "System prompt", "System prompt", "Tool permission", "Retrieval source", "Guardrail config"]
    rows = []
    for i in range(1, 39):
        ai = rng.choice(["AI-001", "AI-001", "AI-002", "AI-002", "AI-003", "AI-005"])
        ctype = rng.choice(types)
        if ctype == "Tool permission" and ai not in ("AI-002",):
            ctype = "System prompt"
        req = rand_date(rng, date(2026, 2, 15))
        appr = business_days_after(req, rng.choice([1, 2, 2, 3]))
        ev = business_days_after(req, rng.choice([0, 1, 1]))
        dep = business_days_after(max(appr, ev), rng.choice([1, 2, 3]))
        rows.append({
            "change_id": f"AIC-{300 + i}", "ai_id": ai, "change_type": ctype,
            "requested_by": f"ml.eng{rng.randint(1, 6):02d}", "approved_by": f"ai.cab{rng.randint(1, 3):02d}",
            "approved_on": iso(appr), "eval_run_ref": f"EVAL-{rng.randint(10000, 99999)}",
            "eval_completed_on": iso(ev), "eval_result": "PASS",
            "security_review_ref": f"SECREV-{rng.randint(100, 999)}" if ctype == "Tool permission" else "",
            "deployed_on": iso(dep),
        })
    return rows


# ---------------------------------------------------------------- main
def main() -> None:
    rng = random.Random(42)  # data-generation seed (separate from the sampling seed)

    access = gen_access_requests(rng)
    hr, iam = gen_terminations(rng)
    priv = gen_priv_reviews(rng)
    changes = gen_changes(rng)
    perms = gen_deploy_permissions(rng)
    backups = gen_backup_log(rng)
    restores = gen_restore_tests(rng)
    logrev = gen_log_reviews(rng)
    ai_rng = random.Random(4242)  # separate stream so AI data never shifts the ITGC data
    ai_register = gen_ai_register()
    ai_discovered = gen_ai_discovered()
    ai_creds = gen_ai_credentials()
    ai_changes = gen_ai_changes(ai_rng)

    # Planted exception (deliberate, for the exercise): one terminated employee whose
    # SSO account stayed active for 6 business days after termination.
    ac02_sample = select_sample([r["employee_id"] for r in hr], SAMPLE_SIZES["ITGC-AC-02"])
    planted = ac02_sample[6]
    term = date.fromisoformat(next(r for r in hr if r["employee_id"] == planted)["termination_date"])
    for r in iam:
        if r["employee_id"] == planted:
            r["sso_disabled_on"] = iso(business_days_after(term, 6))
            r["iam_ticket"] = "IAM-8117"

    pops = {
        "ac01_access_requests.csv": access,
        "ac02_hr_terminations.csv": hr,
        "ac02_iam_deprovisioning_log.csv": iam,
        "ac03_privileged_access_reviews.csv": priv,
        "cm01_change_tickets.csv": changes,
        "cm02_prod_deploy_permissions.csv": perms,
        "br01_backup_job_log.csv": backups,
        "br02_restore_tests.csv": restores,
        "lm01_weekly_log_reviews.csv": logrev,
        "ai01_ai_system_register.csv": ai_register,
        "ai01_discovered_ai_integrations.csv": ai_discovered,
        "ai02_ai_nonhuman_credentials.csv": ai_creds,
        "ai03_ai_change_log.csv": ai_changes,
    }
    for name, rows in pops.items():
        write_csv(POP_DIR / name, rows)

    # Follow-up evidence for the exception: authentication events for the late account
    # between termination and disablement (fictional SSO log extract).
    exc_rows = []
    d = term
    end = business_days_after(term, 6)
    while d <= end:
        exc_rows.append({"date": iso(d), "account": f"{planted.lower()}@solidianpay.example",
                         "successful_logins": 0, "failed_logins": 0, "source": "okta-sso system log export"})
        d += timedelta(days=1)
    write_csv(ROOT / "evidence" / "fictional" / "ac02_exception_followup_sso_log.csv", exc_rows)

    # Samples
    def sample_rows(rows, key, cid):
        keep = set(select_sample([r[key] for r in rows], SAMPLE_SIZES[cid]))
        return [r for r in rows if r[key] in keep]

    iam_by_emp = {r["employee_id"]: r for r in iam}
    ac02 = [{**h, **{k: v for k, v in iam_by_emp[h["employee_id"]].items() if k != "employee_id"}}
            for h in sample_rows(hr, "employee_id", "ITGC-AC-02")]
    samples = {
        "ITGC-AC-01.csv": sample_rows(access, "request_id", "ITGC-AC-01"),
        "ITGC-AC-02.csv": ac02,
        "ITGC-AC-03.csv": sample_rows(priv, "review_id", "ITGC-AC-03"),
        "ITGC-CM-01.csv": sample_rows(changes, "change_id", "ITGC-CM-01"),
        "ITGC-CM-02.csv": perms,
        "ITGC-BR-01.csv": sample_rows(backups, "job_date", "ITGC-BR-01"),
        "ITGC-BR-02.csv": restores,
        "ITGC-LM-01.csv": sample_rows(logrev, "review_id", "ITGC-LM-01"),
        "ITGC-AI-01.csv": ai_discovered,
        "ITGC-AI-02.csv": ai_creds,
        "ITGC-AI-03.csv": sample_rows(ai_changes, "change_id", "ITGC-AI-03"),
    }
    for name, rows in samples.items():
        write_csv(SAMPLE_DIR / name, rows)

    print(f"Populations: {', '.join(f'{k} ({len(v)})' for k, v in pops.items())}")
    print(f"Samples (seed {SAMPLE_SEED}): {', '.join(f'{k} ({len(v)})' for k, v in samples.items())}")
    print(f"Planted AC-02 exception: {planted}")


if __name__ == "__main__":
    main()
