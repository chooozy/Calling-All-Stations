import unittest
import tempfile
from pathlib import Path
import os
from station import (
    Station,
    Simulation,
    read_file_contents,
    parse_connections,
    parse_stations,
    validate_file_path
)
import project1

class TestStation(unittest.TestCase):
    def test_station_init(self):
        """Tests station initializes with correct attributes"""
        station = Station(1)
        self.assertEqual(station.station_id, 1)
        self.assertEqual(station.name, "Device 1")
        self.assertEqual(station.range_km, 100)
        self.assertEqual(station.connections, set())
        self.assertEqual(station.transmit_rules, {})
        self.assertEqual(station.known_alerts, set())
        self.assertEqual(station.canceled_alerts, set())

    def test_add_connection(self):
        station = Station(1)
        station.add_connection(3)
        station.add_connection(4)
        self.assertEqual(station.connections, {3,4})

        #testing for duplicate connection
        station.add_connection(3)
        self.assertEqual(station.connections, {3,4})

    def test_add_alert(self):
        station = Station(1)
        station.add_alert("Fire")
        self.assertIn("Fire", station.known_alerts)

        #testing for duplicate alerts
        station.add_alert("Fire")
        self.assertEqual(len(station.known_alerts), 1)

    def test_cancel_alert(self):
        station = Station(1)
        station.cancel_alert("Fire")
        self.assertIn("Fire", station.canceled_alerts)
        self.assertIn("Fire", station.known_alerts)

        # test trying to cancel when already triggered
        station.add_alert("Flood")
        station.cancel_alert("Flood")
        self.assertIn("Flood", station.canceled_alerts)
        self.assertIn("Flood", station.known_alerts)

    def test_station_repr(self):
        station = Station(5)
        station.add_connection(3)
        station.add_connection(1)
        station.add_connection(2)
        self.assertEqual(repr(station), "<Station 5, connects: [1, 2, 3]>")

