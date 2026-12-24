# River Monitor

Monitor Swiss rivers and lakes in Home Assistant. Each station has its own device, sensors and dashboard tile. Tap a tile to see readings, comparisons and charts.

River Monitor includes 188 station records for offline selection and retrieves additional stations from the Swiss Federal Office for the Environment (FOEN). Live readings require internet access. No API key is required.

- Home Assistant Core 2026.11 or later
- English, German, French and Italian interface
- Home Assistant Recorder for charts
- Optional ApexCharts Card for completed-day graphs and dual-axis rainfall comparisons

## Installation

### HACS

1. Open HACS and select **Custom repositories** from the menu.
2. Enter `https://github.com/MBB1996/ha-river-monitor` and choose **Integration**.
3. Download River Monitor and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration → River Monitor**.

### Manual installation

1. Download a [release](https://github.com/MBB1996/ha-river-monitor/releases) and extract the archive.
2. Copy the entire `custom_components/river_monitor` folder to `/config/custom_components/river_monitor`.
3. Restart Home Assistant and add River Monitor under **Settings → Devices & services**.

When upgrading, back up Home Assistant and keep your existing configuration entries to preserve entity IDs and history. Replace the integration folder as a unit, restart Home Assistant and refresh the browser. Remove any old manually registered resource for `/river-monitor/frontend.js`. The integration registers the frontend automatically.

## Choose a station

Create one entry per monitoring site. Choose a station from the list or use one of the following options.

- **Map** opens the Home Assistant location picker centred on Switzerland. Move the marker to the area of interest and confirm.
- **Coordinates** accepts decimal latitude and longitude. For example, enter `46.938` and `7.449` near Bern. This option also works if the map fails to load.
- **Home Assistant** lets you use local sensor entities.

Map and coordinate searches list the twelve nearest stations with known coordinates, ordered by straight-line distance. River Monitor discards the search point after ranking the stations. Selecting a point does not create a new measurement site.

Choose a depth method and a unique device name. Leave optional sensor fields empty to use public readings. **Configure** allows you to change sources and references later. To monitor a different station, add another entry so the measurement history stays separate.

## Dashboard

Refresh the browser, edit a dashboard and select **Add card → River Monitor**. Choose any River Monitor sensor belonging to the desired device. The tile prioritises water temperature and falls back to depth, level or discharge. Tap the tile to open the details.

To generate one tile per device, create a new empty dashboard and paste this into its raw configuration editor.

```yaml
strategy:
  type: custom:river-monitor
```

Reload the dashboard after adding stations. Existing dashboards are left untouched.

The optional `rain` field accepts a cumulative precipitation sensor with change statistics. Use `rain24` for a local 24-hour total. Local rain may differ from precipitation across the catchment. Without ApexCharts, the card uses native statistics graphs and separate rain and discharge charts. New sensors need time to accumulate Recorder statistics.

### Swiss station map

The automatic dashboard includes a **Map** view. In a custom dashboard, select **Add card → River Monitor Map** or insert the following card.

```yaml
type: custom:river-monitor-map
title: Swiss monitoring stations
```

The title is optional. Tap a pin for the same details and charts as the station tile. A number on a pin means several entries are close together. Select the entry from the list. Unlocated entries appear below the map. Pins represent public gauge coordinates, even when temperature comes from a reference site. The home location and setup search point are never plotted.

The map runs locally using simplified LV95 geometry from © swisstopo, [swissBOUNDARIES3D](https://www.swisstopo.admin.ch/de/landschaftsmodell-swissboundaries3d), January 2026. It uses the Swiss national polygon and canton boundaries at 400 metres per SVG unit. No external tile server or map API key is required.

## Readings and temperature sources

See the [station directory](docs/STATIONS.md) for station elevations, automatic temperature sources and historical reference periods.

- River Monitor requests water level, discharge, water temperature and flood danger from [LINDAS](https://ld.admin.ch/query) every ten minutes. It also checks lake observations. The [FOEN data platform](https://data.bafu.admin.ch/dataproduct-water-observations) supplies the catalogue, monthly observations and fallback readings. Missing discharge is normal for many lake gauges.
- 82 of the 188 built-in stations have a FOEN temperature series. Another 35 automatically use a named reference station, including Letten for Zürich-Unterhard. Other gauges still request direct readings. A series does not guarantee a current reading.
- **Configure → Temperature source** lets you choose a FOEN gauge or select an official feed from [Zurich](https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html), [Thurgau and Schaffhausen](https://www.hydrodaten.tg.ch/) or [Basel-Stadt](https://data.bs.ch/explore/dataset/100046/). The regional lists overlap with FOEN. Cantonal readings refresh every 15 minutes. Readings older than two hours are rejected at refresh.
- **Check the displayed measurement site.** Automatic reference locations can be over 40 km away. To restrict temperature to the gauge itself select its own station number. Existing entries set to Auto can start displaying a new reference on upgrade. For Berlingen (2043), the optional TG/SH source Rhein Stein am Rhein measures the lake outlet. It is not a lake temperature at Berlingen.
- Selected local entities override public readings even when unavailable. Reassign renamed entities under **Configure**. The charts use the selected source entities for their existing statistics. Recorder histories are kept separate.
- Missing readings remain unavailable. Changes over 1, 6 and 24 hours use local samples within twelve minutes of the target time. Collection restarts after a restart or entry reload.

## Water level and depth

See [depth coverage by station](docs/DEPTH.md) for all 188 built-in gauges plus Inn–Martina (2067) from the online catalogue. The **Depth** label identifies a preset in the station list. Version 1.1.0 bundles 65 profiles from the Federal Office for the Environment (FOEN), [River survey](https://data.bafu.admin.ch/dataproduct-water-river-profile), 12 August 2026 archive. No survey download is needed at setup. Current water levels are still required.

**Upgrading from 1.0.x** — Existing entries retain their previous method. Open **Settings → Devices & services → River Monitor → Configure** for each entry, select the BAFU reference and save. Keep Werdhölzli for the original Limmat model. Start a separate entry if you want to compare both methods without mixing their histories.

The reference is subtracted from the absolute water level. The result in centimetres estimates depth at the selected reference. When the water is below a surveyed reference the estimate is unavailable, as water can remain in a deeper channel. The estimates are not suitable for navigation or swimming decisions. Three profiles (2067, 2113, 2623) may need a local water level sensor. The integration skips new assignments if a gauge has moved more than 3 m from the reviewed coordinates.

The gauge reports the water surface elevation in metres above sea level. Station elevation is informational. Changing it has no effect on calculated depth.

| Method | How it works |
| --- | --- |
| Readings only | Shows available readings without a depth estimate. |
| FOEN survey (BAFU) | Uses a [surveyed mean riverbed elevation](https://data.bafu.admin.ch/dataproduct-water-river-profile) when a matching cross-section has a survey point within 50 m. Check the survey date and distance before accepting. |
| Lowest bed point | Estimates depth above the lowest surveyed point within marked bed boundaries. Available for 61 gauges. It does not indicate safe depth across the channel. |
| Known reference elevation | Subtracts a manually entered reference elevation from the gauge level. Use the same vertical datum as the gauge. Negative estimates are capped at zero. |
| Gauge level and known local depth | Uses simultaneous measurements. A reference level of 501.70 m and a local depth of 80 cm yield an estimated depth of 95 cm at 501.85 m. |
| Local depth sensor | Uses your own sensor directly. An optional second sensor can supply the average depth. |
| Werdhölzli | Uses the local calibration for Zürich-Unterhard only. |

To override a survey, select **Known reference elevation**. The local site name only labels the estimate. Weirs, tributaries, travel time and riverbed changes can affect the result.

### Reference levels and monthly averages

Leave the reference level empty to use the monthly mean from the ten preceding calendar years, with at least three valid years required. Enter a fixed reference to override it. Calibrated models also convert this level to a reference depth where applicable. Discharge and temperature comparisons use published monthly averages where available, then matching station archive data. The month follows Swiss local time.

### Limmat preset

Choose [Zürich-Unterhard 2099](https://www.hydrodaten.admin.ch/de/seen-und-fluesse/stationen-und-daten/2099) and **Werdhölzli**. The [Canton of Zurich](https://hydroproweb.zh.ch/Listen/AktuelleWerte/AktWassertemp.html) supplies the Letten temperature every 15 minutes.

Estimated depth in centimetres is `round(max(0, (level_m - 398.80) × 100))`. The seasonal comparison uses the 1938–2025 monthly discharge means and the local model `round((0.528227 + 0.01070234 × discharge) × 100)`. For a depth of 114 cm and a mean of 132 cm, the difference is −18 cm and the relative depth is 86%.

## Flood information

Only reported FOEN danger levels from 1 to 5 are displayed. Readings older than 40 minutes are rejected at refresh. A missing danger level does not imply safe conditions. Depth estimates and seasonal averages are unsuitable for decisions about swimming, navigation or flood protection. Consult [official warnings](https://www.naturgefahren.ch/).

## Development

Use Node.js 24. Run `npm ci` and `npm run build` in `frontend` and commit the generated module. Run `python scripts/check.py`, `python -m pytest -q` and `node tests/card.mjs` from the repository root.

The code is distributed under the [MIT licence](LICENSE). Source data remain subject to the providers’ terms. River Monitor is an independent community project.

To reproduce the packaged profiles, download the archive linked in [depth coverage](docs/DEPTH.md) and run `python scripts/build_depth.py /path/to/archive.zip`. The script checks the archive digest before rebuilding the table and station report.
