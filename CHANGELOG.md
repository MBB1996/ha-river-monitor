# Changelog

## 1.3.3

Align the Home Assistant manifest, frontend and asset versions with the release tag. Check version consistency in pull requests. Swiss HACS metadata and existing configurations are preserved.

## 1.3.2

Set the HACS country to Switzerland. This tag still reported 1.3.1 in the integration manifest, causing release validation to fail.

## 1.3.1

Add a local Swiss map with grouped station pins, keyboard controls and integrated details.

## 1.2.0

Expand official temperature sources to 117 built-in gauges and add selectable cantonal readings.

## 1.1.0

Bundle 65 surveyed depth profiles, including 61 low-point alternatives. Preserve existing methods and document station coverage in docs/DEPTH.md.

## 1.0.1

Initialise the map with a Swiss marker, offer coordinate search, query lake observations and report outages only after fallback. Rewrite the README in English.

## 1.0.0

Complete automatic temperature selection, editable station references, acceptance tests and source catalogue.

## 0.9.0

Add local brand icons, French and Italian translations, station details and trends.

## 0.8.0

Expose only fresh FOEN flood danger levels from the configured gauge.

## 0.7.0

Compare level and flow over one, six and 24 hours per device.

## 0.6.0

Add historical monthly means, surveyed bed lookup and editable elevation and level references.

## 0.5.0

Select a point on a map and choose among the twelve closest gauges.

## 0.4.0

Refresh Swiss stations from FOEN with a bundled fallback and selectable public thermometers.

## 0.3.1

Handle incomplete observations, missing comparison values and locale changes.

## 0.3.0

Select a Swiss river gauge and a depth location. Adds 12 gauges across eight rivers, readings-only operation, local reference calibration and cards for stations without depth or temperature. Existing Limmat entries retain their identifiers.

## 0.2.0

Limmat station preset, LINDAS and Letten clients, local sensor overrides, monthly calibration, popup, charts, dashboard discovery and automatic module registration.

## 0.1.0

Initial numeric reference sensor demo.
