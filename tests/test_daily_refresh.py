import json
import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import Mock

from utils import data_store, refresh, scrapers


class DailyRefreshTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        data_dir = Path(self.temp_dir.name)

        data_store.DATA_DIR = data_dir
        data_store.HISTORICAL_FILE = data_dir / "historical_overrides.json"
        data_store.PREDICTIONS_FILE = data_dir / "predictions_log.json"
        data_store.META_FILE = data_dir / "app_meta.json"
        data_store.SLATE_FILE = data_dir / "current_slate.json"
        data_store.SLATE_RESULTS_FILE = data_dir / "current_slate_results.json"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_get_todays_mlb_slate_does_not_return_old_cache(self):
        old_day = date(2026, 8, 9)
        data_store.save_current_slate(
            [{"away": "Old", "home": "Slate", "line": 8.5, "time": "7:00 PM UTC", "status": "Final"}],
            slate_date=old_day.isoformat(),
            source="test",
            updated_at=datetime(2026, 8, 9, 12, 0, 0),
        )

        games = scrapers.get_todays_mlb_slate(
            today=date(2026, 8, 10),
            request_get=Mock(side_effect=RuntimeError("network down")),
        )

        self.assertEqual(games, [])

    def test_refresh_daily_slate_is_idempotent_and_persists_results(self):
        today = date(2026, 8, 10)
        data_store.set_override("mets@yankees", [10, 8, 7, 11], "test data")

        fake_slate = [
            {"away": "Mets", "home": "Yankees", "line": 8.5, "time": "5:05 PM UTC", "status": "Scheduled"}
        ]

        original_fetcher = refresh.get_todays_mlb_slate
        refresh.get_todays_mlb_slate = lambda force_refresh=False, today=None: fake_slate
        try:
            first = refresh.refresh_daily_slate(today=today)
            second = refresh.refresh_daily_slate(today=today)
        finally:
            refresh.get_todays_mlb_slate = original_fetcher

        self.assertEqual(len(first), 1)
        self.assertEqual(len(second), 1)

        saved_results = data_store.get_slate_results()
        self.assertEqual(saved_results["date"], today.isoformat())
        self.assertEqual(len(saved_results["games"]), 1)
        self.assertEqual(saved_results["games"][0]["result"]["matchup"], "Mets @ Yankees")

        predictions = data_store.get_prediction_log()
        self.assertEqual(len(predictions), 1)
        self.assertEqual(predictions[0]["date"], today.isoformat())
        self.assertEqual(predictions[0]["matchup"], "Mets @ Yankees")

    def test_fetch_mlb_slate_parses_live_events(self):
        response = Mock()
        response.json.return_value = {
            "events": [
                {
                    "date": "2026-08-10T23:05Z",
                    "status": {"type": {"shortDetail": "Scheduled"}},
                    "competitions": [
                        {
                            "competitors": [
                                {"homeAway": "away", "team": {"displayName": "Mets"}},
                                {"homeAway": "home", "team": {"displayName": "Yankees"}},
                            ],
                            "odds": [{"overUnder": 9.0}],
                        }
                    ],
                }
            ]
        }
        response.raise_for_status.return_value = None

        games = scrapers.fetch_mlb_slate(
            target_date=date(2026, 8, 10),
            request_get=Mock(return_value=response),
        )

        self.assertEqual(
            games,
            [{"away": "Mets", "home": "Yankees", "line": 9.0, "time": "11:05 PM UTC", "status": "Scheduled"}],
        )


if __name__ == "__main__":
    unittest.main()
