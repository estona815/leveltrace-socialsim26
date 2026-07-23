# LEVELTRACE_SOCSIM26

LEVELTRACE is an entry package for the COLM 2026 Social Sim'26 Shared Task.
It evaluates the released `beauty_contest` simulation without collapsing
construct fidelity and design robustness into one compensatory score.

The submission has three parts:

- a two-page anonymous paper for OpenReview;
- standard-library analysis code and tests for a public code repository;
- a user-controlled submission handoff that keeps identity, authorship, and
  OpenReview acceptance outside the automation boundary.

## Main result

At the neutral-persona, no-framing operating point, the released basic and
cycle simulations put 0% of choices in the human 17-19 modal region. Their
ordered Wasserstein-1 errors are 2.82 and 4.64 choice-points. Across the 38
design-variation arms, semantically equivalent wording has median matched W1
3.50 and persona rendering has median 5.95; the worst released arm spans the
entire nine-point response range.

These are descriptive findings about the pinned public release. They are not
claims about people, model internals, other model versions, or organizer
acceptance.

## Reproduce

Python 3.11 or newer is recommended. The analysis and tests use only the
standard library.

```bash
python3 -m unittest discover -s tests -v
python3 scripts/run_analysis.py \
  --study /path/to/extracted/beauty_contest \
  --output results
```

Download the exact public study release and verify it before extraction:

```bash
mkdir -p _tmp/upstream/data
curl -fL -o beauty_contest_sweep.tar.gz \
  https://huggingface.co/datasets/ComplexDataLab/socsim26-sharedtask/resolve/main/beauty_contest_sweep.tar.gz
printf '%s  %s\n' \
  '62e80580beaa63af652942ecd1d2953640c34e7606539a91a6fc455ee4a34f95' \
  'beauty_contest_sweep.tar.gz' | shasum -a 256 -c -
tar xzf beauty_contest_sweep.tar.gz -C _tmp/upstream/data
```

The repository bundle includes the generated `results/` tables so a reviewer
can inspect every numerical claim without downloading the source data. Four
metric-only tests run without the data; all nine tests run after the verified
release is extracted at the path above.

## Key files

- `src/leveltrace.py` - metrics, cluster bootstrap, and analysis tables
- `scripts/run_analysis.py` - one-command analysis
- `tests/test_leveltrace.py` - metric and released-data contract tests
- `paper/paper_source.md` - human-readable paper source
- `results/summary.json` - compact, machine-readable result summary
- `SUBMISSION_HANDOFF.md` - exact user-controlled OpenReview handoff
- `SOURCES.md` - source facts and pinned provenance
- `STATUS.md` - validation, duplicate audit, and remote-state boundary

## License and data

The original code in this project is MIT licensed. The organizer's generated
simulation outputs are CC BY 4.0 and are not redistributed in the repository
bundle. See `DATA_ATTRIBUTION.md` for exact provenance and upstream conditions.
