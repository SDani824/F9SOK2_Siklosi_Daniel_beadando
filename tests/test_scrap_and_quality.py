import unittest
from src.state_machine import CellState, calculate_oee

class TestScrapAndQuality(unittest.TestCase):
    def test_all_scrap_gives_zero_quality_and_oee(self):
        # Ha minden legyártott darab selejt, a Minőség és az OEE is 0.0% kell legyen
        durations = {CellState.RUNNING.value: 60.0}
        res = calculate_oee(durations, total_parts=20, scrap_parts=20, ideal_cycle_time=2.0)
        self.assertEqual(res["quality"], 0.0)
        self.assertEqual(res["oee"], 0.0)

    def test_normal_scrap_ratio_quality_calculation(self):
        # Normális selejtarány esetén (pl. 10 darabból 1 selejt -> 90% minőség)
        durations = {CellState.RUNNING.value: 60.0}
        res = calculate_oee(durations, total_parts=10, scrap_parts=1, ideal_cycle_time=2.0)
        self.assertEqual(res["quality"], 90.0)

if __name__ == "__main__":
    unittest.main()