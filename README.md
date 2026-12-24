# River Monitor

Home Assistant custom integration for 12 Swiss gauges on eight rivers and for local sensors. Includes a compact touchscreen tile, a detail dialog, statistics and an optional dashboard strategy. German and English. Version 0.3.0, targeting Home Assistant 2026.11+.

## Installation und Einrichtung

1. Kopiere den Ordner `custom_components/river_monitor` aus diesem Branch vollständig nach `/config/custom_components/river_monitor`. Starte Home Assistant neu.
2. Öffne **Einstellungen → Geräte & Dienste → Integration hinzufügen → River Monitor**. Fluss und Station wählen, danach die Tiefenmethode und einen eindeutigen Namen. Für die bisherige Limmat-Ansicht «Zürich, Unterhard» und «Werdhölzli» bestätigen. Optionale Sensorfelder leer lassen, um die öffentlichen Quellen zu verwenden.
3. Lade die Browserseite neu. Öffne **Dashboard bearbeiten → Karte hinzufügen → River Monitor**. Der erste passende Sensor wird vorgeschlagen. Für weitere Messstellen jeweils einen Sensor des gewünschten River-Monitor-Geräts wählen. Ein Tippen öffnet das Popup. Die Integration verändert keine vorhandenen Dashboards.
4. Optional ein leeres Dashboard mit der untenstehenden Strategie anlegen. Sie erzeugt eine Kachel pro Messstelle. Nach Änderungen das Dashboard neu laden.

```yaml
strategy:
  type: custom:river-monitor
```

Die Integration registriert das JavaScript selbst. Eine alte manuelle Ressource für `/river-monitor/frontend.js` aus der Demo entfernen. Bestehende Demo-Einträge über **Konfigurieren** auf Flussquellen umstellen und die alte Referenzkarte ersetzen.

## Stationen und Tiefenmodell

Die [Stationsliste](docs/STATIONS.md) verlinkt jede Station beim BAFU. Die Integration fragt über LINDAS nur gewählte Stationen ab. Alle 10 Minuten werden Pegel, Abfluss und je nach Station Temperatur aktualisiert. Bei Unterhard kommt die Temperatur separat vom Letten. Wo keine Temperatur vorliegt, zeigt die Kachel die Tiefe oder den Pegel.

- **Nur Messwerte** ist die Voreinstellung ausserhalb von Unterhard. Die Kachel funktioniert ohne Tiefenangabe.
- **Werdhölzli** berechnet die bisherige Schätzung samt Monatsvergleich nur für Unterhard.
- **Pegel und bekannte lokale Tiefe** erfordert einen zeitgleichen Pegel (m ü. M.) und die bekannte Tiefe (cm) am gewünschten Punkt. Beispiel mit fiktiven Werten: Pegel 501.70 m, Tiefe 80 cm. Bei 501.85 m ergibt sich eine Schätzung von 95 cm.
- **Bekannte Bezugshöhe** zieht die Höhe im gleichen Höhensystem vom Pegel ab. Negative Tiefen werden auf null begrenzt.
- **Eigener Tiefensensor** übernimmt die Messung direkt. Optional einen Sensor für die mittlere Tiefe zuordnen.

Der Standortname dient der Beschriftung. Es gibt keine automatische Geländevermessung. Die lineare Übertragung setzt gleich grosse Wasserstandsänderungen voraus. Wehre, Zuflüsse, Laufzeiten oder ein geändertes Flussbett können die Schätzung verfälschen. Für andere Messpunkte wird kein Werdhölzli-Mittel übernommen. Nur passende lokale Referenzwerte verwenden.

## Limmat – Daten und Grenzen

| Messwert | Herkunft und Aktualisierung |
| --- | --- |
| Pegel und Abfluss | [BAFU Zürich-Unterhard 2099](https://www.hydrodaten.admin.ch/de/seen-und-fluesse/stationen-und-daten/2099), LINDAS per POST an https://ld.admin.ch/query alle 10 Minuten. Daten älter als zwei Stunden werden verworfen. |
| Temperatur | [Kanton Zürich](https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html), Zeile Limmat-Zch. KW Letten, vierte Zelle, alle 15 Minuten. Änderungen der Webseite können die Abfrage unterbrechen. |
| Geschätzte Tiefe | Für Werdhölzli gilt der gerundete Wert von max(0, (Pegel in m − 398.80) × 100) in cm. Das lokale Modell schätzt die Tiefe in Flussmitte. |
| Saisonales Mittel | Monatsabflüsse 1938–2025 in m³/s von Januar bis Dezember sind 70, 74, 76, 93, 125, 145, 131, 109, 94, 76, 74, 74. Modell in cm = round((0.528227 + 0.01070234 × Q) × 100). Monatswechsel nach Zürcher Zeit. |
| Vergleich | Aktuelle Tiefe minus Mittel in cm und aktuelle Tiefe geteilt durch Mittel in Prozent. Bei 114 und 132 cm sind dies −18 cm und 86 % des Mittels (−14 %). |

Das Modell ist keine direkte Tiefenmessung. Der Vergleich ist keine Hochwasserwarnung oder Freigabe zum Schwimmen.

## Eigene Sensoren und Verlauf

Eigene Sensoren lassen sich bei Bedarf manuell auswählen. Zugeordnete Quellen haben Vorrang, auch wenn sie ausfallen. Für den eigenständigen Betrieb alle Sensorfelder leeren und Limmat aktiv lassen. Für eigene Datenquellen «Home Assistant» auswählen. Für jede weitere Station oder einen weiteren Messpunkt einen eigenen Eintrag anlegen. Bei direkter Tiefe wird der Bezugspunkt ignoriert. **Konfigurieren** ändert die Zuordnung. Nach einer Umbenennung einer Quelle diese neu auswählen.

Die Kachel nutzt zugeordnete Quellsensoren für bestehende Statistiken. Neue Sensoren sammeln erst ab Installation Daten. Es findet keine Zusammenführung von Recorder-Daten statt. Statistikfähige Sensoren und Recorder sind für die Diagramme erforderlich. Tiefenquellen für den gemeinsamen Vergleich in derselben Einheit wählen.

Optional im Karteneditor `rain` (kumulativer Niederschlag mit Änderungsstatistik) und `rain24` (24-h-Summe) wählen. Lokaler Regen repräsentiert nur den Standort. Mit geladener ApexCharts Card werden Tagesreihen für abgeschlossene Tage und Regen/Abfluss mit zwei Achsen dargestellt. Ohne ApexCharts verwendet die Karte integrierte Statistikdiagramme mit rollenden Zeiträumen und getrennten Regen- und Abflussgraphen. Browser Mod, Button Card und Mushroom sind nicht erforderlich.

## English quick start

Copy the integration folder into Home Assistant's custom_components, restart, add River Monitor and accept the Limmat preset. Refresh the browser and add the River Monitor card. Unassigned inputs use public Swiss data automatically. Manually selected sensors take priority. Select a gauge or local sensors. Choose readings only, a local depth sensor, a datum or a simultaneous gauge/depth pair. The Werdhölzli preset is restricted to Unterhard. Estimated depth and seasonal comparisons are informational only.

## Development

Use Node 24 and run `npm ci` followed by `npm run build` inside frontend. Commit the generated module. Run `python scripts/check.py`, `python -m pytest -q` and `node tests/card.mjs` in the repository root. See [runtime checks](docs/TESTING.md). MIT licence for code. Source data remain subject to the respective providers' terms.
