# Volvo Marktmonitor - eerste pilot

Dit kleine prototype bevat een lokale prijsanalyse en een aparte export van
V60-records naar een CSV-meetbestand. Het haalt geen gegevens van websites op.
De prijsanalyse geeft signalen voor nader onderzoek, geen inkoopadvies.

## Lokale analyse-agent

Start de agent met ingebouwde **fictieve testgegevens**:

```bash
python3 src/marktmonitor_agent.py
```

Dit schrijft `marktmonitor.csv` in de huidige map. Voor eigen lokale gegevens:

```bash
python3 src/marktmonitor_agent.py --input gegevens.json --output rapport.csv
```

Het JSON-bestand bevat een lijst met objecten met deze verplichte velden:

```json
[
  {
    "model": "V60", "uitvoering": "T6 Recharge", "brandstof": "plug-in hybride",
    "bouwjaar": 2022, "km": 80000, "prijs": 28000, "type": "markt",
    "bron": "https://example.invalid/v60/1", "fictief": true
  }
]
```

Voeg ook minstens één record met type `eigen` of `inkoop` toe. `type` is
`markt`, `eigen` of `inkoop`; `fictief` is een JSON-boolean en moet voor alle
records gelijk zijn. Prijzen zijn positieve getallen, bouwjaar en km gehele
getallen; km is niet negatief. Het invoerformaat verschilt van dat van de
oudere V60-export hieronder.

Per eigen of inkooprecord vergelijkt de agent marktrecords met exact hetzelfde
model, dezelfde uitvoering en brandstof, maximaal één jaar verschil in
bouwjaar en maximaal 20.000 km verschil. Vanaf drie vergelijkingen berekent
de agent de mediaan en het procentuele prijsverschil; bij afgerond minstens 5%
verschil volgt een signaal voor nader onderzoek. Anders meldt het rapport
of de prijs binnen 5% ligt; bij minder dan drie vergelijkingen meldt het
onvoldoende vergelijkingen. Het rapport bevat ook het UTC-meetmoment en behoudt
de invoervelden, waaronder de bron en aanduiding fictief. Het is een CSV met
puntkomma's en UTF-8-BOM; bestaande uitvoerbestanden worden overschreven.
Aangeleverde gegevens worden niet onafhankelijk geverifieerd.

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
  marktmonitor_agent.py # lokale prijsanalyse naar CSV
  volvo_monitor.py      # JSON naar CSV
tests/
  test_marktmonitor_agent.py
  test_volvo_monitor.py
README.md
```

Automatisch ophalen van de eigen website komt pas aan bod nadat `robots.txt` en
de gebruiksvoorwaarden gecontroleerd zijn en de toegestane werkwijze duidelijk
is.