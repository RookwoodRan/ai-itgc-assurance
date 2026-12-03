# Escalation: ESC-2026-002, unregistered AI in use

> **Fictional.** Solidian Pay is an invented company and this exception was planted on purpose to show how unregistered AI is handled.

| Field | Detail |
|---|---|
| Finding ID | F-2026-002 |
| Control | ITGC-AI-01, AI inventory reconciliation |
| Test performed | Full reconciliation of 12 discovered AI signals to the AI system register (8 systems) |
| Date identified | 2026-12-02 |
| Tester | Rani |
| Escalated to | GRC Lead (control owner) and VP Sales (business owner of the users) |
| Severity (recommended) | Deficiency (not significant), pending the data-exposure answer below |
| Status | Open, awaiting risk-owner decision |

## Condition

Signal DSC-11 does not map to any register entry: an AI email-drafting browser extension, authorized through the SSO app catalog by 14 Sales users, first seen 2026-06-23 and still active at period end. There is no intake record, no named owner, no risk tier and no assessment.

The other 11 signals mapped to registered, owned, approved, non-retired systems. Several systems appeared in more than one source (egress, secrets manager, IdP), which is the point of using independent sources: any one of them alone can miss something.

## Criteria

AI intake procedure and control ITGC-AI-01: all AI used with company data is registered through intake, with a named owner and an approved assessment, before use.

## Why this matters more than an ordinary unapproved app

An email-drafting assistant reads what users type and often the thread they reply to. For a payments company, Sales threads can hold merchant contacts, pricing and onboarding details. The open questions are about data, not the tool:

1. What OAuth scopes did users grant (mail read, mail send, contacts)?
2. Does the vendor retain prompts or use them for training, and where is data processed?
3. Did any thread contain cardholder data or merchant KYB documents?

## Cause

The SSO app catalog lets users consent to third-party apps themselves, and AI apps are not flagged for intake. The intake control depends on people self-reporting, and the catalog provides no backstop.

## What I did and did not do

- **Did:** confirmed the signal is real (user count, first and last seen), checked the register for an entry under another name (none), and escalated with the questions above.
- **Did not:** revoke the app, approve it, or accept the risk. Those decisions sit with the risk owner. The tester's job is to make the gap visible with enough evidence to decide quickly.

## Recommended treatment (proportionate options for the risk owner)

| Option | When it fits |
|---|---|
| Bring it through intake | The scopes are narrow, the vendor terms acceptable, and there is real business demand |
| Replace with a registered tool | An approved system (for example Dispute Assist's vendor) can cover the use case |
| Revoke consent and notify users | The scopes include mail read/send, or the vendor retains or trains on data |

In every option: require admin consent for third-party apps requesting mail or file scopes, and add an AI flag to the SSO catalog review so the next one is caught at consent time, not by reconciliation.

## Reassessment trigger and retest

Rerun the AI-01 reconciliation after the treatment decision, and in any case at the next quarterly cycle (planned 2027-02-15). Close F-2026-002 only when DSC-11 is either registered with an approved assessment or no longer appears in any discovery source.
