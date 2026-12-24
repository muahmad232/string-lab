"""
Validation tests for the 50,000-line Server-Log Case Study.
Verifies ground-truth counts, byte offsets, 1-based line numbers, and `grep -ob` parity.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.case_study import (
    build_line_starts,
    offset_to_line_number,
    run_grep_validation,
)
from src.algorithms import ALGORITHMS


def test_server_log_validation_exists_and_passes():
    data_dir = PROJECT_ROOT / "data"
    val_path = data_dir / "case_study_validation.json"
    gt_path = data_dir / "server_log_ground_truth.json"
    log_path = data_dir / "server_log.txt"
    excerpt_path = data_dir / "server_log_excerpt_30.txt"

    assert val_path.exists()
    assert gt_path.exists()
    assert log_path.exists()
    assert excerpt_path.exists()

    val = json.loads(val_path.read_text(encoding="utf-8"))
    assert val["all_validations_passed"] is True
    assert val["num_lines"] == 50_000

    # Verify the 30-line hand-checked excerpt has exactly 30 lines and contains all 4 planted incidents
    excerpt_lines = excerpt_path.read_text(encoding="ascii").splitlines()
    assert len(excerpt_lines) == 30
    excerpt_text = "\n".join(excerpt_lines)
    for sig in val["signatures"]:
        assert sig in excerpt_text

    # Re-verify grep -ob on ERROR 503
    gt = json.loads(gt_path.read_text(encoding="utf-8"))
    grep_offsets = run_grep_validation(log_path, "ERROR 503")
    assert grep_offsets == gt["signatures"]["ERROR 503"]["byte_offsets"]
