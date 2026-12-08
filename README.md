# Volvo Marktmonitor: eerste stap

Dit prototype registreert vraagprijzen van Volvo V60's op de eigen website van
Van den Heuvel Auto's. Python met de standaardbibliotheek is eenvoudig te
installeren en heeft voor deze eerste stap geen extra pakketten nodig. Het
programma werkt met maximaal vijf handmatig gekozen advertentie-URL's, zodat
het de website beperkt belast.

## Mappenstructuur

```text
volvo-marktmonitor/
├── marktmonitor.py        # ophalen en opslaan van V60-gegevens
├── tests/
│   └── test_marktmonitor.py
└── data/                  # lokaal aangemaakte CSV-bestanden
```

## Eerst: toestemming controleren

**Status:** tijdens de ontwikkeling was de website vanuit deze omgeving niet
bereikbaar. Daardoor zijn
[robots.txt](https://www.vandenheuvelautos.nl/robots.txt) en eventuele
gebruiksvoorwaarden niet rechtstreeks gecontroleerd. Een zoekresultaat voor de
[privacyverklaring](https://www.vandenheuvelautos.nl/privacy/) bevestigt geen
toestemming voor automatisch ophalen. **Of dit mag is dus niet duidelijk.**

1. Open robots.txt en controleer of `VolvoMarktmonitor` de gekozen
   advertentiepagina's mag bezoeken. Het programma controleert dit ook en
   stopt als robots.txt niet veilig kan worden beoordeeld. Het is bewust
   voorzichtig en kan ook stoppen bij een verbod voor een andere crawler of
   bij een `Disallow`-regel met een jokerteken.
2. Controleer de gebruiksvoorwaarden. Vraag Van den Heuvel Auto's om
   toestemming als deze onduidelijk zijn; start niet zolang dit onduidelijk is.
3. Kies maximaal vijf echte V60-advertentiepagina's van de eigen website.

## Handmatig uitvoeren

Installeer Python 3 en voer in de hoofdmap van de repository uit, **alleen nadat
de bovenstaande controles zijn afgerond**:

```sh
python3 marktmonitor.py --voorwaarden-gecontroleerd --uitvoer data/meting.csv 'https://www.vandenheuvelautos.nl/occasions-kopen/PLAK-HIER-DE-ECHTE-ADVERTENTIE/'
```

Vervang de voorbeeld-URL door een echte advertentie-URL; voeg zo nodig meer
URL's toe. De vlag bevestigt dat de voorwaarden en eventuele benodigde
toestemming zijn gecontroleerd. Het programma vraagt vervolgens robots.txt en
de opgegeven pagina's op. Het leest uitsluitend gestructureerde JSON-LD
voertuiggegevens en slaat herkenbare V60's op in een nieuw CSV-bestand. Het
overschrijft geen bestaand bestand. Lukt een pagina niet, dan meldt het
programma dat; ontbrekende velden blijven leeg.

**Beperking:** de echte pagina-opmaak kon niet worden gecontroleerd. Het is
daarom nog niet bekend of de website de benodigde JSON-LD aanbiedt en of dit
prototype daar werkelijk gegevens uit kan lezen. Controleer de CSV met de
advertenties voordat je de gegevens gebruikt. Er worden geen voorbeeld- of
marktgegevens meegeleverd.

Om de technische controles met uitsluitend testgegevens te draaien:

```sh
python3 -m unittest discover -s tests
```

## Interpretatie en vervolg

Een vraagprijs is geen verkoopprijs; een verdwenen advertentie bewijst geen
verkoop en een lage prijs is niet automatisch een inkoopkans. Vergelijk later
alleen voldoende gelijkwaardige auto's en benoem verschillen in uitvoering,
bouwjaar, kilometerstand en opties. De ondernemer beslist zelf over inkoop en
prijzen. Andere marktplaatsen gebruiken we pas na overleg en een aparte
toegangscontrole.

GitHub Actions kan later een geplande uitvoering starten, maar pas als dit
programma handmatig werkt, de bronvoorwaarden dit toelaten en de resultaten
zijn gecontroleerd. Historie, AI-samenvattingen en dagelijkse automatisering
horen nog niet bij deze eerste stap.
