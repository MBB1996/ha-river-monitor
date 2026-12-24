# River Monitor

Home Assistant 2026.11+ · German, English, French and Italian · 1.0.0

Swiss river stations, public readings, calibrated depth estimates and a compact dashboard. Includes 188 offline station records and a live FOEN catalogue. Coverage varies by station.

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

Die [Stationsliste](docs/STATIONS.md) zeigt Höhen, Temperaturquellen und Referenzperioden. Über **Karte** einen Suchpunkt wählen, danach eine der zwölf nächsten Stationen. Der Punkt dient nur der Suche. Der Name eines Messorts verändert die Berechnung nicht.

Die [BAFU-Datenplattform](https://data.bafu.admin.ch/dataproduct-water-observations) ergänzt den lokalen Katalog und liefert Monatsdaten sowie Ersatzwerte bei LINDAS-Lücken. Pegel, Abfluss und Temperatur werden alle zehn Minuten abgerufen. Die Temperatur stammt vom angegebenen Messort. Ein anderer Messort am gleichen Fluss kann deutlich abweichen. Unter **Konfigurieren** lässt sich eine Temperaturstation oder ein eigener Sensor wählen. Fehlen Werte, bleibt die Entität unverfügbar.

- **BAFU** erscheint bei einem passenden [Vermessungsprofil](https://data.bafu.admin.ch/dataproduct-water-river-profile). Die Integration verwendet die mittlere Sohle des jüngsten passenden Profils mit einem Messpunkt innerhalb von 50 m. Sie prüft Gewässername, Laufnummer, GEWISS-Adresse und Datum. Distanz und Datum vor der Übernahme prüfen. Die Sohle kann sich verändern. Über **Bekannte Bezugshöhe** den Wert überschreiben. Ohne Profil oder lokale Kalibrierung bleibt die Tiefe offen.
- **Nur Messwerte** funktioniert ohne Tiefenangabe.
- **Werdhölzli** berechnet die bisherige Schätzung samt Monatsvergleich nur für Unterhard.
- **Pegel und bekannte lokale Tiefe** erfordert einen zeitgleichen Pegel (m ü. M.) und die bekannte Tiefe (cm) am gewünschten Punkt. Beispiel mit fiktiven Werten: Pegel 501.70 m, Tiefe 80 cm. Bei 501.85 m ergibt sich eine Schätzung von 95 cm.
- **Bekannte Bezugshöhe** zieht die Höhe im gleichen Höhensystem vom Pegel ab. Negative Tiefen werden auf null begrenzt.
- **Eigener Tiefensensor** übernimmt die Messung direkt. Optional einen Sensor für die mittlere Tiefe zuordnen.

Der Standortname dient der Beschriftung. Es gibt keine automatische Geländevermessung. Die lineare Übertragung setzt gleich grosse Wasserstandsänderungen voraus. Wehre, Zuflüsse, Laufzeiten oder ein geändertes Flussbett können die Schätzung verfälschen. Für andere Messpunkte wird kein Werdhölzli-Mittel übernommen. Nur passende lokale Referenzwerte verwenden.

## Referenzen und Verlauf

Die Stationshöhe ist eine veränderbare Zusatzinformation. Der Pegel ist der gemessene Wasserspiegel in m ü. M. Die geschätzte Tiefe ergibt sich aus dem Pegel abzüglich der Bezugshöhe. Für Pegelabweichungen dient ein separater Referenzpegel. Leer lassen für das Monatsmittel aus den zehn vorangegangenen Kalenderjahren mit mindestens drei gültigen Jahren. Für kalibrierte Tiefen wird dieser Referenzpegel ebenfalls umgerechnet. Werdhölzli behält sein eigenes saisonales Modell. Abfluss und Temperatur nutzen vorrangig die publizierten Monatsmittel, ersatzweise das Archiv der gleichen Station.

Änderungen von Pegel und Abfluss über 1, 6 und 24 Stunden basieren auf lokalen Stichproben mit maximal zwölf Minuten Zeitabweichung. Nach Neustart oder Neukonfiguration beginnt die Sammlung erneut. Die Hochwasserstufe stammt ausschliesslich aus LINDAS für die gewählte Station, auch bei eigenen Pegelsensoren. Werte ausserhalb 1–5 oder bei einem Messalter über 40 Minuten werden beim Abruf verworfen. Bei fehlender Stufe ist keine Aussage möglich. Für Warnungen [offizielle Meldungen](https://www.naturgefahren.ch/) beachten.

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

Eigene Sensoren lassen sich bei Bedarf manuell auswählen. Zugeordnete Quellen haben Vorrang, auch wenn sie ausfallen. Für den eigenständigen Betrieb alle optionalen Sensorfelder leer lassen. Für eigene Datenquellen «Home Assistant» auswählen. Für jede weitere Station oder einen weiteren Messpunkt einen eigenen Eintrag anlegen. Bei direkter Tiefe wird der Bezugspunkt ignoriert. **Konfigurieren** ändert die Zuordnung. Nach einer Umbenennung einer Quelle diese neu auswählen.

Die Kachel nutzt zugeordnete Quellsensoren für bestehende Statistiken. Neue Sensoren sammeln erst ab Installation Daten. Es findet keine Zusammenführung von Recorder-Daten statt. Statistikfähige Sensoren und Recorder sind für die Diagramme erforderlich. Tiefenquellen für den gemeinsamen Vergleich in derselben Einheit wählen.

Optional im Karteneditor `rain` (kumulativer Niederschlag mit Änderungsstatistik) und `rain24` (24-h-Summe) wählen. Lokaler Regen repräsentiert nur den Standort. Mit geladener ApexCharts Card werden Tagesreihen für abgeschlossene Tage und Regen/Abfluss mit zwei Achsen dargestellt. Ohne ApexCharts verwendet die Karte integrierte Statistikdiagramme mit rollenden Zeiträumen und getrennten Regen- und Abflussgraphen. Browser Mod, Button Card und Mushroom sind nicht erforderlich.

## English quick start

Copy the integration folder into Home Assistant's custom_components, restart, add River Monitor and accept the Limmat preset. Refresh the browser and add the River Monitor card. Unassigned inputs use public Swiss data automatically. Manually selected sensors take priority. Select a gauge or local sensors. Choose readings only, a local depth sensor, a datum or a simultaneous gauge/depth pair. The Werdhölzli preset is restricted to Unterhard. Estimated depth and seasonal comparisons are informational only.

## Development

Use Node 24 and run `npm ci` followed by `npm run build` inside frontend. Commit the generated module. Run `python scripts/check.py`, `python -m pytest -q` and `node tests/card.mjs` in the repository root. See [runtime checks](docs/TESTING.md). MIT licence for code. Source data remain subject to the respective providers' terms.
