import unittest
import json
from unittest.mock import MagicMock
import src.simulator as sim

class TestFaultInjectionAndInterlocks(unittest.TestCase):
    def setUp(self):
        sim.state["running"] = False
        sim.state["machine_state"] = "Üresjárat"
        sim.state["error_code"] = None
        sim.state["fault_locked"] = False
        sim.state["speed_pct"] = 100

    def send_cmd(self, payload_dict):
        msg = MagicMock()
        msg.payload = json.dumps(payload_dict).encode("utf-8")
        sim.on_message(None, None, msg)

    def test_estop_overrides_any_running_state(self):
        # Működés közbeni vészleállítás (ESTOP) azonnal leállítja a cellát és E-999 kódot ad
        self.send_cmd({"action": "START"})
        self.assertTrue(sim.state["running"])

        self.send_cmd({"action": "ESTOP"})
        self.assertFalse(sim.state["running"])
        self.assertEqual(sim.state["machine_state"], "Hiba")
        self.assertEqual(sim.state["error_code"], "E-999")
        self.assertTrue(sim.state["fault_locked"])

    def test_malformed_json_command_resilience(self):
        # Hibás (nem JSON) MQTT parancs nem döntheti be a szimulátort
        msg = MagicMock()
        msg.payload = b"{hibas_json_formatum"
        try:
            sim.on_message(None, None, msg)
        except Exception as e:
            self.fail(f"A szimulátor kivételt dobott hibás JSON esetén: {e}")

if __name__ == "__main__":
    unittest.main()