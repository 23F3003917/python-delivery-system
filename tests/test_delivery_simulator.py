import json
import unittest
from pathlib import Path

from delivery_simulator import (
    build_ascii_route_map,
    simulate_deliveries,
    write_csv_top_performer,
)


ROOT = Path(__file__).resolve().parents[1]


class DeliverySimulatorTests(unittest.TestCase):
    def load_json(self, path):
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def test_base_case_delivers_every_package(self):
        data = self.load_json(ROOT / "base_case.json")
        report = simulate_deliveries(data)

        self.assertEqual(report["summary"]["total_packages"], 5)
        self.assertEqual(report["summary"]["total_delivered"], 5)
        self.assertIn(report["best_agent"], {"A1", "A2", "A3"})

    def test_dictionary_test_case_format_is_supported(self):
        data = self.load_json(ROOT / "Python Assignment(Delivery System Test Cases)" / "test_case_1.json")
        report = simulate_deliveries(data, random_delays=True, dynamic_agent_after=2)

        self.assertEqual(report["summary"]["total_packages"], 12)
        self.assertEqual(report["summary"]["total_delivered"], 12)
        self.assertTrue(report["summary"]["random_delays_enabled"])
        self.assertTrue(report["summary"]["dynamic_agent_joining_enabled"])
        self.assertIn("A_NEW", report)

    def test_ascii_map_contains_warehouse_and_package_markers(self):
        data = self.load_json(ROOT / "base_case.json")
        report = simulate_deliveries(data)
        ascii_map = build_ascii_route_map(data, report)

        self.assertIn("W", ascii_map)
        self.assertIn("P", ascii_map)
        self.assertIn("A1", ascii_map)

    def test_csv_export_writes_top_performer(self):
        data = self.load_json(ROOT / "base_case.json")
        report = simulate_deliveries(data, random_delays=True)
        csv_path = ROOT / "top_performer_test.csv"
        try:
            write_csv_top_performer(report, csv_path)
            csv_text = csv_path.read_text(encoding="utf-8")
            self.assertIn("agent_id", csv_text)
            self.assertIn(report["best_agent"], csv_text)
        finally:
            if csv_path.exists():
                csv_path.unlink()


if __name__ == "__main__":
    unittest.main()

