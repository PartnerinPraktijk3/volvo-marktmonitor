"""Lokale prijsanalyse op basis van aangeleverde of fictieve gegevens."""

import argparse
import csv
import json
import math
import statistics
from datetime import datetime, timezone
from pathlib import Path


def validate_records(records):
    if not isinstance(records, list) or not records:
        raise ValueError("Een niet-lege lijst met records is vereist.")

    required = ("model", "uitvoering", "brandstof", "bouwjaar", "km",
                "prijs", "type", "bron", "fictief")
    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise ValueError(f"Record {index} moet een JSON-object zijn.")
        missing = [field for field in required if field not in record]
        if missing:
            raise ValueError(f"Record {index} mist verplichte velden: {', '.join(missing)}.")
        for field in ("model", "uitvoering", "brandstof", "bron"):
            if not isinstance(record[field], str) or not record[field].strip():
                raise ValueError(f"Record {index}: {field} moet een niet-lege tekst zijn.")
        if record["type"] not in ("markt", "eigen", "inkoop"):
            raise ValueError(f"Record {index}: type moet markt, eigen of inkoop zijn.")
        if not isinstance(record["fictief"], bool):
            raise ValueError(f"Record {index}: fictief moet true of false zijn.")
        for field in ("bouwjaar", "km"):
            if type(record[field]) is not int or record[field] < (1 if field == "bouwjaar" else 0):
                raise ValueError(f"Record {index}: {field} moet een geldig geheel getal zijn.")
        price = record["prijs"]
        if type(price) not in (int, float) or not math.isfinite(price) or price <= 0:
            raise ValueError(f"Record {index}: prijs moet een positief, eindig getal zijn.")

    if len({record["fictief"] for record in records}) != 1:
        raise ValueError("Meng geen fictieve en echte gegevens.")
    if not any(record["type"] in ("eigen", "inkoop") for record in records):
        raise ValueError("Geen eigen voorraad of inkooprecords.")


def analyse(records):
    validate_records(records)
    measured_at = datetime.now(timezone.utc).isoformat()
    result = []
    for record in records:
        if record["type"] not in ("eigen", "inkoop"):
            continue
        peers = [
            other["prijs"]
            for other in records
            if other["type"] == "markt"
            and all(record[key] == other[key] for key in ("model", "uitvoering", "brandstof"))
            and abs(record["bouwjaar"] - other["bouwjaar"]) <= 1
            and abs(record["km"] - other["km"]) <= 20000
        ]
        median = statistics.median(peers) if len(peers) >= 3 else None
        difference = round((record["prijs"] / median - 1) * 100, 2) if median is not None else None
        if difference is None:
            signal = "Onvoldoende vergelijkingen"
        elif difference <= -5:
            signal = "Onder marktprijs: nader onderzoeken"
        elif difference >= 5:
            signal = "Boven marktprijs: nader onderzoeken"
        else:
            signal = "Binnen 5% van marktmediaan"
        result.append(dict(
            record, vergelijkingen=len(peers), marktmediaan=median,
            verschil_pct=difference, signaal=signal, meetmoment_utc=measured_at,
        ))
    return result


def demo():
    rows = []
    for model, base in (("V60", 28000), ("XC40", 30000), ("XC60", 39000)):
        for i, (kind, offset) in enumerate(
            (("markt", -500), ("markt", 0), ("markt", 500), ("eigen", 1500), ("inkoop", -3000))
        ):
            rows.append(dict(
                model=model, uitvoering="T6 Recharge", brandstof="plug-in hybride",
                bouwjaar=2022, km=80000 + i * 1000, prijs=base + offset,
                type=kind, bron=f"https://example.invalid/{model}/{i}", fictief=True,
            ))
    return rows


def write_report(results, output_path):
    fields = list(dict.fromkeys(key for record in results for key in record))
    with output_path.open("w", encoding="utf-8-sig", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields, delimiter=";")
        writer.writeheader()
        writer.writerows(results)


def main():
    parser = argparse.ArgumentParser(description="Analyseer lokale occasiongegevens.")
    parser.add_argument("--input", type=Path, help="Lokaal JSON-bestand; zonder invoer worden fictieve gegevens gebruikt.")
    parser.add_argument("--output", type=Path, default=Path("marktmonitor.csv"), help="CSV-rapport (standaard: marktmonitor.csv).")
    args = parser.parse_args()

    if args.input and args.input.resolve() == args.output.resolve():
        parser.error("Invoer en uitvoer mogen niet hetzelfde bestand zijn.")
    try:
        records = json.loads(args.input.read_text(encoding="utf-8")) if args.input else demo()
        results = analyse(records)
        write_report(results, args.output)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    print("FICTIEVE TESTDATA" if records[0]["fictief"] else "Aangeleverde gegevens, niet onafhankelijk geverifieerd")
    for record in results:
        print(record["model"], record["type"], record["verschil_pct"], record["signaal"])
    print(f"Rapport geschreven naar {args.output}")


if __name__ == "__main__":
    main()
