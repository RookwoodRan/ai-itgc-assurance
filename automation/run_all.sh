#!/usr/bin/env bash
# Run both automated ITGC tests on THIS machine and record the results.
# Only run this on a machine you own.
#
#   sudo ./automation/run_all.sh
#
# Raw evidence lands in evidence/automated/<hostname>_<UTC timestamp>/
set -euo pipefail

if [[ $EUID -ne 0 ]]; then
  echo "Run with sudo: sudo ./automation/run_all.sh" >&2
  exit 1
fi

REPO="$(cd "$(dirname "$0")/.." && pwd)"
RUN="$REPO/evidence/automated/$(hostname)_$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN"

echo "== Refreshing package lists (so the patch check is current)"
apt-get update -qq

echo "== ITGC-AC-04 CIS SSH / auth hardening"
python3 "$REPO/automation/cis_ssh_auth_check.py" --out "$RUN/ITGC-AC-04"

echo "== ITGC-PM-01 Lynis patch check (takes a few minutes)"
python3 "$REPO/automation/lynis_patch_check.py" --out "$RUN/ITGC-PM-01"

echo "== Updating workbook"
python3 "$REPO/automation/update_workbook.py" "$RUN"/*/*_result.json

# hand the evidence back to the invoking user so git can add it
if [[ -n "${SUDO_USER:-}" ]]; then
  chown -R "$SUDO_USER":"$SUDO_USER" "$RUN" "$REPO/workbook"
  chmod -R u+rw,go+r "$RUN"
fi
echo "Done. Evidence: $RUN"
