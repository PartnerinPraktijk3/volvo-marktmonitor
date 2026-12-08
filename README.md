# Volvo Marktmonitor - eerste pilot

Dit kleine prototype demonstreert hoe V60-records naar een CSV-meetbestand gaan.
Het leest uitsluitend een lokaal JSON-bestand; het haalt nog niets van een website
op en doet geen prijsvergelijking of inkoopadvies.

## Online testdemo

De statische browserdemo staat in `index.html` en gebruikt hetzelfde fictieve
JSON-testbestand. Na het inschakelen van GitHub Pages is de demo beschikbaar op
`https://partnerinpraktijk3.github.io/volvo-marktmonitor/`. De knop downloadt een
CSV vanuit de browser. De Python-versie hieronder blijft een apart programma en
wordt niet door GitHub Pages uitgevoerd.

## Testen met voorbeeldgegevens

De twee records in `data/sample_v60.json` zijn **fictieve testgegevens**. De
`example.invalid`-URL's zijn voorbeeldadressen en geen advertenties. Gebruik deze
records alleen om de technische verwerking te testen, niet als voorraad- of
marktinformatie.

Voer vanaf de hoofdmap van de repository uit:

```bash
python3 src/volvo_monitor.py
```

Het programma schrijft `data/sample_measurements.csv`. Per record bevat dat
bestand de bron-URL, het meetmoment in UTC, model, uitvoering, bouwjaar,
kilometerstand, brandstof, vraagprijs en bijzonderheden. De gegenereerde
CSV blijft lokaal en wordt niet naar GitHub opgeslagen.

Een andere invoer of uitvoer kan expliciet worden gekozen:

```bash
python3 src/volvo_monitor.py --input data/sample_v60.json --output /tmp/v60-test.csv
```

Voer de tests uit met:

```bash
python3 -m unittest discover -s tests
```

## Mappenstructuur

```text
data/
  sample_v60.json       # fictieve testrecords
src/
  volvo_monitor.py      # JSON naar CSV
tests/
  test_volvo_monitor.py
README.md
```

Automatisch ophalen van de eigen website komt pas aan bod nadat `robots.txt` en
de gebruiksvoorwaarden gecontroleerd zijn en de toegestane werkwijze duidelijk
is.