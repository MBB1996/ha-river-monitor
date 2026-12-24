# River Monitor 1.2.0 – Official water temperature sources

- **117 of 188 built-in gauges** now have an automatic temperature source, up from 97. Of these, 82 have their own FOEN series and 35 use a named reference location.
- Choose from the official Zurich, Thurgau/Schaffhausen and Basel-Stadt feeds alongside FOEN. Some feeds cover the same sites.
- See the actual measurement location on your tile and the straight-line distance for paired FOEN stations. Reference temperatures can differ substantially from local conditions.
- Cantonal feeds refresh every 15 minutes. Readings more than two hours old are rejected at refresh.

## Upgrading

Restart Home Assistant after updating. Existing Auto entries can start showing reference readings. Review the [station directory](https://github.com/MBB1996/ha-river-monitor/blob/main/docs/STATIONS.md) and open **Configure → Temperature source** to change a source. Select the gauge itself to allow only local measurements. Existing manually assigned sensors retain priority.

Coverage depends on current data availability. The remaining 71 built-in stations still check for direct measurements and support manual selection. No temperatures are estimated.
