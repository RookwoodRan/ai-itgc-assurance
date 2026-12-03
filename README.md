# AI and IT Control Assurance Workbook

The following is a control-testing workbook for a fictional payments company (Solidian Pay): 10 IT general controls plus 3 AI governance controls, with repeatable procedures, seeded sampling, row-level pass/fail logic, two automated tests run against a Linux VM I own, and a findings log with two exceptions written up and escalated the way an assurance analyst would.

Built for **GRC Engineering Club, Get Hired Month, Project 1**, and pointed at the role below.

## The job

**AI Security Governance Analyst, Kinaxis** (Security Strategy & Compliance).

The role turns approved AI security policy into controls, evidence expectations, assessments and audit-ready records, and tracks findings to verified closure, approved exception or escalation, without taking on risk-acceptance authority itself.

## The requirement it proves

| What the posting asks for | Where it is in this repo |
|---|---|
| Maintain records for in-scope AI systems and reconcile them with inventories owned by others; escalate unregistered AI | **ITGC-AI-01**: 100% reconciliation of AI signals from four discovery sources against the AI register. One unregistered AI app found and escalated: [`ESC-2026-002`](findings/ESC-2026-002_ITGC-AI-01_unregistered_ai.md) |
| Assess non-human identities, privileged access, APIs and secrets for AI and agents | **ITGC-AI-02**: every AI credential tested for owner, no admin or wildcard scope, managed storage, 90-day rotation; agent write scopes checked against the human approval gate in the register. **ITGC-AC-03, AC-04** cover privileged access and authentication on the hosts |
| Translate requirements into control and evidence expectations across lifecycle gates; evaluate design, implementation and testing evidence | **ITGC-AI-03**: model, prompt, tool-permission and guardrail changes tested for independent approval, a passing evaluation before release, and security review of tool-permission changes. *Test Procedures* sheet: design and operating-effectiveness steps for all 13 controls |
| Assess whether logging and monitoring are proportionate; verify evidence | **ITGC-LM-01** (weekly security log review) and the evidence-integrity design below: raw output hashed, linked from the workbook |
| Document exceptions, compensating controls and reassessment triggers; track to verified closure; risk acceptance stays with risk owners | *Findings Log* plus two write-ups. The automation records a passing retest on an open finding but **never closes it**; that stays a human decision. The AI escalation sets out options for the risk owner instead of accepting the risk |
| Audit-ready records and mappings to ISO/IEC 42001, NIST AI RMF, ISO/IEC 27001, NIST SP 800-53 | *Control Matrix*: every control mapped to all four, plus NIST CSF 2.0 and CIS v8. Where a control is plain IT security, the 42001 column says so instead of forcing a mapping |
| Dashboards and metrics on control coverage, findings and remediation | *Results Summary*: conclusions are formulas driven by the evidence sheets, with effective / not effective / not run / open-finding counts |

## What I built

| ID | Control | Nature | Result |
|---|---|---|---|
| ITGC-AI-01 | AI inventory reconciliation (shadow AI) | Full reconciliation | **Not effective** (1 of 12 signals unregistered; F-2026-002) |
| ITGC-AI-02 | AI non-human identity hygiene | Full population | Effective |
| ITGC-AI-03 | AI model / prompt / tool change control | Sample 15 of 38 | Effective |
| ITGC-AC-01 | User access provisioning approved | Manual | Effective |
| ITGC-AC-02 | Leavers deprovisioned within 1 business day | Manual | **Not effective** (1 of 25; F-2026-001) |
| ITGC-AC-03 | Quarterly privileged access review | Manual | Effective |
| ITGC-AC-04 | Server authentication hardening (CIS) | **Automated** | See *Automated Runs* |
| ITGC-CM-01 | Changes tested and approved before deploy | Manual | Effective |
| ITGC-CM-02 | Developers cannot deploy to production | Full population | Effective |
| ITGC-BR-01 | Backup failures ticketed and rerun within 1 day | Manual | Effective |
| ITGC-BR-02 | Semi-annual restore test meets RTO | Manual | Effective |
| ITGC-PM-01 | No outstanding security updates (Lynis + apt) | **Automated** | See *Automated Runs* |
| ITGC-LM-01 | Weekly security log review | Manual | Effective |

