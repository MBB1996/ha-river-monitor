# River Monitor 1.1.0 – Built-in Swiss river depth profiles

River Monitor can now estimate water depth using survey data bundled with the integration. Look for **Depth** in the station list and choose the reference that fits your site.

## What's new

- **65 fixed riverbed profiles** from the Swiss Federal Office for the Environment (FOEN), covering 64 built-in stations and Inn–Martina (2067) from the online catalogue.
- **Two reference options** at 61 stations. Choose the mean riverbed elevation or the lowest surveyed point within the marked bed boundaries.
- The setup form shows the elevation, survey date and distance to the profile. The dashboard identifies the selected depth method.
- Local profile matching replaces the previous online survey lookup, which lacked a required stream identifier.
- [Check coverage and reference values for each station](https://github.com/MBB1996/ha-river-monitor/blob/main/docs/DEPTH.md).

## Upgrading from 1.0.x

Existing entries keep their depth settings. Open **Settings → Devices & services → River Monitor → Configure** for each station, select a BAFU profile and save. Manual calibration and local sensors remain available. The Werdhölzli preset is unchanged. Create a separate entry to compare models without combining their histories.

## Data and limitations

A compatible water level is required. Stations 2067, 2113 and 2623 may need a local level sensor. If the level is below the selected survey reference, the estimate is unavailable. Surveyed riverbeds can change. Depth estimates are for information only and must not be used for navigation, swimming or flood safety.

Source: FOEN, [River survey](https://data.bafu.admin.ch/dataproduct-water-river-profile), 12 August 2026 archive.
