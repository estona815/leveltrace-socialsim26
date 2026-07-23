#!/usr/bin/env python3
"""Build the two-page anonymous LEVELTRACE shared-task paper."""

from __future__ import annotations

import argparse
import csv
import html
import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Flowable,
    KeepInFrame,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "_artifacts" / "intermediate" / "results"
OUTPUT = ROOT / "_artifacts" / "final" / "LEVELTRACE_SOCSIM26__paper__2026-07-23__v001.pdf"

INK = colors.HexColor("#17212B")
MUTED = colors.HexColor("#536170")
TEAL = colors.HexColor("#147D78")
CORAL = colors.HexColor("#D4634B")
PALE = colors.HexColor("#EAF3F2")
RULE = colors.HexColor("#C9D4D8")
LIGHT = colors.HexColor("#F4F6F7")


def read_csv(name: str) -> list[dict[str, str]]:
    with (RESULTS / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


class DistributionChart(Flowable):
    def __init__(self, anchors: list[dict[str, str]], width: float = 255, height: float = 180):
        super().__init__()
        self.width = width
        self.height = height
        self.rows = {row["variant"]: row for row in anchors if row["model"] == "pooled"}
        self.human = {
            "basic": [.04, .00, .03, .06, .01, .06, .32, .30, .12, .06],
            "cycle": [.01, .01, .00, .01, .00, .04, .10, .22, .47, .13],
            "costless": [.00, .04, .00, .04, .04, .04, .09, .21, .40, .15],
        }

    def draw(self) -> None:
        canvas = self.canv
        left = 31
        right = self.width - 4
        plot_width = right - left
        row_height = 51
        canvas.setFont("Helvetica-Bold", 7.6)
        canvas.setFillColor(INK)
        canvas.drawString(0, self.height - 8, "Observed choices vs. human anchors")
        canvas.setFont("Helvetica", 5.7)
        canvas.setFillColor(MUTED)
        canvas.drawRightString(self.width, self.height - 8, "bars: simulation   line: human")

        for row_index, variant in enumerate(("basic", "cycle", "costless")):
            base_y = self.height - 28 - row_index * row_height
            canvas.setFillColor(INK)
            canvas.setFont("Helvetica-Bold", 6.2)
            canvas.drawString(0, base_y + 13, variant)
            canvas.setStrokeColor(RULE)
            canvas.setLineWidth(.35)
            canvas.line(left, base_y, right, base_y)
            observed = [float(self.rows[variant][f"p_{choice}"]) for choice in range(11, 21)]
            human_sum = sum(self.human[variant])
            human = [value / human_sum for value in self.human[variant]]
            scale = 36 / .8
            slot = plot_width / 10
            for index, value in enumerate(observed):
                x = left + index * slot + 1.2
                canvas.setFillColor(CORAL)
                canvas.rect(x, base_y, slot - 2.4, value * scale, fill=1, stroke=0)
            canvas.setStrokeColor(TEAL)
            canvas.setLineWidth(1)
            points = []
            for index, value in enumerate(human):
                x = left + (index + .5) * slot
                y = base_y + value * scale
                points.append((x, y))
            for first, second in zip(points, points[1:]):
                canvas.line(first[0], first[1], second[0], second[1])
            for x, y in points:
                canvas.setFillColor(TEAL)
                canvas.circle(x, y, 1.3, fill=1, stroke=0)

        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 5.5)
        for index, choice in enumerate(range(11, 21)):
            if choice in (11, 14, 17, 20):
                x = left + (index + .5) * (plot_width / 10)
                canvas.drawCentredString(x, 0, str(choice))


