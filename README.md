# River Monitor

Home Assistant custom integration for the Limmat in Zürich and for other rivers with local sensors. Includes a compact touchscreen tile, a detail dialog, statistics and an optional dashboard strategy. German and English. Development version 0.2.0, targeting Home Assistant 2026.11+.

## Installation und Einrichtung

1. Kopiere den Ordner `custom_components/river_monitor` aus diesem Branch vollständig nach `/config/custom_components/river_monitor`. Starte Home Assistant neu.
2. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → River Monitor**. Für die Limmat die Voreinstellung bestätigen. Ohne lokale Sensoren bleiben die optionalen Felder leer. Die Messwerte werden automatisch geladen.
3. Lade die Browserseite neu. Öffne **Dashboard bearbeiten → Karte hinzufügen → River Monitor**. Der erste Tiefensensor wird vorgeschlagen. Für weitere Messstellen jeweils einen Sensor des gewünschten River-Monitor-Geräts wählen. Ein Tippen öffnet das Popup. Die Integration verändert keine vorhandenen Dashboards.
4. Optional ein leeres Dashboard mit der untenstehenden Strategie anlegen. Sie erzeugt eine Kachel pro Messstelle. Nach Änderungen das Dashboard neu laden.

```yaml
strategy:
  type: custom:river-monitor
```

Die Integration registriert das JavaScript selbst. Eine alte manuelle Ressource für `/river-monitor/frontend.js` aus der Demo entfernen. Bestehende Demo-Einträge über **Konfigurieren** auf Flussquellen umstellen und die alte Referenzkarte ersetzen.

## Daten und Grenzen

| Messwert | Herkunft und Aktualisierung |
| --- | --- |
| Pegel und Abfluss | [BAFU Zürich-Unterhard 2099](https://www.hydrodaten.admin.ch/de/seen-und-fluesse/stationen-und-daten/2099), LINDAS per POST an https://ld.admin.ch/query alle 10 Minuten. Daten älter als zwei Stunden werden verworfen. |
| Temperatur | [Kanton Zürich](https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html), Zeile Limmat-Zch. KW Letten, vierte Zelle, alle 15 Minuten. Änderungen der Webseite können die Abfrage unterbrechen. |
| Geschätzte Tiefe | Für Oberengstringen / Werdhölzli gilt der gerundete Wert von max(0, (Pegel in m − 398.80) × 100) in cm. Das lokale Modell schätzt die Tiefe in Flussmitte. |
| Saisonales Mittel | Monatsabflüsse 1938–2025 in m³/s von Januar bis Dezember sind 70, 74, 76, 93, 125, 145, 131, 109, 94, 76, 74, 74. Modell in cm = round((0.528227 + 0.01070234 × Q) × 100). Monatswechsel nach Zürcher Zeit. |
| Vergleich | Aktuelle Tiefe minus Mittel in cm und aktuelle Tiefe geteilt durch Mittel in Prozent. Bei 114 und 132 cm sind dies −18 cm und 86 % des Mittels (−14 %). |

Das Modell ist keine direkte Tiefenmessung. Der Vergleich ist keine Hochwasserwarnung oder Freigabe zum Schwimmen.

## Eigene Sensoren und Verlauf

Passende bisherige Limmat-Sensoren werden beim Einrichten vorgeschlagen. Zugeordnete Quellen haben Vorrang, auch wenn sie ausfallen. Für den eigenständigen Betrieb alle Sensorfelder leeren und Limmat aktiv lassen. Für andere Orte Limmat ausschalten, einen eigenen Namen vergeben und entweder Tiefe oder Pegel mit lokaler Bezugshöhe angeben. Bei direkter Tiefe wird der Bezugspunkt ignoriert. **Konfigurieren** ändert die Zuordnung. Nach einer Umbenennung einer Quelle diese neu auswählen.

Die Kachel nutzt zugeordnete Quellsensoren für bestehende Statistiken. Neue Sensoren sammeln erst ab Installation Daten. Es findet keine Zusammenführung von Recorder-Daten statt. Statistikfähige Sensoren und Recorder sind für die Diagramme erforderlich. Tiefenquellen für den gemeinsamen Vergleich in derselben Einheit wählen.

Optional im Karteneditor `rain` (kumulativer Niederschlag mit Änderungsstatistik) und `rain24` (24-h-Summe) wählen. Eine vorhandene Ecowitt WS90 wird anhand der bekannten IDs vorgeschlagen. Lokaler Regen repräsentiert nur den Standort. Mit geladener ApexCharts Card werden Tagesreihen für abgeschlossene Tage und Regen/Abfluss mit zwei Achsen dargestellt. Ohne ApexCharts verwendet die Karte integrierte Statistikdiagramme mit rollenden Zeiträumen und getrennten Regen- und Abflussgraphen. Browser Mod, Button Card und Mushroom sind nicht erforderlich.

## English quick start

Copy the integration folder into Home Assistant's custom_components, restart, add River Monitor and accept the Limmat preset. Refresh the browser and add the River Monitor card. Unassigned inputs use public Swiss data automatically. Existing local sensors take priority. Disable Limmat for other locations and select a depth sensor or both level and local bed elevation. Estimated depth and seasonal comparisons are informational only.

## Development

Use Node 24 and run `npm ci` followed by `npm run build` inside frontend. Commit the generated module. Run `python scripts/check.py`, `python -m pytest -q` and `node tests/card.mjs` in the repository root. See [runtime checks](docs/TESTING.md). MIT licence for code. Source data remain subject to the respective providers' terms.
