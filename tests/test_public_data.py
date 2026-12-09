from __future__ import annotations

import hashlib
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import evaluation_time
import promote_current_season_snapshot as promotion
import run_data_audit as audit


FIXTURE_HEADER = b"Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR\n"
FIXTURE_BYTES = FIXTURE_HEADER + b"T1,01/08/2026,Test Alpha,Test Beta,1,0,H\n"


class LocalFootballDataTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.raw_dir = self.root / "data/raw/football_data"
        self.raw_dir.mkdir(parents=True)
        self.fixture_path = self.raw_dir / "fixture.csv"
        self.fixture_path.write_bytes(FIXTURE_BYTES)
        self.digest = hashlib.sha256(FIXTURE_BYTES).hexdigest()
        self.sources = pd.DataFrame(
            [
                {
                    "season": "fixture",
                    "raw_path": self.fixture_path.relative_to(self.root).as_posix(),
                    "source_url": promotion.SOURCE_URL,
                    "sha256": self.digest,
                    "bytes": len(FIXTURE_BYTES),
                    "snapshot_kind": "historical_frozen",
                    "snapshot_captured_at": pd.NA,
                }
            ]
        )
        self.enterContext(patch.object(audit, "ROOT", self.root))
        self.enterContext(patch.object(audit, "RAW_DIR", self.raw_dir))

    def test_locked_local_csv_verifies(self) -> None:
        manifest = audit.ensure_raw_sources(self.sources)
        self.assertEqual(manifest.loc[0, "actual_sha256"], self.digest)
        self.assertTrue(manifest.loc[0, "checksum_ok"])

    def test_missing_local_csv_preserves_existing_audit(self) -> None:
        self.fixture_path.unlink()
        reports = self.root / "reports"
        reports.mkdir()
        output = reports / "DATA_AUDIT.md"
        output.write_text("existing audit", encoding="utf-8")
        with (
            patch.object(audit, "REPORTS_DIR", reports),
            patch.object(audit, "load_source_catalog", return_value=self.sources),
            redirect_stderr(io.StringIO()) as stderr,
        ):
            status = audit.main(["--verify-inputs"])
        self.assertEqual(status, 1)
        self.assertIn("Missing local CSV", stderr.getvalue())
        self.assertIn(promotion.SOURCE_URL, stderr.getvalue())
        self.assertEqual(output.read_text(encoding="utf-8"), "existing audit")

    def test_changed_local_csv_is_rejected_without_overwriting(self) -> None:
        changed = FIXTURE_BYTES.replace(b",1,0,H", b",2,0,H")
        self.fixture_path.write_bytes(changed)
        with self.assertRaisesRegex(audit.AuditError, "checksum mismatch"):
            audit.ensure_raw_sources(self.sources)
        self.assertEqual(self.fixture_path.read_bytes(), changed)

    def test_empty_local_csv_has_a_clear_error(self) -> None:
        self.fixture_path.write_bytes(b"")
        with self.assertRaisesRegex(audit.AuditError, "Empty CSV"):
            audit.ensure_raw_sources(self.sources)

    def test_verification_mode_does_not_build_reports(self) -> None:
        with (
            patch.object(audit, "load_source_catalog", return_value=self.sources),
            patch.object(audit, "write_outputs") as write_outputs,
            redirect_stdout(io.StringIO()) as stdout,
        ):
            status = audit.main(["--offline", "--verify-inputs"])
        self.assertEqual(status, 0)
        self.assertIn("Verified 1 local Football-Data snapshots", stdout.getvalue())
        write_outputs.assert_not_called()

    def test_manual_promotion_preserves_previous_artifact_lineage(self) -> None:
        previous_id = f"20260802T120000Z_{self.digest[:12]}"
        previous_path = self.raw_dir / f"{audit.CURRENT_SEASON}__{previous_id}.csv"
        previous_path.write_bytes(FIXTURE_BYTES)
        catalog = self.root / "config/current_season_snapshots.csv"
        catalog.parent.mkdir()
        legacy_run = "https://github.com/example/example/actions/runs/1"
        pd.DataFrame(
            [
                {
                    "season": audit.CURRENT_SEASON,
                    "snapshot_id": previous_id,
                    "raw_path": previous_path.relative_to(self.root).as_posix(),
                    "source_url": promotion.SOURCE_URL,
                    "captured_at": "2026-08-02T12:00:00Z",
                    "acquisition_run_url": legacy_run,
                    "artifact_name": "legacy-fixture",
                    "artifact_digest": "sha256:" + "a" * 64,
                    "sha256": self.digest,
                    "bytes": len(FIXTURE_BYTES),
                    "row_count": 1,
                    "date_min": "2026-08-01",
                    "date_max": "2026-08-01",
                }
            ],
            columns=audit.CURRENT_SNAPSHOT_COLUMNS,
        ).to_csv(catalog, index=False)
        candidate_bytes = FIXTURE_BYTES + b"T1,08/08/2026,Test Beta,Test Alpha,1,1,D\n"
        self.fixture_path.write_bytes(candidate_bytes)
        args = promotion.parse_args(
            [
                "--input", str(self.fixture_path),
                "--captured-at", "2026-08-09T12:00:00Z",
                "--required-through", "2026-08-08",
            ]
        )
        with patch.object(audit, "CURRENT_SNAPSHOT_CATALOG", catalog):
            result = promotion.promote(args)
            snapshots = audit.load_current_snapshot_catalog()
        self.assertEqual(len(snapshots), 2)
        self.assertEqual(snapshots.iloc[0]["acquisition_run_url"], legacy_run)
        self.assertTrue(snapshots.iloc[1][audit.ACQUISITION_ARTIFACT_COLUMNS].isna().all())
        self.assertEqual(result["row_count"], 2)
        self.assertEqual((self.root / str(result["raw_path"])).read_bytes(), candidate_bytes)
        self.assertEqual(previous_path.read_bytes(), FIXTURE_BYTES)


class SyntheticAvailabilityTests(unittest.TestCase):
    def test_history_includes_only_eligible_results_before_kickoff(self) -> None:
        matches = pd.DataFrame(
            [
                ("past", "2022-09-15T15:59:59Z", True),
                ("at_kickoff", "2022-09-15T16:00:00Z", True),
                ("future", "2022-09-15T16:00:01Z", True),
                ("excluded", "2022-09-15T12:00:00Z", False),
            ],
            columns=["match_id", "result_available_at", "model_eligible"],
        )
        history = evaluation_time.available_history(matches, "2022-09-15T19:00:00+03:00")
        self.assertEqual(history["match_id"].tolist(), ["past"])


if __name__ == "__main__":
    unittest.main()