The AI controls sit on top of the ITGCs on purpose. An AI system is still software with identities, changes, data and logs; most AI security failures I would expect to find are ordinary control failures (an over-scoped key, an unreviewed change, an app nobody registered) in a new place.

**Workbook** (`workbook/ITGC_Testing_Workbook.xlsx`)

- *Control Matrix*, *Test Procedures* and *Sampling Method*: what each control is, how to test it, how much to test and why.
- *AI Register*: the fictional system register (owner, risk tier, intake date, lifecycle state, human oversight) that AI-01 reconciles against with `INDEX`/`MATCH`.
- One evidence sheet per manual control. Every test attribute and result is a formula, and SLAs are yellow input cells. Change the rotation SLA on *AI-02 Population* from 90 to 30 days and watch which credentials fail; the logic is inspectable, not asserted.
- *Results Summary*, *Findings Log*, *Automated Runs*.

**Automated tests** (`automation/`)

- `cis_ssh_auth_check.py` (ITGC-AC-04): tests the *effective* SSH configuration from `sshd -T`, plus password aging and file permissions; 12 checks aligned to the CIS Ubuntu Linux 24.04 LTS Benchmark.
- `lynis_patch_check.py` (ITGC-PM-01): Lynis audit corroborated by the package manager, so one misconfigured tool cannot produce a false pass. The hardening index is reported as a KPI, not used as the rule.
- `update_workbook.py`: records each run with a SHA-256 of its result; a FAIL opens a finding; a later PASS records the retest but leaves closure to a person.
- Both tests fail closed: missing evidence is a FAIL, not a skip. Unit tests in `tests/` check the rules against known-good and known-bad fixtures.

## How to run it

On an Ubuntu 24.04 VM you own (full walkthrough in [`docs/vm_setup_and_remediation.md`](docs/vm_setup_and_remediation.md)):

```bash
sudo apt-get install -y git python3 python3-openpyxl lynis openssh-server
git clone https://github.com/RookwoodRan/ai-itgc-assurance.git && cd ai-itgc-assurance
sudo ./automation/run_all.sh          # baseline: raw evidence + workbook update
# remediate per docs/, then:
sudo ./automation/run_all.sh          # retest
```

Anywhere with Python 3.10+:

```bash
pip install -r requirements.txt
pytest -q                             # pass/fail logic against fixtures
python scripts/fictional_data.py      # re-perform sample selection (same seed, same sample)
python scripts/build_workbook.py      # rebuild the workbook from scratch
```

## What I would do differently in production

- **Discovery is the control, not the register.** Ultimately, a register is only as good as what feeds it. In production I would pull AI signals continuously (egress to model endpoints, AI keys in the secrets manager, OAuth consents, SaaS AI features switched on by vendors, model endpoints in the ML platform) and alert on any signal without a register match, as opposed to reconciling quarterly. That would be the automate and continuous pillars of GRC engineering exemplified in practice: the control is tested by the system every day, not by a person once a quarter.
- **Agent permissions need runtime evidence, not just scope names.** AI-02 reads scopes from configuration. For agents I would also test what the agent actually did against its declared scope, using tool-call logs, because "holds:propose" only means something if nothing executes without the approval gate.
- **Evaluation evidence needs its own review.** AI-03 checks that an evaluation ran and passed. A real assessment would also ask whether the eval suite covers the threats in the system's threat model (MITRE ATLAS techniques, OWASP LLM risks such as prompt injection and excessive agency) and whether its thresholds changed between runs.
- **Population completeness first.** Reconcile every population to its source before sampling. A perfect test on an incomplete population doesn't really prove anything.
- **Patch SLA by age, and a fleet, not one VM.** Measure days since fix release against a severity SLA with a vulnerability scanner, run checks across every in-scope host, and use CIS-CAT or OpenSCAP instead of my hand-picked 12 checks.
- **Evidence in append-only storage,** with who ran each test, rather than a git repo the tester controls.
- **Independent review.** In a real engagement every conclusion would have to be reviewed by someone other than the tester. This is a solo project, so the Reviewer column is intentionally blank. (I thought about being funny and labeling the reviewer "un-rani" but ultimately decided to just leave it blank and let the spirit of segregation-of-duties win.)

