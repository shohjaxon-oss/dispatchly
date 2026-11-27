"""Unit test for AI evaluation regression gate."""

from __future__ import annotations

import sys
from pathlib import Path
import pytest

project_root = Path(__file__).resolve().parent.parent.parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

from scripts.eval import run_evaluation


def test_golden_set_evaluation_gate():
    golden_path = Path(__file__).resolve().parent.parent.parent.parent / "docs" / "eval" / "golden_set.jsonl"
    assert golden_path.exists(), f"Missing golden set: {golden_path}"

    metrics = run_evaluation(golden_path)
    assert metrics["total_samples"] >= 100
    assert metrics["message_type_accuracy"] >= 0.90
    assert metrics["lane_exact_match"] >= 0.85
    assert metrics["overall_accuracy"] >= 0.85
    assert metrics["expected_calibration_error"] <= 0.15
