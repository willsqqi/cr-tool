from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from climate_rating.orchestration.jobs import (
    run_full_pipeline,
    run_ingestion_job,
    run_normalization_job,
    run_scoring_job,
)
from climate_rating.orchestration.context import build_run_context

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class MethodologyRuleTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.clone_root = Path(self.temp_dir.name) / "cr-tool"
        self.clone_root.mkdir(parents=True, exist_ok=True)
        for relative_name in ("config", "fixtures", "references", "src", "pyproject.toml"):
            source = PROJECT_ROOT / relative_name
            target = self.clone_root / relative_name
            if source.is_dir():
                shutil.copytree(source, target)
            else:
                shutil.copy2(source, target)
        self.context = build_run_context(self.clone_root, environment_name="local", as_of_date="2024-09-10")

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_bucket_progression_and_override_application(self) -> None:
        ingestion = run_ingestion_job(self.context)
        silver = run_normalization_job(self.context, ingestion)
        scoring = run_scoring_job(self.context, silver)

        snapshot = scoring["rating_snapshot"].set_index("ticker")
        self.assertEqual(snapshot.loc["ALFA", "base_rating"], "Transitioning to a Net Zero pathway")
        self.assertEqual(snapshot.loc["BETA", "base_rating"], "Disclosure")
        self.assertEqual(snapshot.loc["BETA", "final_rating"], "Integration")
        self.assertTrue(bool(snapshot.loc["BETA", "override_applied"]))
        self.assertEqual(snapshot.loc["GAMM", "base_rating"], "Integration")
        self.assertEqual(snapshot.loc["DELT", "base_rating"], "Management")
        self.assertEqual(snapshot.loc["EPSI", "base_rating"], "Not disclosed")
        self.assertEqual(snapshot.loc["FINA", "base_rating"], "Transitioning to a Net Zero pathway")
        self.assertNotIn("MISS", snapshot.index)

    def test_scope3_and_top_bucket_logic(self) -> None:
        ingestion = run_ingestion_job(self.context)
        silver = run_normalization_job(self.context, ingestion)
        scoring = run_scoring_job(self.context, silver)

        snapshot = scoring["rating_snapshot"].set_index("ticker")
        indicators = scoring["effective_indicators"]
        fina_indicators = indicators[indicators["ticker"] == "FINA"].set_index("indicator_code")

        self.assertTrue(bool(snapshot.loc["FINA", "material_scope3_required"]))
        self.assertTrue(bool(snapshot.loc["FINA", "net_zero_scope3_pass"]))
        self.assertTrue(bool(snapshot.loc["FINA", "v2_management_pass"]))
        self.assertTrue(bool(fina_indicators.loc["qualitative_evidence_flag", "normalized_value"]))
        self.assertTrue(bool(snapshot.loc["ALFA", "auto_top_bucket"]))

    def test_full_run_writes_minimal_outputs(self) -> None:
        run_full_pipeline(self.context)
        run_root = self.clone_root / "data" / "local" / "2024-09-10"
        self.assertTrue((run_root / "bronze" / "cdp.csv").exists())
        self.assertTrue((run_root / "silver" / "rating_snapshot.csv").exists())
        self.assertTrue((run_root / "gold" / "rating_snapshot_fact.csv").exists())
        self.assertTrue((run_root / "gold" / "summary.json").exists())
        self.assertTrue((self.clone_root / "data" / "local" / "_state" / "rating_history_fact.csv").exists())


if __name__ == "__main__":
    unittest.main()
