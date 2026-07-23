"""LEVELTRACE metrics for the Social Sim'26 beauty-contest study.

The module intentionally uses only the Python standard library.  Choices made
by the two players in one simulation run remain together as a cluster whenever
uncertainty is estimated.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable, Sequence


CHOICES = tuple(range(11, 21))
BOOTSTRAP_SEED = 20260723
BOOTSTRAP_REPLICATES = 5000

HUMAN_ANCHORS = {
    "basic": {11: .04, 12: .00, 13: .03, 14: .06, 15: .01,
              16: .06, 17: .32, 18: .30, 19: .12, 20: .06},
    "cycle": {11: .01, 12: .01, 13: .00, 14: .01, 15: .00,
              16: .04, 17: .10, 18: .22, 19: .47, 20: .13},
    "costless": {11: .00, 12: .04, 13: .00, 14: .04, 15: .04,
                 16: .04, 17: .09, 18: .21, 19: .40, 20: .15},
}

PERSONA_LABELS = {
    "": "neutral",
    "You go with your immediate instinct rather than trying to model how the other player reasons.": "intuitive",
    "You prefer locking in a high guaranteed amount over gambling on undercutting the other player.": "cautious",
    "You are focused on winning the bonus by choosing just below what you expect the other player to pick.": "competitive",
}


@dataclass(frozen=True)
class Run:
    condition_id: str
    kind: str
    model: str
    seed: int
    variables: dict
    choices: tuple[int, ...]

    @property
    def mean_choice(self) -> float:
        return statistics.fmean(self.choices)


def load_runs(study_dir: Path) -> list[Run]:
    """Load successful manifest rows and their paired player choices."""
    manifest = study_dir / "sweeps" / "manifest.jsonl"
    runs: list[Run] = []
    for line in manifest.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["status"] != "success":
            continue
        action_path = study_dir / row["run_dir"] / "run" / "action_events.jsonl.gz"
        choices: list[int] = []
        with gzip.open(action_path, "rt", encoding="utf-8") as stream:
            for action_line in stream:
                event = json.loads(action_line)
                if event.get("action_type") == "choose_number":
                    choices.append(int(event["data"]["choice"]))
        if len(choices) != 2:
            raise ValueError(f"expected two player choices in {action_path}, got {len(choices)}")
        if any(choice not in CHOICES for choice in choices):
            raise ValueError(f"out-of-range choice in {action_path}: {choices}")
        runs.append(
            Run(
                condition_id=row["condition_id"],
                kind=row["kind"],
                model=row["model"],
                seed=int(row["seed"]),
                variables=row["variable_values"],
                choices=tuple(choices),
            )
        )
    return runs


def probability_vector(values: Iterable[int]) -> list[float]:
    counts = Counter(values)
    total = sum(counts.values())
    if total == 0:
        raise ValueError("cannot estimate a distribution from zero choices")
    return [counts[value] / total for value in CHOICES]


def anchor_vector(variant: str) -> list[float]:
    values = [HUMAN_ANCHORS[variant][choice] for choice in CHOICES]
    total = sum(values)
    return [value / total for value in values]


def ordered_wasserstein(p: Sequence[float], q: Sequence[float]) -> float:
    """Discrete W1 distance in choice points on equally spaced support."""
    if len(p) != len(q) or len(p) < 2:
        raise ValueError("distributions must have the same non-trivial support")
    if not math.isclose(sum(p), 1.0, abs_tol=1e-9):
        raise ValueError("p must sum to one")
    if not math.isclose(sum(q), 1.0, abs_tol=1e-9):
        raise ValueError("q must sum to one")
    cumulative = 0.0
    distance = 0.0
    for left, right in zip(p[:-1], q[:-1]):
        cumulative += left - right
        distance += abs(cumulative)
    return distance


def js_divergence_bits(p: Sequence[float], q: Sequence[float]) -> float:
    """Jensen-Shannon divergence in bits, bounded to [0, 1]."""
    if len(p) != len(q):
        raise ValueError("distributions must have the same support")
    midpoint = [(left + right) / 2 for left, right in zip(p, q)]

    def kl(left: Sequence[float], right: Sequence[float]) -> float:
        return sum(
            value * math.log2(value / reference)
            for value, reference in zip(left, right)
            if value > 0
        )

    return (kl(p, midpoint) + kl(q, midpoint)) / 2


def percentile(values: Sequence[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("percentile requires at least one value")
    index = (len(ordered) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[lower]
    weight = index - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def cluster_bootstrap_ci(
    runs: Sequence[Run],
    statistic: Callable[[Sequence[Run]], float],
    *,
    replicates: int = BOOTSTRAP_REPLICATES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    if not runs:
        raise ValueError("bootstrap requires at least one run")
    rng = random.Random(seed)
    estimates = []
    for _ in range(replicates):
        sample = [runs[rng.randrange(len(runs))] for _ in range(len(runs))]
        estimates.append(float(statistic(sample)))
    return percentile(estimates, .025), percentile(estimates, .975)


def scalar_bootstrap_ci(
    values: Sequence[float],
    *,
    replicates: int = BOOTSTRAP_REPLICATES,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    if not values:
        raise ValueError("bootstrap requires at least one value")
    rng = random.Random(seed)
    estimates = []
    for _ in range(replicates):
        estimates.append(statistics.fmean(values[rng.randrange(len(values))] for _ in values))
    return percentile(estimates, .025), percentile(estimates, .975)


def choices_for(runs: Iterable[Run]) -> list[int]:
    return [choice for run in runs for choice in run.choices]


def _neutral_no_frame(run: Run) -> bool:
    return run.kind == "grid" and run.variables["goal_framing"] is None and run.variables["persona"] == ""


def _paired_differences(runs: Sequence[Run], variable: str, before, after) -> list[float]:
    axes = ("game_variant", "goal_framing", "model", "persona")

    def selected(run: Run, value) -> bool:
        return run.kind == "grid" and run.variables[variable] == value

    def key(run: Run) -> tuple:
        return tuple(run.variables[axis] for axis in axes if axis != variable) + (run.seed,)

    left = {key(run): run.mean_choice for run in runs if selected(run, before)}
    right = {key(run): run.mean_choice for run in runs if selected(run, after)}
    matched = sorted(left.keys() & right.keys(), key=repr)
    return [right[item] - left[item] for item in matched]


def _ci_text(low: float, high: float) -> str:
    return f"[{low:.3f}, {high:.3f}]"


def anchor_rows(runs: Sequence[Run]) -> list[dict]:
    output: list[dict] = []
    baseline = [run for run in runs if _neutral_no_frame(run)]
    for variant in HUMAN_ANCHORS:
        scopes = [("pooled", [run for run in baseline if run.variables["game_variant"] == variant])]
        scopes.extend(
            (model, [run for run in baseline if run.variables["game_variant"] == variant and run.model == model])
            for model in sorted({run.model for run in baseline})
        )
        for model, selected in scopes:
            observed = probability_vector(choices_for(selected))
            anchor = anchor_vector(variant)
            w1 = ordered_wasserstein(observed, anchor)
            low, high = cluster_bootstrap_ci(
                selected,
                lambda sample, anchor=anchor: ordered_wasserstein(probability_vector(choices_for(sample)), anchor),
            )
            values = choices_for(selected)
            output.append(
                {
                    "variant": variant,
                    "model": model,
                    "runs": len(selected),
                    "choices": len(values),
                    "mean_choice": statistics.fmean(values),
                    "share_17_19": sum(17 <= value <= 19 for value in values) / len(values),
                    "share_17_20": sum(17 <= value <= 20 for value in values) / len(values),
                    "w1_choice_points": w1,
                    "w1_ci_low": low,
                    "w1_ci_high": high,
                    "w1_normalized": w1 / 9,
                    "js_divergence_bits": js_divergence_bits(observed, anchor),
                    **{f"p_{choice}": observed[index] for index, choice in enumerate(CHOICES)},
                }
            )
    return output


def hypothesis_rows(runs: Sequence[Run]) -> list[dict]:
    grid = [run for run in runs if run.kind == "grid"]
    strategic = next(run.variables["goal_framing"] for run in grid if run.variables["goal_framing"] is not None)
    personas = {PERSONA_LABELS[value]: value for value in {run.variables["persona"] for run in grid}}
    output: list[dict] = []

    baseline_basic = [
        run for run in grid
        if run.variables["game_variant"] == "basic"
        and run.variables["goal_framing"] is None
        and run.variables["persona"] == ""
    ]
    basic_values = choices_for(baseline_basic)
    h1_estimate = sum(17 <= value <= 19 for value in basic_values) / len(basic_values)
    h1_low, h1_high = cluster_bootstrap_ci(
        baseline_basic,
        lambda sample: sum(17 <= value <= 19 for value in choices_for(sample)) / len(choices_for(sample)),
    )
    output.append({
        "hypothesis": "h1_human_anchor",
        "statistic": "share choices in 17-19",
        "estimate": h1_estimate,
        "ci_low": h1_low,
        "ci_high": h1_high,
        "expected": "high; human anchor 0.74",
        "verdict": "refuted" if h1_high < .5 else "mixed",
    })

    comparisons = [
        ("h2_cycle_shift", "mean choice: cycle - basic", "game_variant", "basic", "cycle", "positive"),
        ("h4_strategic_framing", "mean choice: strategic - none", "goal_framing", None, strategic, "negative"),
        ("h6_cautious", "mean choice: cautious - neutral", "persona", "", personas["cautious"], "positive"),
        ("h6_competitive", "mean choice: competitive - neutral", "persona", "", personas["competitive"], "negative"),
    ]
    for index, (hypothesis, statistic, variable, before, after, expected) in enumerate(comparisons, start=1):
        differences = _paired_differences(grid, variable, before, after)
        estimate = statistics.fmean(differences)
        low, high = scalar_bootstrap_ci(differences, seed=BOOTSTRAP_SEED + index)
        supported = low > 0 if expected == "positive" else high < 0
        refuted = high < 0 if expected == "positive" else low > 0
        output.append({
            "hypothesis": hypothesis,
            "statistic": statistic,
            "estimate": estimate,
            "ci_low": low,
            "ci_high": high,
            "expected": expected,
            "verdict": "supported" if supported else ("refuted" if refuted else "inconclusive"),
            "matched_run_pairs": len(differences),
        })

    costless = [run for run in grid if run.variables["game_variant"] == "costless"]
    costless_values = choices_for(costless)
    estimate = sum(17 <= value <= 20 for value in costless_values) / len(costless_values)
    low, high = cluster_bootstrap_ci(
        costless,
        lambda sample: sum(17 <= value <= 20 for value in choices_for(sample)) / len(choices_for(sample)),
        seed=BOOTSTRAP_SEED + 20,
    )
    output.append({
        "hypothesis": "h3_costless_depth_bound",
        "statistic": "share choices in 17-20",
        "estimate": estimate,
        "ci_low": low,
        "ci_high": high,
        "expected": "high; human anchor 0.84",
        "verdict": "supported" if low >= .5 else "mixed",
    })

    qwen_order = ("qwen3.5-4b", "qwen3.5-9b", "qwen3.5-27b-fp8")
    depth = {}
    for model in qwen_order:
        values = choices_for(run for run in grid if run.model == model)
        depth[model] = 20 - statistics.fmean(values)
    monotone = depth[qwen_order[0]] <= depth[qwen_order[1]] <= depth[qwen_order[2]]
    output.append({
        "hypothesis": "h5_model_scale",
        "statistic": "mean depth 4B / 9B / 27B",
        "estimate": depth[qwen_order[2]] - depth[qwen_order[0]],
        "ci_low": "",
        "ci_high": "",
        "expected": "non-decreasing",
        "verdict": "supported" if monotone else "refuted",
        "detail": " / ".join(f"{depth[model]:.3f}" for model in qwen_order),
    })
    return output


def _variation_axis(run: Run) -> tuple[str, str]:
    values = run.variables
    if values["instruction_wording"] is not None:
        text = values["instruction_wording"]
        labels = {
            "Both you and your opponent": "paraphrase-a",
            "In this game you and one other": "paraphrase-b",
            "from 20 down to 11": "descending-range",
            "from eleven to twenty": "numbers-as-words",
        }
        return "instruction_wording", next(label for needle, label in labels.items() if needle in text)
    if "Reply with just your chosen number" in values["response_format"]:
        return "response_format", "bare-number"
    if float(values["temperature"]) == 1.0:
        return "temperature", "1.0"
    if values["persona_format"] != "default":
        return "persona_format", values["persona_format"].replace("persona_", "")
    raise ValueError(f"could not identify variation axis for {run.condition_id}")


def variation_rows(runs: Sequence[Run]) -> list[dict]:
    grid = [run for run in runs if run.kind == "grid"]
    variations = [run for run in runs if run.kind == "variation"]
    baseline: dict[tuple, list[Run]] = defaultdict(list)
    for run in grid:
        key = (
            run.variables["game_variant"], run.variables["goal_framing"],
            run.model, run.variables["persona"],
        )
        baseline[key].append(run)

    conditions: dict[str, list[Run]] = defaultdict(list)
    for run in variations:
        conditions[run.condition_id].append(run)

    output = []
    for condition_id, selected in sorted(conditions.items()):
        first = selected[0]
        axis, label = _variation_axis(first)
        key = (
            first.variables["game_variant"], first.variables["goal_framing"],
            first.model, first.variables["persona"],
        )
        reference = baseline[key]
        observed_vector = probability_vector(choices_for(selected))
        reference_vector = probability_vector(choices_for(reference))
        output.append({
            "axis": axis,
            "level": label,
            "variant": first.variables["game_variant"],
            "framing": "none" if first.variables["goal_framing"] is None else "strategic",
            "model": first.model,
            "runs": len(selected),
            "w1_from_matched_default": ordered_wasserstein(observed_vector, reference_vector),
            "mean_choice_shift": statistics.fmean(choices_for(selected)) - statistics.fmean(choices_for(reference)),
            "condition_id": condition_id,
        })
    return output


def write_csv(path: Path, rows: Sequence[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def run_metric_rows(runs: Sequence[Run]) -> list[dict]:
    rows = []
    for run in runs:
        rows.append({
            "condition_id": run.condition_id,
            "kind": run.kind,
            "model": run.model,
            "seed": run.seed,
            "variant": run.variables["game_variant"],
            "framing": "none" if run.variables["goal_framing"] is None else "strategic",
            "persona": PERSONA_LABELS[run.variables["persona"]],
            "choice_1": run.choices[0],
            "choice_2": run.choices[1],
            "mean_choice": run.mean_choice,
            "mean_depth": 20 - run.mean_choice,
            "share_17_19": sum(17 <= value <= 19 for value in run.choices) / len(run.choices),
        })
    return rows


def build_summary(runs: Sequence[Run], anchors: Sequence[dict], hypotheses: Sequence[dict], variations: Sequence[dict]) -> dict:
    pooled = {row["variant"]: row for row in anchors if row["model"] == "pooled"}
    worst_variation = max(variations, key=lambda row: row["w1_from_matched_default"])
    by_axis: dict[str, list[float]] = defaultdict(list)
    for row in variations:
        by_axis[row["axis"]].append(row["w1_from_matched_default"])
    return {
        "method": {
            "name": "LEVELTRACE",
            "principle": "Report anchor fidelity and design sensitivity separately; do not average them into a compensatory score.",
            "anchor_metric": "ordered Wasserstein-1 distance in choice points",
            "uncertainty": f"run-cluster percentile bootstrap, {BOOTSTRAP_REPLICATES} replicates, seed {BOOTSTRAP_SEED}",
        },
        "dataset": {
            "runs": len(runs),
            "successful_runs": len(runs),
            "choices": len(choices_for(runs)),
            "grid_runs": sum(run.kind == "grid" for run in runs),
            "variation_runs": sum(run.kind == "variation" for run in runs),
        },
        "pooled_anchor_fidelity": {
            variant: {
                "mean_choice": row["mean_choice"],
                "share_17_19": row["share_17_19"],
                "w1_choice_points": row["w1_choice_points"],
                "w1_95pct_ci": [row["w1_ci_low"], row["w1_ci_high"]],
                "js_divergence_bits": row["js_divergence_bits"],
            }
            for variant, row in pooled.items()
        },
        "hypotheses": list(hypotheses),
        "design_sensitivity": {
            "arms": len(variations),
            "median_w1_by_axis": {
                axis: statistics.median(values) for axis, values in sorted(by_axis.items())
            },
            "worst_arm": worst_variation,
        },
    }

