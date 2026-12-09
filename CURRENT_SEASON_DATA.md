# Current-season data operations

The 2026-27 season is a revisable source. Each local acquisition is stored at
a timestamped, checksum-bearing path. Keep the earlier raw versions in your
local archive and track their provenance in `config/current_season_snapshots.csv`.

## Current status

The active snapshot was captured on 13 September 2026 but contains 36 results
only through 7 September 2026. This is valid audit evidence and an explicit
freshness warning. It is not sufficient for a forecast that expects matches
completed through 13 September.

## Acquire and promote a refresh

Acquire the CSV manually from the
[official Football-Data season URL](https://www.football-data.co.uk/mmz4281/2627/T1.csv)
under the [provider's usage policy](https://football-data.co.uk/contact.php).
Save the original bytes locally, record the actual capture time with a timezone,
and independently establish the latest completed match date. Substitute those
two observed values in this example:

```powershell
python scripts/promote_current_season_snapshot.py `
  --input tmp/current-season/2026-27.csv `
  --captured-at 2026-09-14T05:30:00Z `
  --required-through 2026-09-13

python scripts/run_data_audit.py --verify-inputs
python scripts/run_data_foundation.py
```

Promotion fails before writing anything when the response is not a CSV, the
schema changes, match keys duplicate, row/date coverage regresses, or the
candidate does not reach `--required-through`. A successful promotion appends
`config/current_season_snapshots.csv` and writes a new immutable CSV in the
Git-ignored data directory. Existing GitHub acquisition fields record
historical provenance. Manual sources use the official URL, capture time and
file checksum.

Review the snapshot catalog and aggregate report diffs before publishing a
data checkpoint. Keep the raw CSVs and match-level outputs in local storage.

## Pre-prediction gate

Every live forecast must pass both acquisition-age and result-coverage checks:

```powershell
python scripts/check_current_season_freshness.py `
  --as-of 2026-09-14T20:00:00+03:00 `
  --required-through 2026-09-13 `
  --max-capture-age-hours 24
```

`--as-of` is the prediction time, not kickoff inferred from the raw result
file. `--required-through` is the latest completed league match date that the
operator has independently established. The gate fails closed if the snapshot
was captured after the prediction time, is too old, or ends before that date.

This check does not make Football-Data authoritative for fixtures or guarantee
that every same-day match is present. A future live prediction runner must also
validate the requested fixture against an official schedule source.
