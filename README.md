# AI SuperLig

Research repository for probabilistic prediction of Turkish Süper Lig matches.
The completed development benchmarks span naive baselines, Poisson models,
and the Stage 7 small-data ML challengers. The walk-forward evaluation covers
1,413 matches across the 2021-22 through 2024-25 development seasons.

The [Stage 7 challenger](reports/ML_CHALLENGER_REPORT.md) measured a paired
log-loss difference of +0.000087 against the Stage 6 benchmark, with a 95%
interval spanning zero. The current release contains research benchmarks.
The 2025-26 final holdout remains sealed.

The current season is not treated as a frozen one-time download. See
`CURRENT_SEASON_DATA.md` for immutable refresh, promotion, and pre-prediction
freshness gates.

## Reproduce the data foundation

Place the exact Football-Data snapshots listed in the
[local input guide](data/raw/football_data/README.md) in your checkout. The
catalogs record source URLs, byte counts, and SHA-256 values. Install the pinned
dependencies, verify the inputs, and run the offline pipeline:

```powershell
python -m pip install -r requirements.txt
python scripts/run_data_audit.py --verify-inputs
python scripts/run_data_foundation.py
```

The build verifies immutable raw-file checksums and locked schemas, regenerates
the Phase 0 audit, and creates the local canonical and market tables. Missing
files and checksum mismatches stop the build before it replaces audit reports.

The official TFF kickoff snapshot has a separate bootstrap that recreates it
into an empty raw-data target:

```powershell
python scripts/bootstrap_tff_kickoffs.py
```

The bootstrap records every source URL, response checksum, and byte count in an
immutable manifest and refuses to overwrite an existing snapshot.

## Phase 0 outputs

- `reports/DATA_AUDIT.md`: answer-first audit and GO/NO-GO decision;
- `reports/current_season_snapshot_audit.csv`: capture age, coverage, and source-revision evidence;
- `reports/schema_by_season.csv`: season-by-column schema matrix;
- `reports/missingness_by_season.csv`: column completeness evidence;
- `reports/teams_by_season.csv`: every distinct source team by season;
- `reports/PHASE0_REVIEW.md`: decisions for administrative results and aliases;
- `DATA_CONTRACT.md`: normalized match and isolated market table contracts;
- `LEAKAGE_CONTRACT.md`: non-negotiable time and feature rules.

Additional CSVs preserve season summaries, odds coverage, approved aliases,
schema changes, and source provenance. The reviewed administrative-result rows
are generated locally as `reports/suspected_non_played_matches.csv`.
The audit fails if its detected candidate set diverges from the reviewed config.

## Canonical outputs

The offline build writes the match-level tables locally:

- `data/processed/canonical_matches.csv`: one traceable match row with kickoff,
  conservative result availability, on-pitch score targets, eligibility, and
  Football-Data lineage;
- `data/processed/market_benchmark.csv`: de-vigged H/D/A closing probabilities,
  kept physically and logically separate from predictive features;
- `reports/CANONICAL_DATA_AUDIT.md`: coverage, exclusions, reviewed source
  conflicts, and the canonical-build verdict;
- `reports/canonical_data_quality_by_season.csv`: per-season eligibility,
  kickoff, and market coverage;
- `reports/tff_kickoff_join_audit.csv`: auditable 2017-19 TFF join evidence;
- `MODEL_DESIGN.md`: deferred design for the dynamic promoted-team prior.

The audited Football-Data kickoff values from 2019-20 onward are interpreted as
UK-clock time after exact summer and winter cross-checks against TFF. The build
converts them from `Europe/London` to `Europe/Istanbul`, including daylight
saving changes. The 2017-18 and 2018-19 gaps are backfilled from committed
official TFF archive snapshots. The primary market benchmark uses closing
market-average odds from 2019-20 onward; the earlier Pinnacle closing odds are
retained as a clearly labelled secondary regime rather than mixed into the
primary benchmark.

