import unittest
import os
import json
import csv
import tempfile
import shutil
from unittest.mock import MagicMock
import src.monitor as mon

class TestMonitor(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.orig_csv = mon.CSV_PATH
        self.orig_log = mon.PROD_LOG_PATH
        self.orig_json = mon.STATE_JSON_PATH

        mon.CSV_PATH = os.path.join(self.test_dir, "telemetry_db.csv")
        mon.PROD_LOG_PATH = os.path.join(self.test_dir, "production_log.txt")
        mon.STATE_JSON_PATH = os.path.join(self.test_dir, "live_state.json")

        # Számlálók nullázása
        mon.metrics["prev_state"] = None
        mon.metrics["state_transitions"] = 0
        mon.metrics["total_samples"] = 0
        mon.metrics["running_samples"] = 0
        mon.metrics["downtime_samples"] = 0

    def tearDown(self):
        mon.CSV_PATH = self.orig_csv
        mon.PROD_LOG_PATH = self.orig_log
        mon.STATE_JSON_PATH = self.orig_json
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def send_telemetry(self, payload_dict):
        msg = MagicMock()
        msg.payload = json.dumps(payload_dict).encode("utf-8")
        mon.on_message(None, None, msg)

    def test_telemetry_processing_and_oee(self):
        # 1. minta: Üresjárat
        self.send_telemetry({
            "timestamp": "2026-11-28 12:00:01",
            "machine_state": "Üresjárat",
            "model": "Standard Alkatrész",
            "speed_pct": 100,
            "total_parts": 0,
            "scrap_parts": 0,
            "cycle_time_s": 2.0,
            "part_completed": False
        })
        # 2. minta: Működik, 1 darab kész (OK)
        self.send_telemetry({
            "timestamp": "2026-11-28 12:00:02",
            "machine_state": "Működik",
            "model": "Standard Alkatrész",
            "speed_pct": 100,
            "total_parts": 1,
            "scrap_parts": 0,
            "cycle_time_s": 1.98,
            "part_completed": True,
            "is_scrap": False
        })

        self.assertEqual(mon.metrics["state_transitions"], 1)
        self.assertEqual(mon.metrics["total_samples"], 2)
        self.assertEqual(mon.metrics["running_samples"], 1)

        with open(mon.STATE_JSON_PATH, "r", encoding="utf-8") as f:
            snap = json.load(f)
        self.assertEqual(snap["availability_pct"], 50.0)
        self.assertEqual(snap["quality_pct"], 100.0)
        self.assertEqual(snap["oee_pct"], 50.0)

        # Production log ellenőrzése
        with open(mon.PROD_LOG_PATH, "r", encoding="utf-8") as f:
            log_text = f.read()
        self.assertIn("PART COMPLETED (OK)", log_text)

    def test_csv_rolling_window_50_rows(self):
        for i in range(60):
            self.send_telemetry({
                "timestamp": f"2026-11-28 12:01:{i:02d}",
                "machine_state": "Működik",
                "total_parts": i + 1,
                "scrap_parts": 0,
                "cycle_time_s": 2.0
            })

        with open(mon.CSV_PATH, "r", encoding="utf-8-sig") as f:
            rows = list(csv.reader(f, delimiter=";"))
        # 1 fejléc + max 50 adat-sor = 51 sor
        self.assertEqual(len(rows), 51)

if __name__ == "__main__":
    unittest.main()