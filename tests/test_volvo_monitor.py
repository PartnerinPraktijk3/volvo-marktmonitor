import csv
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from src.volvo_monitor import CSV_COLUMNS, load_listings, write_measurements


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]


class VolvoMonitorTests(unittest.TestCase):
    def test_sample_records_are_written_with_measurement_timestamp(self):
        listings = load_listings(REPOSITORY_ROOT / "data/sample_v60.json")
        measured_at = datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc)

        with tempfile.TemporaryDirectory() as temporary_directory:
            output_path = Path(temporary_directory) / "nested/measurements.csv"
            write_measurements(listings, output_path, measured_at)

            with output_path.open(encoding="utf-8", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                rows = list(reader)

        self.assertEqual(reader.fieldnames, CSV_COLUMNS)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["meetmoment_utc"], "2026-12-08T11:00:00+00:00")
        self.assertEqual(rows[0]["model"], "Volvo V60")
        self.assertEqual(rows[0]["vraagprijs_eur"], "999999")
        self.assertIn("FICTIEF TESTRECORD", rows[0]["bijzonderheden"])

    def test_missing_required_input_field_is_reported(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            input_path = Path(temporary_directory) / "incomplete.json"
            input_path.write_text('[{"model": "Volvo V60"}]', encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "mist verplichte velden"):
                load_listings(input_path)

    def test_naive_timestamp_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            with self.assertRaisesRegex(ValueError, "tijdzone"):
                write_measurements(
                    [],
                    Path(temporary_directory) / "measurements.csv",
                    datetime(2026, 12, 8, 11, 0),
                )


if __name__ == "__main__":
    unittest.main()
