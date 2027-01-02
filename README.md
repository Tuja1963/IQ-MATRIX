# IQ MATRIX

IQ MATRIX ist ein deutschsprachiger Wissensbot für den Discord-Bereich **📚・nexus-knowledge**.

Der Bot arbeitet bewusst ohne kostenpflichtige KI-API: Er durchsucht gepflegte Wissenseinträge, erkennt Spielbezüge und liefert kurze Antworten mit Quellenlinks. Er ist kein frei formulierendes ChatGPT-Ersatzsystem.

## Unterstützte Spiele
- GTA Online
- Call of Duty: Black Ops Cold War
- Call of Duty: Modern Warfare III (MW3)
- Battlefield 6
- Farming Simulator 25
- Guild Wars 2

Far Cry 5 und GTA 6 gehören ausdrücklich nicht zum Umfang.

## Antwortstil – kurz und hilfreich

IQ MATRIX antwortet standardmäßig knapp und direkt – spielübergreifend für alle unterstützten Spiele.

- Zuerst die direkte Antwort, danach nur die nötigen Schritte.
- Normale Antworten möglichst in 8–12 kurzen Zeilen halten.
- Keine langen Einleitungen, Wiederholungen oder unnötigen Hintergrundtexte.
- Quellen kompakt am Ende nennen.
- Bei komplexen Themen nur die wichtigsten Schritte nennen und anbieten, Details auf Nachfrage zu erklären.
- Wichtige Voraussetzungen, Warnungen und Unterschiede dürfen nicht weggelassen werden, nur um eine Antwort kürzer zu machen.
- Wenn ein Thema mehrere Wege hat, die Wege knapp gegenüberstellen und den passenden Weg nicht ohne Kenntnis des Spielfortschritts als generell schnellsten bezeichnen.

## Einrichtung
1. Python 3.11 oder neuer installieren.
2. Abhängigkeiten installieren: `pip install -r requirements.txt`
3. `.env.example` nach `.env` kopieren und Werte eintragen.
4. Im Discord Developer Portal den **Message Content Intent** aktivieren.
5. Starten: `python bot.py`

Benötigte Umgebungsvariablen:
- `DISCORD_TOKEN`: Bot-Token
- `KNOWLEDGE_CHANNEL_ID`: numerische ID des einzigen Antwortkanals

Ohne gültige Kanal-ID startet der Bot nicht. Zugangsdaten gehören niemals ins Repository.

## Wissenspflege
Die kuratierten Einträge liegen in `knowledge/games.json`. Jeder Eintrag enthält Spiel, Suchbegriffe, eine kurze Antwort und mindestens eine Quellen-URL. Nur geprüfte Einträge sollen ergänzt werden. Offizielle Informationen und Community-Hinweise müssen klar unterscheidbar bleiben.

## Quellenregeln für IQ MATRIX

Die Wissensdatenbank ist unabhängig von SIGNAL-REPORT. Nachrichtenquellen und GTA-News-Aggregatoren aus SIGNAL-REPORT werden nicht automatisch als Spielhilfe-Quellen übernommen.

Quellenreihenfolge:
- Guild Wars 2: ArenaNet-Informationen und API-Dokumentation; ergänzend das Guild Wars 2 Wiki für konkrete Spielmechaniken.
- GTA Online: Rockstar-Guides und Rockstar-Support zuerst; ergänzend klar gekennzeichnete Spiel-Wikis oder Steam Guides, wenn Rockstar eine Mechanik nicht ausreichend dokumentiert.
- Call of Duty: Black Ops Cold War und Modern Warfare III: offizielle Call-of-Duty-/Activision-Leitfäden zuerst.
- Battlefield 6: offizielle EA-Leitfäden und Supportartikel.
- Farming Simulator 25: offizielles GIANTS-Handbuch und GIANTS-Support.
- Steam Guides und Community-Wikis sind ergänzende Community-Quellen und müssen als solche gekennzeichnet werden.

Jeder Eintrag enthält eine eigene kurze Zusammenfassung und einen direkten Link. Offizielle Aussagen und Community-Hinweise dürfen nicht vermischt werden. Wenn eine Information nicht verlässlich belegt ist, gibt IQ MATRIX keine erfundene Lösung aus.
 
## Quellenverzeichnis und Recherche-Routing

Die zentralen Recherchequellen liegen in `knowledge/sources.json`. Für jedes unterstützte Spiel sind Quellen mit URL, Rangfolge, Quellentyp, Themengebieten und Zugriffsart hinterlegt. `knowledge/sources.py` lädt und validiert dieses Verzeichnis und kann Quellen nach Spiel und Thema sortieren.

- Offizielle Quellen stehen vor Community-Quellen.
- Community-Quellen bleiben sichtbar als Community-Wissen gekennzeichnet.
- Das Verzeichnis ist eine Recherche-Landkarte und legt fest, welche Quellen je Spiel und Thema bevorzugt werden.
- Ein kontrollierter Live-Abruf ist derzeit für **Guild Wars 2** über die Such- und Artikel-API des deutschen GW2-Wikis angebunden. Er liefert maximal zwei kurze Auszüge mit direktem Artikel-Link und klarer Kennzeichnung als Community-Wiki.
- Für die übrigen Spiele zeigt IQ MATRIX geprüfte Recherche-Anlaufstellen an, führt dort aber noch keine automatische Live-Suche aus. Es gibt keinen stillen Rückfall auf beliebige Websites.
- GW2-API, Handbücher und Websites benötigen unterschiedliche Abrufwege; sie werden nicht pauschal wie normale Webseiten behandelt. Weitere Adapter werden erst ergänzt, wenn ein stabiler, erlaubter und nachvollziehbarer Abrufweg feststeht.

