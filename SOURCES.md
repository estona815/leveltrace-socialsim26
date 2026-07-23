# Source notes

Checked 2026-07-23 KST. Competition facts below come from organizer-controlled
pages or the organizer's public repositories. Source facts are kept separate
from our design choices and generated findings.

## Competition facts

1. [Social Sim'26 shared-task call](https://sites.google.com/view/social-sims-with-llms/call-for-shared-task)
   - Deadline: 2026-08-07 Anywhere on Earth.
   - Required contribution: evaluation method over one or more released
     studies, runnable post-processing code, stored result tables, a two-page
     paper with unlimited appendix, and a code-repository link.
   - Submission system: OpenReview.
   - Recognition: winner, runner-up, and creativity awards; reviewed accepted
     submissions may be presented at the workshop and posted on its website.
2. [Organizer task repository](https://github.com/sandbox-social/socsim26_sharedtask)
   - Pinned commit: `f11260bdf8363f0dd61a96fc05dca2139a509dcd`.
   - Documents the five studies, 670 Beauty Contest runs, action-event schema,
     evaluation toolkit, and reproducibility workflow.
3. [Organizer Hugging Face release](https://huggingface.co/datasets/ComplexDataLab/socsim26-sharedtask)
   - Public and not gated when checked.
   - `beauty_contest_sweep.tar.gz` SHA-256:
     `62e80580beaa63af652942ecd1d2953640c34e7606539a91a6fc455ee4a34f95`.
   - Release license: CC BY 4.0 for organizer-generated model outputs; upstream
     anchor/persona sources retain their own terms.
4. [OpenReview venue](https://openreview.net/group?id=colmweb.org%2FCOLM%2F2026%2FWorkshop%2FSocial_Sim_Shared_Task)
   - Public venue landing page and public invitation metadata observed.
   - Required form fields: title, author profiles, keywords, abstract, and PDF;
     TL;DR is optional.
   - All authors must have OpenReview profiles before submission.
   - PDF constraint in the public invitation: `.pdf`, maximum 50 MB.
   - Submission note license: CC BY 4.0.
   - Venue-level `instructions` is empty; neither the public invitation nor the
     organizer repository specifies A4, US Letter, or a paper template. The
     organizer call specifies only the two-page main-paper limit.

## Research anchors

1. Arad, A. and Rubinstein, A. (2012). "The 11-20 Money Request Game: A
   Level-k Reasoning Study." *American Economic Review*, 102(7), 3561-3573.
   DOI: [10.1257/aer.102.7.3561](https://doi.org/10.1257/aer.102.7.3561).
2. Efron, B. and Tibshirani, R. (1993). *An Introduction to the Bootstrap*.
   Used to motivate cluster-level percentile bootstrapping; our exact algorithm
   is in `src/leveltrace.py`.
3. Villani, C. (2009). *Optimal Transport: Old and New*. Used only as general
   background for ordered Wasserstein distance.

## Our design choices

- Study selected: `beauty_contest`, because it is the smallest complete public
  release and ships three explicit human distributions.
- Primary fidelity measure: ordered discrete Wasserstein-1 distance in original
  choice-points.
- Robustness measure: W1 from every variation arm to its matched default.
- Uncertainty: 5,000 percentile bootstrap replicates over complete two-player
  runs, seed `20260723`.
- No scalar combination of anchor fidelity and design sensitivity.

## Generated facts

All generated values in the paper trace to:

- `_artifacts/intermediate/results/anchor_fidelity.csv`
- `_artifacts/intermediate/results/hypothesis_checks.csv`
- `_artifacts/intermediate/results/variation_sensitivity.csv`
- `_artifacts/intermediate/results/summary.json`

## Format decision

The review draft uses US Letter (612 x 792 points). This is a project choice,
not an organizer requirement. It was retained because the checked official
sources provide no page-size or template constraint and the PDF satisfies the
explicit two-page and OpenReview file-size/type contract. The submitting team
must recheck the live form immediately before upload in case the organizers
change instructions.
