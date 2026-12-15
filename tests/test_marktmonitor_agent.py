import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from src.marktmonitor_agent import analyse, demo


ROOT = Path(__file__).resolve().parents[1]


class MarktmonitorAgentTests(unittest.TestCase):
    def test_demo_compares_each_car_with_its_own_market(self):
        results = analyse(demo())
        self.assertEqual(len(results), 6)
        self.assertEqual(results[0]["vergelijkingen"], 3)
        self.assertEqual(results[0]["marktmediaan"], 28000)
        self.assertEqual(results[0]["verschil_pct"], 5.36)
        self.assertEqual(results[0]["signaal"], "Boven marktprijs: nader onderzoeken")
        self.assertEqual(results[1]["signaal"], "Onder marktprijs: nader onderzoeken")
        self.assertEqual(len({result["meetmoment_utc"] for result in results}), 1)

    def test_matching_boundaries_and_insufficient_comparisons(self):
        records = demo()[:5]
        records[0].update(bouwjaar=2021, km=103000)
        records[1].update(bouwjaar=2020)
        records[2].update(km=103001)
        result = analyse(records)[0]
        self.assertEqual(result["vergelijkingen"], 1)
        self.assertIsNone(result["marktmediaan"])
        self.assertIsNone(result["verschil_pct"])
        self.assertEqual(result["signaal"], "Onvoldoende vergelijkingen")

    def test_exact_five_percent_and_matching_fields(self):
        records = demo()[:5]
        for record in records[:3]:
            record["prijs"] = 20000
        records[3]["prijs"] = 21000
        records[4]["prijs"] = 19000
        results = analyse(records)
        self.assertEqual(results[0]["signaal"], "Boven marktprijs: nader onderzoeken")
        self.assertEqual(results[1]["signaal"], "Onder marktprijs: nader onderzoeken")
        records[3]["prijs"] = 20000
        self.assertEqual(analyse(records)[0]["signaal"], "Binnen 5% van marktmediaan")
        records[0]["uitvoering"] = "andere uitvoering"
        self.assertEqual(analyse(records)[0]["vergelijkingen"], 2)

    def test_invalid_records_are_rejected(self):
        for field, value in (("fictief", "false"), ("prijs", 0), ("prijs", float("nan")),
                             ("km", True), ("type", "anders")):
            with self.subTest(field=field, value=value):
                records = demo()
                records[0][field] = value
                with self.assertRaises(ValueError):
                    analyse(records)
        records = demo()
        records[0]["fictief"] = False
        with self.assertRaisesRegex(ValueError, "Meng geen"):
            analyse(records)
        with self.assertRaisesRegex(ValueError, "Geen eigen"):
            analyse([demo()[0]])

    def test_cli_writes_local_report_and_rejects_same_input_and_output(self):
        with tempfile.TemporaryDirectory() as directory:
            input_path = Path(directory) / "records.json"
            output_path = Path(directory) / "report.csv"
            input_path.write_text(json.dumps(demo()), encoding="utf-8")
            command = [sys.executable, str(ROOT / "src/marktmonitor_agent.py")]
            process = subprocess.run(
                command + ["--input", str(input_path), "--output", str(output_path)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("FICTIEVE TESTDATA", process.stdout)
            with output_path.open(encoding="utf-8-sig", newline="") as output:
                rows = list(csv.DictReader(output, delimiter=";"))
            self.assertEqual(len(rows), 6)
            self.assertEqual(rows[0]["marktmediaan"], "28000")
            process = subprocess.run(
                command + ["--input", str(input_path), "--output", str(input_path)],
                capture_output=True, text=True,
            )
            self.assertNotEqual(process.returncode, 0)
            self.assertEqual(json.loads(input_path.read_text(encoding="utf-8")), demo())


if __name__ == "__main__":
    unittest.main()