class FragilityChart(Flowable):
    def __init__(self, summary: dict, width: float = 255, height: float = 132):
        super().__init__()
        self.width = width
        self.height = height
        self.summary = summary

    def draw(self) -> None:
        canvas = self.canv
        medians = self.summary["design_sensitivity"]["median_w1_by_axis"]
        labels = [
            ("instruction_wording", "wording"),
            ("persona_format", "persona format"),
            ("response_format", "response format"),
            ("temperature", "temperature"),
        ]
        canvas.setFillColor(INK)
        canvas.setFont("Helvetica-Bold", 7)
        canvas.drawString(0, self.height - 8, "Median matched design sensitivity (W1)")
        x0 = 80
        bar_width = self.width - x0 - 8
        scale = bar_width / 9
        for index, (key, label) in enumerate(labels):
            y = self.height - 31 - index * 21
            value = float(medians[key])
            canvas.setFont("Helvetica", 6.2)
            canvas.setFillColor(MUTED)
            canvas.drawRightString(x0 - 5, y + 2, label)
            canvas.setFillColor(LIGHT)
            canvas.roundRect(x0, y, bar_width, 9, 2, fill=1, stroke=0)
            canvas.setFillColor(TEAL if value else RULE)
            canvas.roundRect(x0, y, max(value * scale, 1.2), 9, 2, fill=1, stroke=0)
            canvas.setFillColor(INK)
            canvas.drawString(x0 + max(value * scale, 1.2) + 3, y + 1, f"{value:.2f}")
        worst = self.summary["design_sensitivity"]["worst_arm"]
        canvas.setFillColor(CORAL)
        canvas.setFont("Helvetica-Bold", 6.2)
        canvas.drawString(
            0,
            4,
            f"Worst arm: {worst['axis']} / {worst['variant']} / {worst['model']} = {worst['w1_from_matched_default']:.1f}",
        )


def styles() -> dict[str, ParagraphStyle]:
    sample = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "Title", parent=sample["Title"], fontName="Helvetica-Bold",
            fontSize=16, leading=17.5, alignment=TA_CENTER, textColor=INK, spaceAfter=4,
        ),
        "author": ParagraphStyle(
            "Author", parent=sample["Normal"], fontName="Helvetica",
            fontSize=8.2, leading=9.2, alignment=TA_CENTER, textColor=MUTED, spaceAfter=7,
        ),
        "h1": ParagraphStyle(
            "H1", parent=sample["Heading2"], fontName="Helvetica-Bold",
            fontSize=9.6, leading=10.8, textColor=TEAL, spaceBefore=5.5, spaceAfter=2.8,
        ),
        "body": ParagraphStyle(
            "Body", parent=sample["BodyText"], fontName="Helvetica",
            fontSize=8.55, leading=10.4, textColor=INK, alignment=TA_LEFT,
            spaceAfter=4.2, allowWidows=0, allowOrphans=0,
        ),
        "small": ParagraphStyle(
            "Small", parent=sample["BodyText"], fontName="Helvetica",
            fontSize=7.15, leading=8.3, textColor=INK, spaceAfter=3,
        ),
        "caption": ParagraphStyle(
            "Caption", parent=sample["BodyText"], fontName="Helvetica-Oblique",
            fontSize=6.7, leading=7.8, textColor=MUTED, spaceAfter=3.8,
        ),
        "callout": ParagraphStyle(
            "Callout", parent=sample["BodyText"], fontName="Helvetica-Bold",
            fontSize=8.3, leading=10.0, textColor=INK, backColor=PALE,
            borderColor=TEAL, borderWidth=.5, borderPadding=6, spaceAfter=5,
        ),
    }


def p(text: str, style: ParagraphStyle) -> Paragraph:
    return Paragraph(text, style)