## What this does not show

Being clear about scope is part of the job. This repo does not include a threat model of an AI system, a review of red-team or TEVV results, or a third-party AI vendor assessment. The AI evidence is fictional, so it shows test design and judgment, not results from a live AI platform. AI intake and an implementation register are covered in my other portfolio repo, [Solidian Pay GRC](https://github.com/RookwoodRan/solidian-pay-grc).

## What I learned

- **The status message and the evidence disagreed.** The VM's login banner said "0 updates can be applied." The patch check, after refreshing package lists, found 87 pending security updates. A dashboard that reports from stale data is not evidence; the test has to refresh its own inputs.
- **Two tools, two numbers: reconcile the sets, not the totals.** Lynis flagged 83 vulnerable packages; apt listed 87 pending security upgrades. A package-level comparison (`automation/reconcile_patch_sources.py`) showed all 83 Lynis findings match apt, and the entire gap is 4 apt-only Linux kernel metapackages. The likely cause, not verified, is that kernel updates install new packages rather than upgrading existing ones. Relying on Lynis alone would have missed the kernel updates, which is why the patch rule needs both sources. Thanks to Parapet Integrated Risk Management for suggesting the comparison!
- **"Fully patched" depends on the vendor's rollout.** After upgrading, two packages were still held back by Ubuntu's phased updates. They were not security updates, so the control passed, but it showed me that "no pending updates" depends on vendor timing as well as on whether you patched.
- **Passing a control is not the same as being well hardened.** Both automated controls passed on retest, but the Lynis hardening index only moved from 60 to 67 against a target of 70. That is why I report the index as a KPI and keep it out of the pass rule: one number hides what actually failed.
- **A stock image fails CIS on day one.** Default Ubuntu failed the SSH and password-aging checks out of the box. Hardening is not a default state; it is a control someone has to operate and someone else has to test.
- **Test the effective configuration, not the file.** `sshd -T` shows the values the daemon actually uses after defaults and drop-in files are applied.
- **Writing the pass/fail rule is the hard part.** Turning "access is removed timely" into a formula forced decisions a narrative procedure lets you skip: business or calendar days, which date counts as the start, what the SLA actually is.
- **The tester's job ends at a decision-ready escalation.** For the unregistered AI app, laying out options and the questions that decide between them was more useful than recommending removal, and it keeps risk acceptance with the risk owner.

- **Writing the pass/fail rule is the hard part.** Turning "credentials are rotated" into "test date minus last rotation is 90 days or less, and the field cannot be blank" forces decisions a narrative procedure lets you skip.
- **Unregistered AI shows up in places nobody calls AI.** The planted exception lives in an SSO consent screen, not a model endpoint. Reconciling several independent sources is what caught it; any single source would have missed something.
- **The tester's job ends at a decision-ready escalation.** It was tempting to recommend "remove it" for the unregistered app. Laying out options with the questions that decide between them is more useful, and it keeps risk acceptance with the person who owns the risk.
- **Test the effective configuration, not the file.** `sshd -T` showed values that `sshd_config` alone did not.
- **A stock image fails a CIS check on day one.** Hardening is not a default state; it is a control someone has to operate and someone else has to test.

## Data and scope

All manual-test and AI evidence is fictional; Solidian Pay is an invented company, and both exceptions were planted deliberately to show exception handling. The automated tests were run only against a VM I own. Framework mappings are my own judgment; verify against current framework text before reuse.
