# River Monitor 1.3.0 – Interactive Swiss station map

Explore your configured monitoring stations on a map of Switzerland.

- Tap a pin to open the station’s readings, seasonal comparisons and history charts.
- Nearby pins are grouped on smaller screens. Tap a numbered pin to select a station.
- Entries without public gauge coordinates remain accessible in a list below the map.
- The map uses bundled, simplified Swiss national and cantonal boundaries. It does not request external map tiles or plot your home location.

## How to use it

Update River Monitor, restart Home Assistant and refresh the browser. The automatic River Monitor dashboard now includes a **Map** view. For a manually maintained dashboard, choose **Add card → River Monitor Map** or use the following YAML.

```yaml
type: custom:river-monitor-map
```

Pins mark the selected gauges. A temperature reading may come from a separate reference location, shown in the details. Existing station tiles and configuration entries remain unchanged.

Map data © swisstopo, [swissBOUNDARIES3D](https://www.swisstopo.admin.ch/de/landschaftsmodell-swissboundaries3d), January 2026, simplified for display.
