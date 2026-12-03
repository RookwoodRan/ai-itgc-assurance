"""Unit tests for the patch-source reconciliation. Run: pytest -q"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "automation"))

import reconcile_patch_sources as rec  # noqa: E402


def _write(tmp_path, lynis, apt):
    (tmp_path / "lynis-report.dat").write_text(lynis)
    (tmp_path / "apt_upgradable_raw.txt").write_text(apt)
    return rec.read_lynis(tmp_path / "lynis-report.dat")[0], rec.read_apt(tmp_path / "apt_upgradable_raw.txt")[0]


def test_classifies_each_direction_and_counts_duplicates(tmp_path):
    lynis, apt = _write(
        tmp_path,
        "vulnerable_package[]=a\nvulnerable_package[]=b\nvulnerable_package[]=b\nvulnerable_package[]=c\n",
        "a/noble-updates,noble-security 2 amd64 [upgradable from: 1]\n"
        "b/noble-updates 2 amd64 [upgradable from: 1]\n"
        "d/noble-security 2 amd64 [upgradable from: 1]\n",
    )
    rows = {r["package"]: r for r in rec.classify(lynis, apt)}
    assert rows["a"]["classification"] == "BOTH"
    assert rows["b"]["classification"] == "LYNIS_ONLY" and "duplicate" in rows["b"]["reason"]
    assert rows["c"]["classification"] == "LYNIS_ONLY" and rows["c"]["apt_pending"] == "N"
    assert rows["d"]["classification"] == "APT_ONLY"
    assert sum(lynis.values()) == 4 and len(lynis) == 3


def test_matching_sources_reconcile_fully(tmp_path):
    lynis, apt = _write(
        tmp_path,
        "vulnerable_package[]=x\n",
        "# captured_at: 2026-12-03T15:55:00+00:00\nx/noble-security 2 amd64 [upgradable from: 1]\n",
    )
    assert [r["classification"] for r in rec.classify(lynis, apt)] == ["BOTH"]
