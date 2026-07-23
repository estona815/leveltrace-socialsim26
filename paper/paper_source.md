# LEVELTRACE: Non-compensatory Fidelity and Fragility Diagnostics for LLM Social Simulations

Anonymous submission - Social Sim'26 Shared Task

## Abstract

A social simulation can match a headline mean while relying on the wrong
behavioral distribution, or change conclusions under a semantically equivalent
prompt. LEVELTRACE separates these failures. It reports ordered transport
distance to a human anchor, matched design sensitivity, and directional
hypothesis checks. We apply it to all 670 released runs (1,340 choices) of the
11-20 money-request study. Basic and cycle simulations place no mass in the
human 17-19 core, while surface changes move distributions by as much as the
full nine-point response range. A single compensatory score would hide these
distinct validity failures.

## Method

For each payoff variant, LEVELTRACE reports the ordered Wasserstein-1 distance
between the simulated and human choice histograms. The unit is choice-points.
It separately compares each design-variation arm with its matched default at
the same game variant, framing, model, persona, and seed budget. Signal effects
are differences between run means matched on the remaining grid factors and
seed. Percentile intervals use 5,000 deterministic bootstrap replicates over
complete simulation runs, keeping each two-player cluster intact.

The two axes are deliberately not averaged: a robust but invalid simulation and
an anchor-like but fragile simulation are different failures.

## Results

At the neutral-persona, no-framing operating point, basic and cycle put 0% of
choices in 17-19, versus 74% and 79% in the human anchors. Their W1 errors are
2.82 [1.87, 3.90] and 4.64 [3.44, 5.60] choice-points. Costless is closer at
1.24 [1.14, 1.44] and keeps all choices in 17-20, but 75% of its mass is at 19
and the rest at 20.

Across 160 matched run pairs, the cycle effect is +1.55 [1.01, 2.13], but it is
not preserved at the neutral/no-frame operating point: Qwen 4B shifts by -4.0,
Qwen 9B by +0.8, and Qwen 27B and Gemma by 0. Strategic framing is effectively
null (+0.033 [-0.090, 0.148]). The competitive persona moves choices up by 1.97
[1.33, 2.63], opposite the undercutting prediction. Qwen mean depth is 4.633 /
5.308 / 3.475 for 4B / 9B / 27B, so it is not monotonic in scale.

Across 38 design-variation arms, median W1 is 3.50 for instruction wording and
5.95 for persona rendering. In basic/no-frame Qwen 27B, paraphrase-a and
descending-range each move the choice distribution seven points. The most
extreme arm changes Gemma's cycle/no-frame output from 20 to 11 when temperature
moves from 0.5 to 1.0, giving W1 = 9.0. Median response-format and temperature
sensitivity is zero, so medians alone conceal localized catastrophic fragility.

## Limitations

There are five seeds per cell and two choices per run. Human anchors have
n=53-108 and are fixed in our bootstrap. W1 cannot explain why a choice
occurred. Findings cover only the released models, prompts, and logs. They are
diagnostics of this simulation pipeline, not claims about people or the models
in general.

## Reproducibility

The code uses all 670 successful runs after validating the organizer checksums.
It has no network or non-standard runtime dependency. One command regenerates
four CSV tables and a JSON summary; nine tests cover metric identities, support,
counts, pairing contracts, and deterministic bootstrapping.

## References

1. Arad, A. and Rubinstein, A. The 11-20 Money Request Game: A Level-k
   Reasoning Study. American Economic Review 102(7), 2012.
2. Social Sim'26 organizers. Many Worlds Shared Task repository and released
   sweep data, commit f11260b, 2026.
3. Efron, B. and Tibshirani, R. An Introduction to the Bootstrap, 1993.
4. Villani, C. Optimal Transport: Old and New, 2009.
