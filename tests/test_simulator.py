import unittest
import json
from unittest.mock import MagicMock
import src.simulator as sim

class TestSimulator(unittest.TestCase):
    def setUp(self):
        # Alapállapot visszaállítása minden teszt előtt
        sim.state["running"] = False
        sim.state["machine_state"] = "Üresjárat"
        sim.state["sub_status"] = "READY (Várakozik)"
        sim.state["error_code"] = None
        sim.state["fault_locked"] = False
        sim.state["model"] = "Standard Alkatrész"
        sim.state["speed_pct"] = 100
        sim.state["total_parts"] = 0
        sim.state["scrap_parts"] = 0

    def send_cmd(self, payload_dict):
        msg = MagicMock()
        msg.payload = json.dumps(payload_dict).encode("utf-8")
        sim.on_message(None, None, msg)

    def test_start_and_stop(self):
        self.send_cmd({"action": "START"})
        self.assertTrue(sim.state["running"])
        self.assertEqual(sim.state["machine_state"], "Működik")

        self.send_cmd({"action": "STOP"})
        self.assertFalse(sim.state["running"])
        self.assertEqual(sim.state["machine_state"], "Üresjárat")

    def test_fault_lock_and_reset(self):
        self.send_cmd({"action": "START"})
        self.send_cmd({"action": "FAULT"})
        self.assertFalse(sim.state["running"])
        self.assertTrue(sim.state["fault_locked"])
        self.assertEqual(sim.state["error_code"], "E-402")
        self.assertEqual(sim.state["machine_state"], "Hiba")

        # Reteszelt állapotban a START parancsot el kell utasítani
        self.send_cmd({"action": "START"})
        self.assertFalse(sim.state["running"])
        self.assertTrue(sim.state["fault_locked"])

        # RESET feloldja a reteszelést és Üresjáratba állít
        self.send_cmd({"action": "RESET"})
        self.assertFalse(sim.state["fault_locked"])
        self.assertIsNone(sim.state["error_code"])
        self.assertEqual(sim.state["machine_state"], "Üresjárat")

        # RESET után már elindítható
        self.send_cmd({"action": "START"})
        self.assertTrue(sim.state["running"])

    def test_estop_lock(self):
        self.send_cmd({"action": "ESTOP"})
        self.assertTrue(sim.state["fault_locked"])
        self.assertEqual(sim.state["error_code"], "E-999")
        self.assertEqual(sim.state["machine_state"], "Hiba")

    def test_model_and_speed_change(self):
        self.send_cmd({"action": "SET_MODEL", "model": "Precíziós Tengely"})
        self.assertEqual(sim.state["model"], "Precíziós Tengely")
        self.assertEqual(sim.state["cycle_time_s"], 1.5)

        self.send_cmd({"action": "SET_SPEED", "speed": 150})
        self.assertEqual(sim.state["speed_pct"], 150)

if __name__ == "__main__":
    unittest.main()