# Sampling methodology

| Control frequency / population | Typical sample | Used for |
|---|---|---|
| Annual | 1 | n/a |
| Semi-annual | test all (1 to 2) | ITGC-BR-02 (2) |
| Quarterly | 2 | ITGC-AC-03 |
| Monthly | 2 to 5 | n/a |
| Weekly | 5 to 15 | ITGC-LM-01 (10) |
| Daily | 20 to 40 | ITGC-BR-01 (25) |
| Per occurrence, 50+ items | 25 to 60 | ITGC-AC-01, AC-02, CM-01 (25) |
| Per occurrence, under 50 items | 10 to 25 | ITGC-AI-03 (15 of 38) |
| Role, configuration or credential listing; reconciliation | 100% | ITGC-CM-02, ITGC-AI-01, ITGC-AI-02 |
| Automated control | test of one per run, plus confirm the logic did not change in the period | ITGC-AC-04, ITGC-PM-01 |

These ranges reflect common external-audit practice for attribute testing of controls. Exact tables vary by firm and by assessed risk; higher-risk controls sit at the top of each range.

**Selection.** Simple random sampling without replacement: `random.Random(20261202).sample(sorted(ids), n)` in `scripts/fictional_data.py`. Sorting the IDs first makes the selection independent of file order, so anyone rerunning the script gets the same sample.

**Tolerable exceptions.** Zero. With 25 items, one exception means the control cannot be concluded effective without extending testing.

**Population completeness.** On a real engagement, reconcile each population to its source before sampling (record count, date range, and for leavers, HRIS count vs IdP count). The fictional populations here skip that step; it is called out as a production gap in the README.
