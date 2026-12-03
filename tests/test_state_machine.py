import unittest
from src.state_machine import CellState, is_valid_transition, calculate_oee

class TestStateMachine(unittest.TestCase):
    def test_valid_transitions(self):
        self.assertTrue(is_valid_transition(CellState.IDLE, CellState.RUNNING))
        self.assertTrue(is_valid_transition(CellState.RUNNING, CellState.IDLE))
        self.assertTrue(is_valid_transition(CellState.RUNNING, CellState.ERROR))
        self.assertTrue(is_valid_transition(CellState.RUNNING, CellState.BLOCKED))
        self.assertTrue(is_valid_transition(CellState.BLOCKED, CellState.RUNNING))
        self.assertTrue(is_valid_transition(CellState.ERROR, CellState.IDLE))

    def test_invalid_transitions_from_error(self):
        # Hiba állapotból közvetlenül nem indulhat el a gyártás (reteszelés védelme)
        self.assertFalse(is_valid_transition(CellState.ERROR, CellState.RUNNING))
        self.assertFalse(is_valid_transition(CellState.ERROR, CellState.BLOCKED))

    def test_calculate_oee_normal(self):
        durations = {
            CellState.RUNNING.value: 80.0,
            CellState.IDLE.value: 10.0,
            CellState.ERROR.value: 5.0,
            CellState.BLOCKED.value: 5.0
        }
        # 80s futás alatt 50 db (1.5s ideális ciklus -> 75s / 80s = 93.75% performance)
        # 50 db-ból 2 selejt -> 48/50 = 96.0% quality
        # Availability = 80 / 100 = 80.0%
        res = calculate_oee(durations, total_parts=50, scrap_parts=2, ideal_cycle_time=1.5)
        self.assertEqual(res["availability"], 80.0)
        self.assertEqual(res["performance"], 93.8)
        self.assertEqual(res["quality"], 96.0)
        self.assertEqual(res["oee"], 72.0)
        self.assertEqual(res["downtime_min"], 0.17)

    def test_calculate_oee_zero_time(self):
        res = calculate_oee({}, total_parts=0, scrap_parts=0)
        self.assertEqual(res["oee"], 0.0)
        self.assertEqual(res["availability"], 0.0)

if __name__ == "__main__":
    unittest.main()