def result_table(anchor_rows: list[dict[str, str]], style: ParagraphStyle) -> Table:
    rows = [["Variant", "Sim mean", "17-19", "W1 [95% CI]", "JS"]]
    for variant in ("basic", "cycle", "costless"):
        row = next(item for item in anchor_rows if item["variant"] == variant and item["model"] == "pooled")
        rows.append([
            variant,
            f"{float(row['mean_choice']):.2f}",
            f"{100 * float(row['share_17_19']):.0f}%",
            f"{float(row['w1_choice_points']):.2f} [{float(row['w1_ci_low']):.2f}, {float(row['w1_ci_high']):.2f}]",
            f"{float(row['js_divergence_bits']):.2f}",
        ])
    table = Table(rows, colWidths=[43, 42, 37, 79, 28], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), TEAL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.8),
        ("LEADING", (0, 0), (-1, -1), 8.0),
        ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), .3, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 2.4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.4),
    ]))
    return table


def hypothesis_table(rows: list[dict[str, str]]) -> Table:
    by_id = {row["hypothesis"]: row for row in rows}
    display = [
        ("H1 anchor region", by_id["h1_human_anchor"]),
        ("H2 cycle-basic", by_id["h2_cycle_shift"]),
        ("H4 strategic-none", by_id["h4_strategic_framing"]),
        ("H6 cautious-neutral", by_id["h6_cautious"]),
        ("H6 competitive-neutral", by_id["h6_competitive"]),
    ]
    table_rows = [["Check", "Estimate [95% CI]", "Verdict"]]
    for label, row in display:
        table_rows.append([
            label,
            f"{float(row['estimate']):.3f} [{float(row['ci_low']):.3f}, {float(row['ci_high']):.3f}]",
            row["verdict"],
        ])
    table = Table(table_rows, colWidths=[88, 103, 53], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (0, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 6.75),
        ("LEADING", (0, 0), (-1, -1), 8.0),
        ("ALIGN", (1, 1), (1, -1), "RIGHT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]),
        ("GRID", (0, 0), (-1, -1), .3, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 2.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
    ]))
    return table


