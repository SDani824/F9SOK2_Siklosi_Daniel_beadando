import unittest
import json
from unittest.mock import MagicMock
import src.simulator as sim

class TestSpeedControlFactor(unittest.TestCase):
    def setUp(self):
        sim.state["speed_pct"] = 100
        sim.state["cycle_time_s"] = 2.0

    def test_speed_scaling_calculation(self):
        msg = MagicMock()
        msg.payload = json.dumps({"action": "SET_SPEED", "speed": 200}).encode("utf-8")
        sim.on_message(None, None, msg)
        
        self.assertEqual(sim.state["speed_pct"], 200)
        
        # 200%-os sebesség esetén a tényleges ciklusidő a felére csökken
        base_cycle = 2.0
        effective_cycle = base_cycle * (100.0 / sim.state["speed_pct"])
        self.assertAlmostEqual(effective_cycle, 1.0)

    def test_minimum_speed_limit(self):
        msg = MagicMock()
        msg.payload = json.dumps({"action": "SET_SPEED", "speed": 10}).encode("utf-8")
        sim.on_message(None, None, msg)
        
        self.assertEqual(sim.state["speed_pct"], 10)

if __name__ == "__main__":
    unittest.main()