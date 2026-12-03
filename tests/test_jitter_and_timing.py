import unittest
import src.network_config as cfg

class TestJitterAndTiming(unittest.TestCase):
    def test_jitter_bounds_within_sampling_interval(self):
        # A mérési bizonytalanság (ms) nem lehet nagyobb, mint a mintavételi idő 10%-a
        uncertainty_sec = cfg.TIMING_UNCERTAINTY_MS / 1000.0
        self.assertLess(uncertainty_sec, cfg.SAMPLING_INTERVAL_SEC * 0.1)

    def test_network_config_host_and_port(self):
        # Ellenőrzi, hogy a hálózati konfigurációban be van-e állítva a bróker host és port
        self.assertEqual(cfg.BROKER_HOST, "localhost")
        self.assertEqual(cfg.BROKER_PORT, 1883)

if __name__ == "__main__":
    unittest.main()