Future evaluation code must obtain visible historical outcomes through
`scripts/evaluation_time.py`, which enforces the strict availability boundary
and rejects timezone-naive prediction timestamps.

## Reproduce the first baselines

Run the complete offline foundation and chronological baseline evaluation with:

```powershell
python scripts/run_baseline_evaluation.py
```

This creates per-match development predictions, aggregate metrics, and
`reports/BASELINE_REPORT.md`. The split is frozen in
`config/evaluation_splits.csv`: 2021-22 through 2024-25 are walk-forward
development seasons, while 2025-26 remains a sealed final holdout. See
`EVALUATION_PROTOCOL.md` for metric definitions and leakage rules, and
`ROADMAP.md` for the ordered path to the 2026-27 prediction runner.

## Reproduce the independent Poisson model

Run the foundation, the naive baselines, and the Stage 4 independent Poisson
walk-forward evaluation with:

```powershell
python scripts/run_poisson_evaluation.py
```

This regenerates the baseline outputs, then writes per-match Poisson
predictions, metrics, and `reports/POISSON_REPORT.md` under the same frozen
split. The model specification is recorded in `MODEL_DESIGN.md`.

## Reproduce the time-decayed Dixon-Coles model

Run every earlier stage plus the Stage 5 walk-forward decay grid, nested
chronological decay selection, and ablations with:

```powershell
python scripts/run_dixon_coles_evaluation.py
```

This writes `reports/DIXON_COLES_REPORT.md`, per-match predictions, metrics,
per-season grid metrics, and the decay selection table. The selection rule is
in `EVALUATION_PROTOCOL.md`.

## Reproduce the dynamic promoted-team prior

Run every earlier stage plus the Stage 6 promoted-team prior, its nested `k`
selection, and ablations with:

```powershell
python scripts/run_promoted_prior_evaluation.py
```

This writes `reports/PROMOTED_PRIOR_REPORT.md`, per-match predictions, metrics,
the `k` grid, the `k` selection table, and the prior offsets. The design is in
`MODEL_DESIGN.md`.

## Reproduce the small-data ML challengers

Run every earlier stage plus the Stage 7 penalized multinomial logistic
challengers, nested penalty selection, and ablations with:

```powershell
python scripts/run_ml_challenger_evaluation.py
```

This writes `reports/ML_CHALLENGER_REPORT.md`, local per-match predictions,
metrics, the penalty grid, the penalty selection table, and fitted
coefficients. Use the verified snapshots for this full reproduction:

```powershell
python -m unittest discover -s tests -v
git diff --exit-code -- DATA_CONTRACT.md reports config/expected_schemas.json
```

Before any future live forecast, run the age-and-coverage gate documented in
`CURRENT_SEASON_DATA.md`. A successful offline build alone does not mean the
upstream current-season source is fresh.

## Git and CI

Work happens on short-lived branches and enters `main` through pull requests.
See `CONTRIBUTING.md` for the branch and commit convention. The
[public CI workflow](.github/workflows/phase0-ci.yml) checks that local data is
untracked and runs regression tests with synthetic inputs, including source
validation and leakage checks. The full match-level rebuild and integration
tests run locally using the verified source snapshots.

## Source

The raw inputs are the Turkish league CSVs linked by
[Football-Data](https://www.football-data.co.uk/turkeym.php). Field meanings,
including the distinction between pre-closing odds and `C`-suffixed closing
odds, follow the provider's
[data notes](https://www.football-data.co.uk/notes.txt).

Official kickoff backfill and reviewed administrative results are sourced from
the [Turkish Football Federation](https://www.tff.org/). Exact page URLs and
checksums are preserved in the raw manifest and review-source configuration.

## License

The original project code is available under the [MIT License](LICENSE).

Third-party data, including source snapshots and source-derived records,
remains subject to its upstream terms. See the
[Football-Data fair data usage policy](https://football-data.co.uk/contact.php)
and the [Turkish Football Federation terms of use](https://www.tff.org/Default.aspx?pageID=179).
