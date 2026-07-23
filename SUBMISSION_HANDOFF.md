# OpenReview submission handoff

## Exact submission target

- Venue: COLM 2026 Social Sim'26 Shared Task
- Deadline: 2026-08-07 Anywhere on Earth
- Portal: https://openreview.net/group?id=colmweb.org%2FCOLM%2F2026%2FWorkshop%2FSocial_Sim_Shared_Task
- Paper review draft: `_artifacts/final/LEVELTRACE_SOCSIM26__paper__2026-07-23__v001.pdf`
- Repository seed: `_artifacts/final/LEVELTRACE_SOCSIM26__repository__2026-07-23__v001.zip`

The repository ZIP is not an OpenReview upload. Publish its contents to a
reviewer-accessible, user-controlled code repository. The public OpenReview
invitation has no separate repository-URL field, while the organizer call
requires a repository link. Therefore the current PDF is a review draft: insert
the real repository URL into the paper and regenerate the two-page PDF before
upload. The evaluator-handoff ZIP is also not an upload artifact.

## Proposed metadata

Title:

> LEVELTRACE: Non-compensatory Fidelity and Fragility Diagnostics for LLM Social Simulations

Abstract:

> A social simulation can match a headline mean while relying on the wrong
> behavioral distribution, or change conclusions under a semantically
> equivalent prompt. LEVELTRACE separates these failures. It reports ordered
> transport distance to a human anchor, matched design sensitivity, and
> directional hypothesis checks. We apply it to all 670 released runs (1,340
> choices) of the 11-20 money-request study. Basic and cycle simulations place
> no mass in the human 17-19 core, while surface changes move distributions by
> as much as the full nine-point response range. A single compensatory score
> would hide these distinct validity failures.

Suggested keywords: `social simulation`, `evaluation`, `robustness`,
`level-k reasoning`, `LLM agents`.

Suggested optional TL;DR:

> Separate human-anchor fidelity from prompt-design fragility: on the released
> 11-20 game, some meaning-preserving changes move the choice distribution
> across the full nine-point range.

Public OpenReview invitation fields checked on 2026-07-23: title, author
profiles, keywords, optional TL;DR, abstract, and PDF. All authors must have
OpenReview profiles. The invitation accepts PDF up to 50 MB and applies CC BY
4.0 to the submission note. No page-size or template restriction is listed.

## User-controlled gates

Before pressing Submit, the submitting team must:

1. sign in to OpenReview and verify the live deadline and form;
2. enter real authors, affiliations, and contact details;
3. obtain every co-author's approval and confirm the author order;
4. publish the repository bundle under a reviewer-accessible URL the team
   controls, insert it into the paper, and regenerate/review the PDF;
5. review any venue-required ethics, license, conflict, anonymity, or AI-use
   disclosure fields and answer them truthfully;
6. preview the rendered PDF and confirm it remains two pages;
7. submit and preserve the OpenReview forum URL, timestamp, and receipt.

No author identity, consent, account state, policy attestation, repository URL,
submission receipt, or acceptance is asserted by this local package. Because
the repository URL is not yet available, the local PDF is not claimed as a
contract-complete final upload.

## Pre-submit validation

```bash
python3 -m unittest discover -s tests -v
python3 scripts/run_analysis.py --study /path/to/beauty_contest --output results
pdfinfo LEVELTRACE_SOCSIM26__paper__2026-07-23__v001.pdf
shasum -a 256 LEVELTRACE_SOCSIM26__paper__2026-07-23__v001.pdf
shasum -a 256 LEVELTRACE_SOCSIM26__repository__2026-07-23__v001.zip
```