## Wissensprinzip: vom Spielerziel zum Lösungsweg

IQ MATRIX beantwortet Spielhilfen möglichst **zielorientiert**. Ausgangspunkt ist nicht nur ein Begriff, sondern das Vorhaben des Spielers: einen Gegenstand, ein Fahrzeug, ein Reittier, eine Waffe, ein Material oder eine Produktionsware zu erhalten oder herzustellen.

Wenn es für das Thema relevant ist, soll ein Wissenseintrag diese Punkte abdecken:

1. **Ziel:** Was möchte der Spieler freischalten, finden, kaufen, bauen oder produzieren?
2. **Voraussetzungen:** Welche Stufe, Mission, Erweiterung, Sammlung, Herausforderung, Immobilie, Maschine oder Freischaltung wird benötigt?
3. **Beschaffung:** Wo und auf welchem Weg erhält man den Gegenstand, das Material oder die Maschine?
4. **Alternativen:** Gibt es andere Wege, Händler, Währungen, Belohnungen, Zufallsfunde oder Tauschmöglichkeiten?
5. **Kosten und Aufwand:** Welche Spielwährung, Materialien, Zeit oder Vorbereitung sind erforderlich?
6. **Verwendung:** Wofür wird das Ergebnis gebraucht und welcher nächste Schritt folgt?

Nicht jeder Eintrag benötigt alle Punkte. Es dürfen keine künstlichen Schritte ergänzt werden, nur um eine Checkliste zu füllen. Wenn ein alternativer Weg nicht belegt ist, wird er nicht behauptet.

### Spielbezogene Umsetzung

Die gemeinsame Ziel- und Lösungslogik darf nicht die Eigenheiten der Spiele verwischen:

- **Guild Wars 2:** Sammlungen, Erfolge, Beherrschungen, Kartenwährungen, Händler, Events, Wegpunkte, Portale, Rezepte und alternative Beschaffungswege.
- **GTA Online:** Kauf- und Freischaltbedingungen, Immobilien, Fahrzeuge, Raubüberfall-Vorbereitungen, Geschäftsversorgung, Warenproduktion und Verkaufswege.
- **Black Ops Cold War:** Waffen- und Aufsatzfreischaltungen, Zombies-Karten, Wunderwaffen, Easter Eggs, Herausforderungen und Belohnungen.
- **Modern Warfare III:** Waffenplattformen, Arsenal-Freischaltungen, Zombies-Missionen, Baupläne, Schemata, Tarnungen und Exfiltration.
- **Battlefield 6:** Klassen, Waffen, Gadgets, Fahrzeuge, Aufträge, Herausforderungen und Squad-Rollen.
- **Farming Simulator 25:** Feldzustand, Arbeitsschritte, Saatgut, Dünger, Maschinen und Geräte, Ernte, Lagerung, Tierhaltung und Produktionsketten.

### Qualitätsregeln

- Offizielle Quellen zuerst; Community-Wissen klar kennzeichnen.
- Konkrete Fundorte, Kosten und Voraussetzungen nur nennen, wenn sie belegt sind.
- Alternative Wege ausdrücklich als Alternativen kennzeichnen.
- Dynamische Inhalte wie rotierende Angebote, zeitlich begrenzte Events oder wechselnde Belohnungen nicht als dauerhaft garantieren.
- Wenn ein Spielerziel mehrere Schritte hat, den Weg in sinnvoller Reihenfolge erklären.
- Lieber eine ehrliche Rückfrage oder eine klar benannte Wissenslücke als eine erfundene Lösung.

## Tests
`python -m unittest discover -s tests -v`

## Datenquellen
Öffentliche offizielle APIs und News-Feeds werden nur für die jeweils vorgesehenen Zwecke genutzt. Der Bot kopiert keine vollständigen Artikel. Für Spielhilfen werden kurze eigene Zusammenfassungen mit Link zur Originalquelle gepflegt.

## FadeHost-Deployment

- Repository: `Tuja1963/IQ-MATRIX`, Branch: `main`
- Laufzeit: Python
- Startbefehl: `python bot.py`
- Build-Befehl: leer lassen; FadeHost installiert `requirements.txt` automatisch.
- Umgebungsvariablen:
  - `DISCORD_TOKEN`: Discord-Bot-Token
  - `KNOWLEDGE_CHANNEL_ID`: ID von `📚・nexus-knowledge`
  - `DATABASE_PATH`: `/data/iq_matrix.sqlite3`

Wichtig: Die SQLite-Datenbank muss bei FadeHost unter `/data` liegen. Das Verzeichnis bleibt bei Deploys und Neustarts erhalten; Dateien im App-Verzeichnis können bei einem neuen Deploy ersetzt werden. Der Bot benötigt keinen Web-Port und kann `PORT` ignorieren.

Im Discord Developer Portal muss **Message Content Intent** aktiviert sein. Der Bot braucht im Wissenskanal mindestens die Rechte zum Anzeigen des Kanals, Lesen des Nachrichtenverlaufs und Senden von Nachrichten.
