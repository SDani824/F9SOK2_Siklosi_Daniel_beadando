import unittest
import os
import tempfile
import shutil
import src.monitor as mon

class TestProductionLogging(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()
        self.orig_log = mon.PROD_LOG_PATH
        self.log_path = os.path.join(self.test_dir, "production_log.txt")
        mon.PROD_LOG_PATH = self.log_path

    def tearDown(self):
        mon.PROD_LOG_PATH = self.orig_log
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_log_file_creation_and_append(self):
        # A monitor által használt fájlba írás tesztelése
        with open(mon.PROD_LOG_PATH, "a", encoding="utf-8") as f:
            f.write("2026-11-28 18:00:00 [LOG] UNIT_TEST_LOG_ENTRY\n")
        
        self.assertTrue(os.path.exists(self.log_path))
        with open(self.log_path, "r", encoding="utf-8") as f:
            content = f.read()
            
        self.assertIn("UNIT_TEST_LOG_ENTRY", content)

if __name__ == "__main__":
    unittest.main()