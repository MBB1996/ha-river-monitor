# Runtime acceptance before release

- Test on a separate Home Assistant 2026.11+ installation with Recorder enabled. Run hassfest and HACS validation.
- Install with no matching entities. Confirm seven sensors on one device, including the modelled depth and the current seasonal mean. Compare the two endpoints with their source reports.
- Check 10 and 15 minute polls independently. Disconnect each endpoint, verify partial availability and recovery. Check month rollover in Europe/Zurich.
- Reconfigure using local sensors and verify there is no polling for fully assigned sources. Test cm/m, zero, unknown, invalid units and recursive references.
- Test two devices, options reload, restart and removal. Check timer cleanup, old demo migration, diagnostics and the browser console.
- Refresh, add the tile, open and dismiss its dialog on desktop and landscape tablet. Verify 24h, 7d and 30d graphs with and without ApexCharts, with and without rain, and with an empty Recorder.
- Verify the strategy only lists this integration's devices and original dashboards are untouched.

## 0.3.0 upgrade and publication

1. Back up the test instance. Copy only the complete custom_components/river_monitor directory from the candidate into /config/custom_components/. Restart Core and refresh the browser.
2. Leave the existing 0.2.0 entry in place. Verify its seven Limmat entities, identifiers and history. Compare the live level and flow with station 2099.
3. Add Aare · Bern, Schönau (2135) with readings only. Compare with FOEN after two refreshes. Check that no Werdhölzli fields appear. Add Basel (2289) and check that the tile falls back to the water level.
4. Add another Bern entry with a unique name and a paired reference. Verify the result against the documented formula. Repeat with a direct depth sensor and a known reference elevation. Check station-specific cards and restart persistence.
5. Check Recorder after two five-minute windows. Check completed-day graphs the next day. Review logs and confirm no errors from river_monitor. Remove only test entries.
6. After acceptance merge the candidate, check CI and run HA and HACS validation on main. Publish tag 0.3.0 with the matching manifest. Verify the packaged release on a clean test instance before submitting it to hacs/default.
