# Football-Data raw snapshots

Store local, byte-for-byte snapshots from the
[Football-Data Turkish league page](https://www.football-data.co.uk/turkeym.php)
here under its [fair data usage policy](https://football-data.co.uk/contact.php).
The repository tracks the catalogs:

- [Historical sources](../../../config/raw_sources.csv) lists each season's
  URL, byte count, and SHA-256. Save each locked file as `<season>.csv`.
- [Current-season snapshots](../../../config/current_season_snapshots.csv)
  records the exact versioned `raw_path`, capture time, source, and checksum.
  The latest catalog row is the active snapshot.

Keep verified copies in a local archive. A live source URL can serve newer
bytes, so reproducing a frozen run requires a copy with its exact catalogued
checksum. A source refresh follows
[the current-season procedure](../../../CURRENT_SEASON_DATA.md).

From the repository root, run `python scripts/run_data_audit.py --verify-inputs`
to check the locally supplied files. Preserve their original encoding and line
endings. The CSVs are Git-ignored, and builds read them as immutable inputs.