class TestReadingFiles(unittest.TestCase):

    def test_read_norm_file(self):
        with tempfile.NamedTemporaryFile(mode = 'w', delete = False, suffix='.txt') as f:
            f.write("LENGTH 1000\n")
            f.write("DEVICE 1\n")
            f.write("DEVICE 2\n")
            temp_path = f.name
        try:
            result = read_file_contents(Path(temp_path))
            self.assertEqual(result, ["LENGTH 1000", "DEVICE 1", "DEVICE 2"])
        finally:
            os.unlink(temp_path)

    def test_read_file_with_blank_lines(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("LENGTH 1000\n")
            f.write("\n")
            f.write("DEVICE 1\n")
            f.write("   \n")
            f.write("DEVICE 2\n")
            temp_path = f.name

        try:
            result = read_file_contents(Path(temp_path))
            self.assertEqual(result, ["LENGTH 1000", "DEVICE 1", "DEVICE 2"])
        finally:
            os.unlink(temp_path)

    def test_read_file_with_comments(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("LENGTH 1000\n")
            f.write("# This is a comment\n")
            f.write("DEVICE 1\n")
            f.write("# Another comment\n")
            f.write("DEVICE 2\n")
            temp_path = f.name

        try:
            result = read_file_contents(Path(temp_path))
            self.assertEqual(result, ["LENGTH 1000", "DEVICE 1", "DEVICE 2"])
        finally:
            os.unlink(temp_path)

    def test_read_file_with_whitespace(self):
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.txt') as f:
            f.write("  LENGTH 1000  \n")
            f.write("   DEVICE 1\n")
            f.write("DEVICE 2   \n")
            temp_path = f.name

        try:
            result = read_file_contents(Path(temp_path))
            self.assertEqual(result, ["LENGTH 1000", "DEVICE 1", "DEVICE 2"])
        finally:
            os.unlink(temp_path)

class TestParseStations(unittest.TestCase):
    def test_parse_basic_stations(self):
        lines = [
            "LENGTH 5000",
            "DEVICE 1",
            "DEVICE 2",
            "DEVICE 3",
            "PROPAGATE 1 2 100"
        ]
        stations, num_stations, total_length = parse_stations(lines)

        self.assertEqual(total_length, 5000)
        self.assertEqual(num_stations, 3)
        self.assertEqual(len(stations), 3)
        self.assertIn(1, stations)
        self.assertIn(2, stations)
        self.assertIn(3, stations)
        self.assertIsInstance(stations[1], Station)

    def test_parse_no_length_raises_error(self):
        lines = ["DEVICE 1", "DEVICE 2"]
        with self.assertRaises(ValueError) as context:
            parse_stations(lines)
        self.assertIn("LENGTH", str(context.exception))

    def test_parse_stations_stops_at_non_device(self):
        lines = [
            "LENGTH 3000",
            "DEVICE 1",
            "DEVICE 2",
            "PROPAGATE 1 2 100",
            "DEVICE 3"
        ]
        stations, num_stations, total_length = parse_stations(lines)

        self.assertEqual(num_stations, 2)
        self.assertEqual(len(stations), 2)

    def test_parse_single_station(self):
        lines = ["LENGTH 1000", "DEVICE 99"]
        stations, num_stations, total_length = parse_stations(lines)

        self.assertEqual(num_stations, 1)
        self.assertEqual(len(stations), 1)
        self.assertEqual(stations[99].station_id, 99)

class TestParseConnections(unittest.TestCase):

    def test_parse_basic_connections(self):
        lines = [
            "LENGTH 5000",
            "DEVICE 1",
            "DEVICE 2",
            "PROPAGATE 1 2 100",
            "PROPAGATE 2 1 200",
            "ALERT 1 Fire 0"
        ]
        stations, _, _ = parse_stations(lines)
        result_index = parse_connections(lines, stations, 3)

        self.assertEqual(result_index, 5)
        self.assertIn(2, stations[1].connections)
        self.assertEqual(stations[1].transmit_rules[2], 100)
        self.assertIn(1, stations[2].connections)
        self.assertEqual(stations[2].transmit_rules[1], 200)

    def test_parse_connections_invalid_station_id(self):
        lines = [
            "LENGTH 5000",
            "DEVICE 1",
            "DEVICE 2",
            "PROPAGATE 1 99 100",
            "ALERT 1 Fire 0"
        ]
        stations, _, _ = parse_stations(lines)
        result_index = parse_connections(lines, stations, 3)

        self.assertNotIn(99, stations[1].connections)
        self.assertEqual(result_index, 4)

    def test_parse_connections_returns_correct_index(self):
        lines = [
            "LENGTH 5000",
            "DEVICE 1",
            "DEVICE 2",
            "PROPAGATE 1 2 100",
            "ALERT 1 Fire 0"
        ]
        stations, _, _ = parse_stations(lines)
        result_index = parse_connections(lines, stations, 3)

        self.assertEqual(result_index, 4)
        self.assertEqual(lines[result_index], "ALERT 1 Fire 0")

    def test_parse_connections_at_end_of_file(self):
        lines = [
            "LENGTH 5000",
            "DEVICE 1",
            "DEVICE 2",
            "PROPAGATE 1 2 100",
            "PROPAGATE 2 1 200"
        ]
        stations, _, _ = parse_stations(lines)
        result_index = parse_connections(lines, stations, 3)

        self.assertEqual(result_index, 5)

class TestSimulation(unittest.TestCase):

    def test_simulation_initialization(self):
        stations = {
            1: Station(1),
            2: Station(2)
        }
        stations[1].add_connection(2)
        stations[1].transmit_rules[2] = 100

        lines = ["ALERT 1 Fire 0", "CANCEL 1 Fire 500"]
        sim = Simulation(stations, lines, 0, 1000)

        self.assertEqual(sim.simulation_ending_time, 1000)
        self.assertEqual(len(sim.event_queue), 2)

    def test_simulation_ignores_empty_lines(self):
        stations = {1: Station(1)}
        lines = ["", "  ", "ALERT 1 Fire 0"]
        sim = Simulation(stations, lines, 0, 1000)

        self.assertEqual(len(sim.event_queue), 1)

    def test_simulation_ignores_invalid_station_ids(self):
        stations = {1: Station(1)}
        lines = ["ALERT 99 Fire 0", "ALERT 1 Water 100"]
        sim = Simulation(stations, lines, 0, 1000)

        self.assertEqual(len(sim.event_queue), 1)

    def test_schedule_event(self):
        stations = {1: Station(1)}
        sim = Simulation(stations, [], 0, 1000)

        sim.schedule_event(100, "RECEIVE_ALERT", 1, "Fire", None)
        sim.schedule_event(50, "RECEIVE_ALERT", 1, "Water", None)

        self.assertEqual(len(sim.event_queue), 2)
        self.assertEqual(sim.event_queue[0][0], 50)

    def test_transmit_skips_events_after_simulation_end(self):
        stations = {
            1: Station(1),
            2: Station(2)
        }
        stations[1].add_connection(2)
        stations[1].transmit_rules[2] = 100

        sim = Simulation(stations, [], 0, 1000)
        sim.transmit(stations[1], "Fire", 950, "RECEIVE_ALERT")

        self.assertEqual(len(sim.event_queue), 0)

    def test_process_next_event_empty_queue(self):
        stations = {1: Station(1)}
        sim = Simulation(stations, [], 0, 1000)
        result = sim.process_next_event()
        self.assertFalse(result)

    def test_process_next_event_after_simulation_end(self):
        stations = {1: Station(1)}
        sim = Simulation(stations, [], 0, 1000)
        sim.schedule_event(1500, "RECEIVE_ALERT", 1, "Fire", None)
        result = sim.process_next_event()
        self.assertFalse(result)

class TestValidateFilePath(unittest.TestCase):

    def test_file_exists(self):
        path = Path("test_file_exists.txt")
        path.write_text("test content")
        try:
            result = validate_file_path(str(path))
            self.assertEqual(result, path)
        finally:
            path.unlink()

    def test_file_does_not_exist(self):
        path = Path("file_should_not_exist.txt")
        with self.assertRaises(FileNotFoundError):
            validate_file_path(str(path))

if __name__ == "__main__":
    unittest.main()
