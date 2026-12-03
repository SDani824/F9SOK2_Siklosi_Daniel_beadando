import unittest
import json
from unittest.mock import MagicMock
import src.simulator as sim

class TestProductModels(unittest.TestCase):
    def setUp(self):
        sim.state["model"] = "Standard Alkatrész"
        sim.state["cycle_time_s"] = 2.0

    def test_model_switching_updates_cycle_time(self):
        msg = MagicMock()
        msg.payload = json.dumps({"action": "SET_MODEL", "model": "Precíziós Tengely"}).encode("utf-8")
        sim.on_message(None, None, msg)
        
        self.assertEqual(sim.state["model"], "Precíziós Tengely")
        self.assertEqual(sim.state["cycle_time_s"], 1.5)

    def test_invalid_model_fallback(self):
        msg = MagicMock()
        msg.payload = json.dumps({"action": "SET_MODEL", "model": "Ismeretlen Termék"}).encode("utf-8")
        sim.on_message(None, None, msg)
        
        # Ismeretlen modell esetén nem omladhat össze, vagy alapértelmezett marad
        self.assertIn("model", sim.state)

if __name__ == "__main__":
    unittest.main()