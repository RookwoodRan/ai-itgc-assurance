# Automated test evidence

Each run of `sudo ./automation/run_all.sh` creates a folder here named `<hostname>_<UTC timestamp>/` containing:

| Folder | Raw evidence | Result |
|---|---|---|
| `ITGC-AC-04/` | `sshd_T_raw.txt` (effective sshd config), `login_defs_raw.txt`, `sshd_config_stat_raw.txt` | `ITGC-AC-04_result.json` |
| `ITGC-PM-01/` | `lynis-report.dat`, `lynis.log`, `lynis_console_raw.txt`, `apt_upgradable_raw.txt` | `ITGC-PM-01_result.json` |

Every result JSON lists the SHA-256 of each raw file, and the workbook's *Automated Runs* sheet stores the SHA-256 of the result JSON. To verify nothing was edited after the run:

```bash
sha256sum evidence/automated/<run>/ITGC-PM-01/*
```

Raw files are committed unedited. Failed baseline runs stay in the history next to the passing retest.
