#!/usr/bin/env python3
"""Run the complete LEVELTRACE analysis over an extracted study release."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from leveltrace import (  # noqa: E402
    anchor_rows,
    build_summary,
    hypothesis_rows,
    load_runs,
    run_metric_rows,
    variation_rows,
    write_csv,
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--study",
        type=Path,
        default=PROJECT_ROOT / "_tmp" / "upstream" / "data" / "beauty_contest",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "_artifacts" / "intermediate" / "results",
    )
    args = parser.parse_args()

    runs = load_runs(args.study)
    if len(runs) != 670:
        raise SystemExit(f"expected 670 successful runs, found {len(runs)}")
    anchors = anchor_rows(runs)
    hypotheses = hypothesis_rows(runs)
    variations = variation_rows(runs)
    args.output.mkdir(parents=True, exist_ok=True)
    write_csv(args.output / "run_metrics.csv", run_metric_rows(runs))
    write_csv(args.output / "anchor_fidelity.csv", anchors)
    write_csv(args.output / "hypothesis_checks.csv", hypotheses)
    write_csv(args.output / "variation_sensitivity.csv", variations)
    summary = build_summary(runs, anchors, hypotheses, variations)
    (args.output / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

