"""Lees gestructureerde gegevens van enkele eigen V60-advertenties."""

import argparse
import csv
from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
from urllib.error import URLError
from urllib.parse import unquote, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.robotparser import RobotFileParser

HOST = "www.vandenheuvelautos.nl"
USER_AGENT = "VolvoMarktmonitor"
ROBOTS_URL = f"https://{HOST}/robots.txt"
KOLOMMEN = [
    "bron", "meetmoment_utc", "model", "uitvoering", "bouwjaar",
    "kilometerstand_km", "brandstof", "vraagprijs_eur", "bijzonderheden",
]


class GeenRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def haal_op(url):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with build_opener(GeenRedirect).open(request, timeout=15) as response:
        inhoud = response.read(2_000_001)
    if len(inhoud) > 2_000_000:
        raise ValueError("Pagina is groter dan 2 MB.")
    return inhoud.decode("utf-8-sig")


def geldige_url(url):
    try:
        delen = urlsplit(url)
        return (
            delen.scheme == "https"
            and delen.netloc == HOST
            and re.fullmatch(r"/occasions-kopen/[A-Za-z0-9][A-Za-z0-9-]*/?", delen.path) is not None
            and not delen.query
            and not delen.fragment
        )
    except ValueError:
        return False


def robots_staat_toe(robots_tekst, urls):
    if not re.search(r"(?im)^\s*user-agent\s*:\s*\S+", robots_tekst):
        raise ValueError("Geen herkenbare robots.txt-regels gevonden.")
    robots = RobotFileParser()
    robots.parse(robots_tekst.splitlines())
    for regel in robots_tekst.splitlines():
        regel = regel.split("#", 1)[0]
        naam, scheiding, waarde = regel.partition(":")
        if scheiding and naam.strip().lower() == "disallow":
            pad = unquote(waarde.strip())
            if "*" in pad or "$" in pad:
                raise ValueError("Een Disallow-regel kan niet veilig worden beoordeeld.")
            if pad and any(unquote(urlsplit(url).path).startswith(pad) for url in urls):
                return False
    return all(robots.can_fetch(USER_AGENT, url) for url in urls)


class JsonLdParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.leest_script = False
        self.stukken = []
        self.scripts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "script" and dict(attrs).get("type", "").lower() == "application/ld+json":
            self.leest_script = True
            self.stukken = []

    def handle_data(self, data):
        if self.leest_script:
            self.stukken.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "script" and self.leest_script:
            self.scripts.append("".join(self.stukken))
            self.leest_script = False


def objecten(waarde):
    if isinstance(waarde, list):
        for item in waarde:
            yield from objecten(item)
    elif isinstance(waarde, dict):
        yield waarde
        if "@graph" in waarde:
            yield from objecten(waarde["@graph"])


def tekst(waarde):
    if isinstance(waarde, dict):
        waarde = waarde.get("name", "")
    return str(waarde) if isinstance(waarde, (str, int, float)) else ""


def csv_veilig(waarde):
    waarde = tekst(waarde)
    if waarde.startswith(("\t", "\r", "\n")) or waarde.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + waarde
    return waarde


def lees_voertuig(html, url, meetmoment):
    parser = JsonLdParser()
    parser.feed(html)
    for script in parser.scripts:
        try:
            gegevens = json.loads(script)
        except (ValueError, RecursionError):
            continue
        for item in objecten(gegevens):
            types = item.get("@type", [])
            if isinstance(types, str):
                types = [types]
            if not isinstance(types, list) or not any(
                isinstance(t, str) and t.rsplit("/", 1)[-1] in ("Car", "Vehicle", "Product")
                for t in types
            ):
                continue
            naam = tekst(item.get("name"))
            merk = tekst(item.get("brand"))
            model = tekst(item.get("model"))
            identificatie = f"{merk} {model} {naam}"
            if not re.search(r"\bvolvo\b", identificatie, re.I) or not re.search(r"\bv60\b", identificatie, re.I):
                continue
            kilometerstand = item.get("mileageFromOdometer", {})
            if isinstance(kilometerstand, dict) and str(kilometerstand.get("unitCode", "")).upper() in ("KMT", "KM"):
                kilometerstand = kilometerstand.get("value", "")
            else:
                kilometerstand = ""
            aanbod = item.get("offers", {})
            if isinstance(aanbod, dict) and str(aanbod.get("priceCurrency", "")).upper() == "EUR":
                prijs = aanbod.get("price", "")
            else:
                prijs = ""
            bouwjaar = tekst(item.get("vehicleModelDate") or item.get("modelDate"))
            if not re.fullmatch(r"\d{4}", bouwjaar):
                bouwjaar = ""
            rij = [
                url, meetmoment, "Volvo V60", item.get("vehicleConfiguration", ""),
                bouwjaar, kilometerstand, item.get("fuelType", ""), prijs,
                item.get("description", ""),
            ]
            return [csv_veilig(waarde) for waarde in rij]
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description="Bewaar enkele eigen Volvo V60-advertenties als CSV.")
    parser.add_argument("--voorwaarden-gecontroleerd", action="store_true")
    parser.add_argument("--uitvoer", required=True, type=Path)
    parser.add_argument("urls", nargs="+", help="Maximaal vijf eigen advertentie-URL's")
    args = parser.parse_args(argv)
    if not args.voorwaarden_gecontroleerd:
        parser.error("Controleer eerst de gebruiksvoorwaarden en eventuele toestemming.")
    if len(args.urls) > 5 or len(set(args.urls)) != len(args.urls) or not all(geldige_url(url) for url in args.urls):
        parser.error("Geef maximaal vijf verschillende HTTPS-advertentie-URL's van de eigen website op.")
    if args.uitvoer.exists():
        parser.error("Het uitvoerbestand bestaat al; kies een nieuwe bestandsnaam.")

    try:
        robots_tekst = haal_op(ROBOTS_URL)
        toegestaan = robots_staat_toe(robots_tekst, args.urls)
    except (OSError, URLError, ValueError, UnicodeError) as fout:
        print(f"robots.txt niet controleerbaar; gestopt: {fout}", file=sys.stderr)
        return 1
    if not toegestaan:
        print("robots.txt staat ten minste één advertentie niet toe; gestopt.", file=sys.stderr)
        return 1

    rijen = []
    fouten = False
    for url in args.urls:
        try:
            html = haal_op(url)
            meetmoment = datetime.now(timezone.utc).isoformat(timespec="seconds")
            rij = lees_voertuig(html, url, meetmoment)
            if rij is None:
                raise ValueError("Geen herkenbare Volvo V60 in JSON-LD gevonden.")
            rijen.append(rij)
        except (OSError, URLError, ValueError, UnicodeError) as fout:
            print(f"{url}: {fout}", file=sys.stderr)
            fouten = True
    if rijen:
        try:
            args.uitvoer.parent.mkdir(parents=True, exist_ok=True)
            with args.uitvoer.open("x", encoding="utf-8", newline="") as bestand:
                schrijver = csv.writer(bestand)
                schrijver.writerow(KOLOMMEN)
                schrijver.writerows(rijen)
            print(f"{len(rijen)} advertentie(s) opgeslagen in {args.uitvoer}.")
        except OSError as fout:
            print(f"CSV niet opgeslagen: {fout}", file=sys.stderr)
            return 1
    else:
        print("Geen gegevens opgeslagen.", file=sys.stderr)
    return 1 if fouten or not rijen else 0


if __name__ == "__main__":
    sys.exit(main())
