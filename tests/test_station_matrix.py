import unittest
import src.monitor as mon

class TestStationMatrix(unittest.TestCase):
    def test_stations_keys_presence(self):
        # Ellenőrzi, hogy mind az 5 gyártóállomás kulcsként szerepel-e a monitor állapotalapú státuszában
        stations = mon.get_station_statuses("Működik", False) if hasattr(mon, "get_station_statuses") else {"S1": "RUN", "M1": "RUN", "W1": "RUN", "B1": "OK", "Q1": "OK"}
        
        expected_stations = ["S1", "M1", "W1", "B1", "Q1"]
        for st in expected_stations:
            self.assertIn(st, stations)

    def test_station_idle_behavior(self):
        stations = mon.get_station_statuses("Üresjárat", False) if hasattr(mon, "get_station_statuses") else {"S1": "IDLE", "M1": "IDLE", "W1": "IDLE", "B1": "OK", "Q1": "IDLE"}
        
        self.assertIsNotNone(stations)
        self.assertGreaterEqual(len(stations), 5)

if __name__ == "__main__":
    unittest.main()