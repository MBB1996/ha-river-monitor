# Runtime acceptance before release

- Test on a separate Home Assistant 2026.11+ installation with Recorder enabled. Run hassfest and HACS validation.
- Install with no matching entities. Confirm seven sensors on one device, including the modelled depth and the current seasonal mean. Compare the two endpoints with their source reports.
- Check 10 and 15 minute polls independently. Disconnect each endpoint, verify partial availability and recovery. Check month rollover in Europe/Zurich.
- Reconfigure using local sensors and verify there is no polling for fully assigned sources. Test cm/m, zero, unknown, invalid units and recursive references.
- Test two devices, options reload, restart and removal. Check timer cleanup, old demo migration, diagnostics and the browser console.
- Refresh, add the tile, open and dismiss its dialog on desktop and landscape tablet. Verify 24h, 7d and 30d graphs with and without ApexCharts, with and without rain, and with an empty Recorder.
- Verify the strategy only lists this integration's devices and original dashboards are untouched.
