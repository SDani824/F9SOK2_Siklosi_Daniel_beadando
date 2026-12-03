import unittest
import src.network_config as cfg

class TestNetworkConfig(unittest.TestCase):
    def test_config_values(self):
        self.assertEqual(cfg.BROKER_HOST, "localhost")
        self.assertEqual(cfg.BROKER_PORT, 1883)
        self.assertEqual(cfg.SAMPLING_INTERVAL_SEC, 1.0)
        self.assertEqual(cfg.TIMING_UNCERTAINTY_MS, 15.0)
        self.assertTrue(cfg.LOG_PATH.endswith("production_log.txt"))

if __name__ == "__main__":
    unittest.main()