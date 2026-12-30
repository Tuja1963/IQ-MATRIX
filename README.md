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
