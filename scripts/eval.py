#!/usr/bin/env python3
"""Evaluation harness for freight message extraction and confidence calibration.

Usage:
    python scripts/eval.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

# Add backend to path so we can import app services
backend_path = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.services.extraction.extractor import ExtractionService


def compute_ece(confidences: list[float], accuracies: list[bool], n_bins: int = 5) -> float:
    """Computes Expected Calibration Error (ECE) across confidence bins."""
    if not confidences:
        return 0.0

    bin_boundaries = [i / n_bins for i in range(n_bins + 1)]
    ece = 0.0
    total_samples = len(confidences)

    for i in range(n_bins):
        low, high = bin_boundaries[i], bin_boundaries[i + 1]
        bin_indices = [
            idx for idx, c in enumerate(confidences)
            if (low <= c <= high if i == n_bins - 1 else low <= c < high)
        ]
        if not bin_indices:
            continue

        bin_conf = sum(confidences[idx] for idx in bin_indices) / len(bin_indices)
        bin_acc = sum(1 for idx in bin_indices if accuracies[idx]) / len(bin_indices)
        weight = len(bin_indices) / total_samples
        ece += weight * abs(bin_acc - bin_conf)

    return round(ece, 4)


def run_evaluation(golden_set_path: Path) -> dict[str, float]:
    extractor = ExtractionService()

    total = 0
    type_correct = 0
    lane_correct = 0
    rate_correct = 0
    equipment_correct = 0

    confidences: list[float] = []
    overall_accuracies: list[bool] = []

    with open(golden_set_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            item = json.loads(line)
            total += 1

            text = item["text"]
            expected = item["expected"]

            result = extractor.extract(text)
            ext_data = result["extracted_data"]
            overall_conf = result["confidence_scores"].get("overall", 0.0)

            # 1. Message Type
            is_type_match = result["message_type"] == expected["message_type"]
            if is_type_match:
                type_correct += 1

            # 2. Lane Match
            orig = ext_data.get("origin") or {}
            dest = ext_data.get("destination") or {}
            orig_match = (orig.get("city") == expected["origin_city"]) and (orig.get("state") == expected["origin_state"])
            dest_match = (dest.get("city") == expected["dest_city"]) and (dest.get("state") == expected["dest_state"])
            is_lane_match = orig_match and dest_match
            if is_lane_match:
                lane_correct += 1

            # 3. Rate Match
            extracted_rate = ext_data.get("rate_total_usd")
            expected_rate = expected.get("rate_total_usd")
            is_rate_match = extracted_rate == expected_rate
            if is_rate_match:
                rate_correct += 1

            # 4. Equipment Match
            extracted_equip = ext_data.get("equipment")
            expected_equip = expected.get("equipment")
            is_equip_match = (extracted_equip == expected_equip) or (not expected_equip and extracted_equip == "other")
            if is_equip_match:
                equipment_correct += 1

            # Overall item correctness
            is_fully_correct = is_type_match and (is_lane_match or expected["origin_city"] is None)
            confidences.append(overall_conf)
            overall_accuracies.append(is_fully_correct)

    type_acc = round(type_correct / total, 3)
    lane_acc = round(lane_correct / total, 3)
    rate_acc = round(rate_correct / total, 3)
    equip_acc = round(equipment_correct / total, 3)
    overall_acc = round(sum(1 for a in overall_accuracies if a) / total, 3)
    ece = compute_ece(confidences, overall_accuracies)

    metrics = {
        "total_samples": total,
        "message_type_accuracy": type_acc,
        "lane_exact_match": lane_acc,
        "rate_match": rate_acc,
        "equipment_match": equip_acc,
        "overall_accuracy": overall_acc,
        "expected_calibration_error": ece,
    }

    print("=" * 60)
    print("YOLBARS EXTRACTION EVALUATION REPORT")
    print("=" * 60)
    print(f"Total benchmark samples:       {total}")
    print(f"Message Type Accuracy:         {type_acc * 100:.1f}%")
    print(f"Lane Exact Match:              {lane_acc * 100:.1f}%")
    print(f"Rate Match:                    {rate_acc * 100:.1f}%")
    print(f"Equipment Match:               {equip_acc * 100:.1f}%")
    print(f"Overall Accuracy:              {overall_acc * 100:.1f}%")
    print(f"Expected Calibration Error:    {ece:.4f} (target <= 0.1500)")
    print("=" * 60)

    return metrics


if __name__ == "__main__":
    golden_path = Path(__file__).resolve().parent.parent / "docs" / "eval" / "golden_set.jsonl"
    metrics = run_evaluation(golden_path)
    if metrics["overall_accuracy"] < 0.80 or metrics["expected_calibration_error"] > 0.20:
        print("[FAIL] Evaluation quality regression gate tripped!")
        sys.exit(1)
    print("[PASS] AI Quality regression gate passed.")
