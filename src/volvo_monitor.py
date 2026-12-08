import argparse
import csv
import json
from datetime import datetime, timezone
from pathlib import Path


CSV_COLUMNS = [
    "bron_url",
    "meetmoment_utc",
    "model",
    "uitvoering",
    "bouwjaar",
    "kilometerstand",
    "brandstof",
    "vraagprijs_eur",
    "bijzonderheden",
]

INPUT_FIELDS = [
    "bron_url",
    "model",
    "uitvoering",
    "bouwjaar",
    "kilometerstand",
    "brandstof",
    "vraagprijs",
    "bijzonderheden",
]


def load_listings(input_path: Path) -> list[dict]:
    with input_path.open(encoding="utf-8") as sample_file:
        listings = json.load(sample_file)

    if not isinstance(listings, list):
        raise ValueError("Het JSON-bestand moet een lijst met auto's bevatten.")

    for index, listing in enumerate(listings, start=1):
        if not isinstance(listing, dict):
            raise ValueError(f"Record {index} moet een JSON-object zijn.")
        missing_fields = [field for field in INPUT_FIELDS if field not in listing]
        if missing_fields:
            missing = ", ".join(missing_fields)
            raise ValueError(f"Record {index} mist verplichte velden: {missing}.")

    return listings


def write_measurements(
    listings: list[dict], output_path: Path, measured_at: datetime | None = None
) -> None:
    timestamp = measured_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        raise ValueError("Het meetmoment moet een tijdzone bevatten.")
    timestamp_text = timestamp.astimezone(timezone.utc).isoformat(timespec="seconds")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for listing in listings:
            writer.writerow(
                {
                    "bron_url": listing["bron_url"],
                    "meetmoment_utc": timestamp_text,
                    "model": listing["model"],
                    "uitvoering": listing["uitvoering"],
                    "bouwjaar": listing["bouwjaar"],
                    "kilometerstand": listing["kilometerstand"],
                    "brandstof": listing["brandstof"],
                    "vraagprijs_eur": listing["vraagprijs"],
                    "bijzonderheden": listing["bijzonderheden"],
                }
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Zet V60-testrecords om naar een CSV-meetbestand."
    )
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sample_v60.json"),
        help="JSON-bestand met records (standaard: data/sample_v60.json)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("data/sample_measurements.csv"),
        help="CSV-uitvoer (standaard: data/sample_measurements.csv)",
    )
    args = parser.parse_args()

    listings = load_listings(args.input)
    write_measurements(listings, args.output)
    print(f"{len(listings)} testrecords geschreven naar {args.output}")


if __name__ == "__main__":
    main()
