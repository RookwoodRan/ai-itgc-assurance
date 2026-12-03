"""Unit tests for the pass/fail logic. Run: pytest -q

Fixtures in tests/fixtures were captured from a disposable sandbox, not from the
VM under test. They exist only to prove the parsers and rules behave correctly.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automation"))
FX = ROOT / "tests" / "fixtures"

import cis_ssh_auth_check as cis  # noqa: E402
import lynis_patch_check as lyn  # noqa: E402


def _cis(sshd_file, defs_file, mode):
    return cis.evaluate(cis.parse_sshd_t((FX / sshd_file).read_text()),
                        cis.parse_login_defs((FX / defs_file).read_text()),
                        {"sshd_config_mode": mode})


def test_cis_default_ubuntu_fails_expected_checks():
    failed = {c["check_id"] for c in _cis("sshd_T_ubuntu_default.txt", "login_defs_default.txt", "644")
              if c["result"] == "FAIL"}
    assert {"SSH-01", "SSH-03", "SSH-05", "SSH-10", "PWD-01", "PWD-02"} <= failed


def test_cis_hardened_passes_all_checks():
    checks = _cis("sshd_T_hardened.txt", "login_defs_hardened.txt", "600")
    assert all(c["result"] == "PASS" for c in checks), [c for c in checks if c["result"] == "FAIL"]


def test_cis_missing_setting_fails_closed():
    checks = cis.evaluate({}, {}, {"sshd_config_mode": ""})
    assert all(c["result"] == "FAIL" for c in checks)


def test_lynis_vulnerable_report_fails():
    report = lyn.parse_lynis_report((FX / "lynis_report_vulnerable.dat").read_text())
    apt = lyn.parse_apt_upgradable((FX / "apt_upgradable_security.txt").read_text())
    assert report["hardening_index"] == "57"
    assert len(apt) == 3
    assert [c["result"] for c in lyn.evaluate(report, apt)] == ["FAIL", "FAIL", "FAIL"]


def test_lynis_clean_report_passes_and_ignores_non_security_updates():
    report = lyn.parse_lynis_report((FX / "lynis_report_clean.dat").read_text())
    apt = lyn.parse_apt_upgradable((FX / "apt_upgradable_nonsecurity_only.txt").read_text())
    assert apt == []
    assert all(c["result"] == "PASS" for c in lyn.evaluate(report, apt))


def test_lynis_fails_closed_without_apt_corroboration():
    report = lyn.parse_lynis_report((FX / "lynis_report_clean.dat").read_text())
    results = {c["check_id"]: c["result"] for c in lyn.evaluate(report, None)}
    assert results["PM-01c"] == "FAIL"
