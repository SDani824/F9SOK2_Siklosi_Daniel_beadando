import unittest
import json
import os
import tempfile
import shutil

class TestDashboardLogic(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.state_file = os.path.join(self.test_dir, "live_state.json")

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_live_state_json_schema_validation(self):
        # Ellenőrzi, hogy a dashboard által olvasott JSON tartalmazza-e az összes kötelező kulcsot
        sample_state = {
            "timestamp": "2026-11-28 17:30:00",
            "machine_state": "Működik",
            "sub_status": "WORKING (W1 Megmunkálás)",
            "error_code": None,
            "model": "Standard Alkatrész",
            "speed_pct": 100,
            "total_parts": 12,
            "scrap_parts": 1,
            "availability_pct": 85.0,
            "performance_pct": 98.5,
            "quality_pct": 91.7,
            "oee_pct": 76.8,
            "stations": {"S1": "OK", "M1": "RUN", "W1": "RUN", "B1": "OK", "Q1": "OK"}
        }
        with open(self.state_file, "w", encoding="utf-8") as f:
            json.dump(sample_state, f)

        with open(self.state_file, "r", encoding="utf-8") as f:
            loaded = json.load(f)

        required_keys = [
            "machine_state", "oee_pct", "availability_pct",
            "performance_pct", "quality_pct", "stations"
        ]
        for key in required_keys:
            self.assertIn(key, loaded)
        self.assertEqual(len(loaded["stations"]), 5)

    def test_oee_boundary_clamping(self):
        # Az OEE és részmutatók nem léphetik túl a 100%-ot, és nem lehetnek negatívak
        from src.state_machine import CellState, calculate_oee
        durations = {CellState.RUNNING.value: 10.0}
        # Extrém sok darabszám rövid idő alatt (túllépné a 100%-os teljesítményt)
        res = calculate_oee(durations, total_parts=500, scrap_parts=0, ideal_cycle_time=2.0)
        self.assertLessEqual(res["performance"], 100.0)
        self.assertGreaterEqual(res["oee"], 0.0)

if __name__ == "__main__":
    unittest.main()