# Exception write-up: EXC-2026-001

> **Fictional.** Solidian Pay is an invented company. The exception below was planted in the fictional dataset on purpose so the full exception-handling workflow could be shown.

| Field | Detail |
|---|---|
| Finding ID | F-2026-001 |
| Control | ITGC-AC-02, Timely deprovisioning of leavers |
| SOX ITGC area | Access to programs and data |
| Audit period | 2026-01-01 to 2026-09-30 (interim) |
| Test performed | Operating effectiveness, 25 of 64 terminations, simple random sample (seed 20261202) |
| Date identified | 2026-12-02 |
| Tester | Rani |
| Control owner | IAM Lead |
| Severity | Deficiency (not significant) |
| Status | Open |

## 1. Condition (what we found)

1 of 25 sampled terminations did not meet the control.

| Employee | HR termination date | SSO disabled on | Business days | IAM ticket |
|---|---|---|---|---|
| E1120 (Sales) | Thu 2026-01-22 | Fri 2026-01-30 | 6 | IAM-8117 |

The other 24 sampled terminations were disabled on the termination date or the next business day.

## 2. Criteria (what should happen)

Leaver procedure and control ITGC-AC-02: SSO access for a terminated employee is disabled within 1 business day of the HR termination date.

## 3. Cause (why it happened)

Per inquiry with the IAM Lead (fictional; in a real engagement I would corroborate this against the IAM-8117 assignment history): the leaver ticket was auto-assigned to an IAM analyst who was on planned leave. The queue had no backup assignee and no alert when a leaver ticket passed its SLA. The ticket was picked up when the analyst returned.

This is a process design gap (single point of failure in ticket routing), not a one-off human error. That matters for the fix: retraining alone would not have prevented it.

## 4. Effect (why it matters)

For 6 business days a former employee held a working SSO account that federates into payments-core, merchant-portal and ledger-db. A terminated user with live access could view or change financial data with no business purpose and no accountability.

## 5. Additional procedures performed

An exception in a sample does not by itself tell you whether harm occurred, so I performed follow-up work before rating severity:

1. **Access used?** Reviewed the SSO system log extract for the account from termination to disablement (`evidence/fictional/ac02_exception_followup_sso_log.csv`). Result: 0 successful and 0 failed logins. No evidence the access was used.
2. **Isolated or systemic?** The failure mechanism (unattended queue) could affect any leaver while the assignee is away. I did not extend the sample in this exercise; in a real engagement I would either extend testing or test the full population of 64, since a full HR-to-IdP reconciliation is cheap to run.
3. **Downstream accounts:** Not performed in this exercise. In a real engagement I would confirm the user had no local (non-SSO) accounts on in-scope systems, because disabling SSO would not remove those.

## 6. Severity rationale

Rated **deficiency (not significant)** because:

- the exception rate is 1 of 25 with a clear, single cause;
- the follow-up log review found no use of the access;
- the user held a standard (non-privileged) Sales role.

It would move up to significant deficiency if extended testing found more late removals, if the account had been used after termination, or if the user had held privileged access. Final severity is management's and the external auditor's call; this rating is the tester's recommendation.

## 7. Recommendation

1. Add a backup assignee to the leaver queue and auto-escalate any leaver ticket open past 1 business day.
2. Add a detective layer: a daily automated reconciliation of HRIS terminations against active SSO accounts, alerting on any match. This also makes the control testable at 100% instead of by sample.
3. Brief IAM operations on the leaver SLA and the escalation path.

## 8. Management response

> *Placeholder written for the exercise; in practice this is written by the control owner, not the tester.*

Management agrees with the finding. Actions 1 and 3 will be complete by 2027-01-15; action 2 (automated reconciliation) by 2027-01-29. Owner: IAM Lead.

## 9. Retest plan

After the due date, select a new sample of terminations from the post-remediation period (minimum 25, or full population if under 25) and confirm the escalation rule and daily reconciliation operated. Close F-2026-001 only after a clean retest. Planned retest: 2027-03-01.
