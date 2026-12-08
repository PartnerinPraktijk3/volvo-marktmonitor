import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

import marktmonitor


URL = "https://www.vandenheuvelautos.nl/occasions-kopen/test/"
ROBOTSTEKST = "User-agent: *\nDisallow: /prive/\n"


def advertentie(**wijzigingen):
    auto = {
        "@type": "Car",
        "name": "Volvo V60",
        "vehicleConfiguration": "Testuitvoering",
        "vehicleModelDate": "2021",
        "mileageFromOdometer": {"value": 50000, "unitCode": "KMT"},
        "fuelType": "Benzine",
        "offers": {"price": 25000, "priceCurrency": "EUR"},
        "description": "Testoptie",
    }
    auto.update(wijzigingen)
    return '<script type="application/ld+json">' + json.dumps({"@graph": [auto]}) + "</script>"


class MarktmonitorTest(unittest.TestCase):
    def test_leest_alle_velden(self):
        rij = marktmonitor.lees_voertuig(advertentie(), URL, "meetmoment")
        self.assertEqual(rij, [
            URL, "meetmoment", "Volvo V60", "Testuitvoering", "2021",
            "50000", "Benzine", "25000", "Testoptie",
        ])

    def test_onbekende_waarden_niet_raden(self):
        html = advertentie(
            vehicleModelDate="2021-01-01",
            mileageFromOdometer={"value": 100, "unitCode": "SMI"},
            offers={"price": 100, "priceCurrency": "USD"},
            description="=1+1",
        )
        rij = marktmonitor.lees_voertuig(html, URL, "meetmoment")
        self.assertEqual((rij[4], rij[5], rij[7], rij[8]), ("", "", "", "'=1+1"))

    def test_andere_auto_of_ongeldige_json_wordt_niet_opgeslagen(self):
        self.assertIsNone(marktmonitor.lees_voertuig(advertentie(name="Volvo XC60"), URL, "tijd"))
        self.assertIsNone(marktmonitor.lees_voertuig('<script type="application/ld+json">{</script>', URL, "tijd"))

    def test_url_beperkt_tot_eigen_advertenties(self):
        self.assertTrue(marktmonitor.geldige_url(URL))
        for url in [
            "http://www.vandenheuvelautos.nl/occasions-kopen/test/",
            "https://www.vandenheuvelautos.nl.evil.example/occasions-kopen/test/",
            "https://www.vandenheuvelautos.nl/occasions-kopen/../privacy/",
            "https://www.vandenheuvelautos.nl/occasions-kopen/test/?x=1",
        ]:
            with self.subTest(url=url):
                self.assertFalse(marktmonitor.geldige_url(url))

    def test_csv_na_robots_controle(self):
        with tempfile.TemporaryDirectory() as mapnaam:
            pad = Path(mapnaam) / "data" / "meting.csv"
            with patch.object(marktmonitor, "haal_op", side_effect=[ROBOTSTEKST, advertentie()]) as ophalen:
                status = marktmonitor.main(["--voorwaarden-gecontroleerd", "--uitvoer", str(pad), URL])
            self.assertEqual(status, 0)
            self.assertEqual([call.args[0] for call in ophalen.call_args_list], [marktmonitor.ROBOTS_URL, URL])
            with pad.open(encoding="utf-8", newline="") as bestand:
                rijen = list(csv.DictReader(bestand))
            self.assertEqual(len(rijen), 1)
            self.assertEqual(rijen[0]["bron"], URL)
            self.assertEqual(rijen[0]["vraagprijs_eur"], "25000")
            self.assertTrue(rijen[0]["meetmoment_utc"].endswith("+00:00"))

    def test_stopt_zonder_betrouwbare_robots_of_bij_verbod(self):
        for robots in [URLError("geen toegang"), "<html>niet gevonden</html>", "User-agent: *\nDisallow: /\n"]:
            with self.subTest(robots=robots), tempfile.TemporaryDirectory() as mapnaam:
                pad = Path(mapnaam) / "meting.csv"
                with patch.object(marktmonitor, "haal_op", side_effect=[robots]) as ophalen:
                    self.assertEqual(marktmonitor.main(["--voorwaarden-gecontroleerd", "--uitvoer", str(pad), URL]), 1)
                self.assertEqual(ophalen.call_count, 1)
                self.assertFalse(pad.exists())

    def test_zonder_bevestiging_geen_verzoek(self):
        with patch.object(marktmonitor, "haal_op") as ophalen, self.assertRaises(SystemExit):
            marktmonitor.main(["--uitvoer", "meting.csv", URL])
        ophalen.assert_not_called()

    def test_robots_bij_twijfel_voorzichtig(self):
        robots = "User-agent: *\nAllow: /\nDisallow: /occasions-kopen/\n"
        self.assertFalse(marktmonitor.robots_staat_toe(robots, [URL]))
        with self.assertRaises(ValueError):
            marktmonitor.robots_staat_toe("User-agent: *\nDisallow: /*test\n", [URL])

    def test_een_mislukte_advertentie_levert_foutstatus(self):
        tweede_url = "https://www.vandenheuvelautos.nl/occasions-kopen/tweede/"
        with tempfile.TemporaryDirectory() as mapnaam:
            pad = Path(mapnaam) / "meting.csv"
            with patch.object(marktmonitor, "haal_op", side_effect=[ROBOTSTEKST, advertentie(), URLError("geen toegang")]):
                status = marktmonitor.main(["--voorwaarden-gecontroleerd", "--uitvoer", str(pad), URL, tweede_url])
            self.assertEqual(status, 1)
            with pad.open(encoding="utf-8", newline="") as bestand:
                self.assertEqual(len(list(csv.DictReader(bestand))), 1)

    def test_bestaand_bestand_blijft_ongewijzigd(self):
        with tempfile.TemporaryDirectory() as mapnaam:
            pad = Path(mapnaam) / "meting.csv"
            pad.write_text("bestaand", encoding="utf-8")
            with patch.object(marktmonitor, "haal_op") as ophalen, self.assertRaises(SystemExit):
                marktmonitor.main(["--voorwaarden-gecontroleerd", "--uitvoer", str(pad), URL])
            ophalen.assert_not_called()
            self.assertEqual(pad.read_text(encoding="utf-8"), "bestaand")


if __name__ == "__main__":
    unittest.main()