def page_number(canvas, doc) -> None:
    canvas.saveState()
    width, _ = letter
    canvas.setStrokeColor(RULE)
    canvas.setLineWidth(.4)
    canvas.line(32, 24, width - 32, 24)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6)
    canvas.drawString(32, 14, "Social Sim'26 Shared Task - anonymous submission")
    canvas.drawRightString(width - 32, 14, str(doc.page))
    canvas.restoreState()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--repository-url",
        help="Reviewer-accessible repository URL to embed in the contract-complete PDF.",
    )
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    summary = json.loads((RESULTS / "summary.json").read_text(encoding="utf-8"))
    anchors = read_csv("anchor_fidelity.csv")
    hypotheses = read_csv("hypothesis_checks.csv")
    s = styles()
    doc = SimpleDocTemplate(
        str(args.output), pagesize=letter,
        rightMargin=32, leftMargin=32, topMargin=27, bottomMargin=31,
        title="LEVELTRACE: Non-compensatory Fidelity and Fragility Diagnostics for LLM Social Simulations",
        author="Anonymous",
        subject="Social Sim'26 shared-task submission",
    )
    col_width = 266
    content_height = 646

    page1_left = [
        p("Abstract", s["h1"]),
        p(
            "A social simulation can match a headline mean while relying on the wrong behavioral distribution, or change conclusions under a semantically equivalent prompt. LEVELTRACE separates these failures. It reports (i) ordered transport distance to a human anchor, (ii) matched design sensitivity, and (iii) directional hypothesis checks. We apply it to all 670 released runs (1,340 choices) of the 11-20 money-request study. Basic and cycle simulations place no mass in the human 17-19 core, while surface changes move distributions by as much as the full nine-point response range. A single compensatory score would hide these distinct validity failures.",
            s["body"],
        ),
        p("1. Evaluation target", s["h1"]),
        p(
            "The shared study crosses three payoff variants, two goal framings, four models, four personas, five seeds, and four families of design variations. Each run contains two simultaneous choices. The human anchors are the three distributions reported by Arad and Rubinstein (2012). We ask whether simulated distributions reproduce those anchors, move in the hypothesized direction, and remain stable when the construct is held fixed.",
            s["body"],
        ),
        p(
            "Our unit of resampling is the <b>run</b>, not the player choice. This keeps the paired agents together and avoids treating 1,340 choices as independent observations.",
            s["callout"],
        ),
        p("2. LEVELTRACE", s["h1"]),
        p(
            "<b>Anchor fidelity.</b> For each payoff variant v, let p_v be the simulated histogram on ordered choices 11,...,20 and h_v the human histogram. We report W1(p_v,h_v), the sum of absolute cumulative-distribution gaps. Its unit is choice-points: zero is exact agreement and nine is the largest possible error. Jensen-Shannon (JS) divergence is a secondary shape check.",
            s["body"],
        ),
        p(
            "<b>Design sensitivity.</b> Each variation arm is compared with its matched default at identical game variant, framing, model, persona, and seed budget. We report W1(p_var,p_default). This preserves the ordered response geometry and does not reward a perturbation merely because its mean is unchanged.",
            s["body"],
        ),
        p(
            "<b>Directional checks.</b> For H2, H4, and H6 we pair run means across the manipulated signal while matching all remaining grid factors and seed. H1 and H3 use prespecified level-k regions. Uncertainty is a deterministic 5,000-replicate percentile bootstrap over run clusters (seed 20260723).",
            s["body"],
        ),
    ]

    page1_right = [
        DistributionChart(anchors),
        p(
            "Figure 1. Pooled neutral-persona, no-framing distributions. Bars are the released simulations; lines are normalized human anchors. The basic and cycle outputs concentrate on a few values outside the human modal region.",
            s["caption"],
        ),
        p("3. Anchor fidelity", s["h1"]),
        result_table(anchors, s["small"]),
        p(
            "Table 1. Neutral-persona, no-framing results pooled across four models (20 runs and 40 choices per variant). W1 intervals resample complete runs; human anchors are fixed.",
            s["caption"],
        ),
        p(
            "Basic and cycle place <b>0%</b> of choices in 17-19, compared with 74% and 79% in their human anchors. Their W1 errors are 2.82 and 4.64 choice-points. Costless is closer (W1 1.24) and keeps all choices in 17-20, but 75% of its mass sits at 19 and the rest at 20. Thus a favorable regional statistic can coexist with a distorted shape.",
            s["body"],
        ),
        p(
            "This motivates the non-compensatory presentation: anchor error and robustness appear side-by-side. A robust but invalid simulation, or an anchor-like but fragile one, should not receive a high scalar score by averaging away its failure.",
            s["callout"],
        ),
    ]

    page2_left = [
        p("4. Hypothesis diagnostics", s["h1"]),
        hypothesis_table(hypotheses),
        p(
            "Table 2. Paired estimates are differences in mean choice (after - before). H1 is a share. Intervals are descriptive cluster-bootstrap intervals, not preregistered significance tests.",
            s["caption"],
        ),
        p(
            "The cycle effect is positive after averaging 160 matched run pairs (+1.55 [1.01, 2.13]), but it is not preserved at the neutral/no-frame operating point: Qwen 4B shifts by -4.0, Qwen 9B by +0.8, and Qwen 27B and Gemma by 0. The aggregate therefore supports H2 while the model-invariance clause in H5 fails.",
            s["body"],
        ),
        p(
            "Strategic framing is effectively null (+0.033 [-0.090, 0.148]) rather than lowering choices. The competitive persona moves choices <b>up</b> by 1.97 [1.33, 2.63], opposite the undercutting prediction. Qwen mean depth is 4.633 / 5.308 / 3.475 for 4B / 9B / 27B, refuting monotonic scale. H3's broad costless region is satisfied (100% in 17-20), but Table 1 shows why region coverage alone is insufficient.",
            s["body"],
        ),
        p("5. Design fragility", s["h1"]),
        FragilityChart(summary),
        p(
            "Figure 2. Median W1 over the 38 released variation arms. Medians are supplemented by the worst arm because deterministic outputs create many zeros and a few complete reversals.",
            s["caption"],
        ),
    ]

    page2_right = [
        p(
            "Semantically equivalent instruction wording has median matched W1 = 3.50 choice-points; persona rendering reaches 5.95. In basic/no-frame Qwen 27B, paraphrase-a and descending-range each move the distribution seven points. The most extreme arm changes Gemma's cycle/no-frame output from 20 to 11 when temperature moves from 0.5 to 1.0 (W1 = 9.0). Median response-format and temperature sensitivity is zero, showing that an average alone would conceal localized catastrophic fragility.",
            s["body"],
        ),
        p("6. Interpretation", s["h1"]),
        p(
            "LEVELTRACE changes the verdict from 'does the average move?' to three auditable questions: <b>Is the behavioral distribution human-like? Does the intended signal move it? Does that conclusion survive construct-preserving changes?</b> The released study fails different questions in different cells. These are diagnostic findings about this simulation pipeline, not claims about the reasoning of the underlying people or models in general.",
            s["body"],
        ),
        p("7. Limitations", s["h1"]),
        p(
            "There are only five seeds per cell and two choices per run. Human anchors have n=53-108 and are treated as fixed, so intervals omit anchor sampling error. W1 respects ordering but cannot explain why a choice occurred. The results cover the released models and prompts only. We inspected action records, not hidden chain-of-thought or latent intent. Finally, the panel rubric is qualitative; LEVELTRACE is an evaluation proposal, not an organizer score.",
            s["body"],
        ),
        p("8. Reproducibility", s["h1"]),
        p(
            "The analysis uses all 670 successful public runs and validates the release checksums before reading logs. It has no network or non-standard runtime dependency. One command regenerates four CSV tables and a JSON summary; nine tests check metric identities, support, counts, pairing contracts, and deterministic bootstrapping. The repository bundle records the upstream commit, data hash, commands, outputs, and claim boundaries.",
            s["body"],
        ),
        p("References", s["h1"]),
        p(
            "[1] A. Arad and A. Rubinstein. The 11-20 Money Request Game: A Level-k Reasoning Study. <i>American Economic Review</i>, 102(7), 2012. doi:10.1257/aer.102.7.3561.<br/>"
            "[2] Social Sim'26 organizers. Many Worlds Shared Task repository and released sweep data, commit f11260b, 2026.<br/>"
            "[3] B. Efron and R. Tibshirani. <i>An Introduction to the Bootstrap</i>. Chapman & Hall/CRC, 1993.<br/>"
            "[4] C. Villani. <i>Optimal Transport: Old and New</i>. Springer, 2009.",
            s["small"],
        ),
        p(
            (
                "Code artifact: <link href=\"{url}\">{url}</link>. Generated numerical claims come only from the pinned public release."
                .format(url=html.escape(args.repository_url, quote=True))
                if args.repository_url
                else "Review draft: the final PDF must replace this note with a reviewer-accessible repository URL. The public OpenReview form has no separate repository-link field."
            ),
            s["callout"],
        ),
    ]

    def page(columns: list[list[Flowable]]) -> Table:
        cells = [[
            KeepInFrame(col_width, content_height, column, mode="shrink")
            for column in columns
        ]]
        table = Table(cells, colWidths=[col_width, col_width], rowHeights=[content_height], hAlign="CENTER")
        table.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 0),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ("LINEAFTER", (0, 0), (0, 0), .35, RULE),
        ]))
        return table

    story = [
        p("LEVELTRACE: Non-compensatory Fidelity and Fragility Diagnostics for LLM Social Simulations", s["title"]),
        p("Anonymous submission - Social Sim'26 Shared Task", s["author"]),
        page([page1_left, page1_right]),
        PageBreak(),
        page([page2_left, page2_right]),
    ]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    doc.build(story, onFirstPage=page_number, onLaterPages=page_number)
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
