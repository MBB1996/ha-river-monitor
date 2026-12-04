# HA Integration Template

Reusable Home Assistant integration starter with a read-only numeric reference sensor, UI setup, options, diagnostics, a custom card and dashboard strategy. **Not a finished domain-specific integration.** Target: Home Assistant 2026.11 or later; live compatibility must be tested before publication.

## Quick start for maintainers

Use the GitHub template to create a separate repository. Clone it, then run the following command from the fresh checkout (example for River Monitor, before customization):

```powershell
py -3 scripts/customize.py --domain river\_monitor --name "River Monitor" --repo ACTUAL\_OWNER/ha-river-monitor
```

Replace ACTUAL\_OWNER with your GitHub account. The script renames the domain, frontend tags, documentation URLs and integration folder. Run once only. Review the generated files and replace the placeholder brand icon. The reference sensor is still only a demo; implement product logic before a public release.

## Test installation

Copy `custom\_components/ha\_integration\_template` to the Home Assistant configuration directory's `custom\_components/` folder, restart, and add **HA Integration Template** under Settings > Devices \& services. Select an existing numeric sensor.

To enable the frontend, go to Settings > Dashboards > Resources (advanced mode if needed), add `/ha-integration-template/frontend.js?v=0.1.0` as JavaScript module, then refresh the browser. For a new dashboard, choose the registered community dashboard strategy **HA Integration Template**. Alternatively add the card from the card picker or use:

```yaml
type: custom:ha-integration-template-card
entity: sensor.your\_reference\_sensor
```

Dashboard strategy YAML (fallback):

```yaml
strategy:
  type: custom:ha-integration-template
```

Remove the resource manually when uninstalling. Only compiled JS is served; no archives, credentials or personal data belong in that directory. No other custom cards are required.

## Development

```powershell
py -3 -m pip install -r requirements-dev.txt
py -3 scripts/check.py
py -3 -m pytest -q
cd frontend
npm install
npm run build
```

Commit the generated `frontend.js` with its TypeScript source. Commit the package lock after the first npm install, then switch CI to `npm ci`. CI checks syntax, unit tests and build consistency. Run HA/HACS validation manually after customization; it may require catalog or brand metadata depending on the validator. See `docs/TESTING.md` for runtime checks and `docs/ARCHITECTURE.md` for extension guidance.

## Distribution

Use one integration per repository. Set `manifest.json` version and create a matching GitHub Release only after testing. The release workflow checks metadata; it does not publish a release automatically or prevent an already published release. HACS or Marketplace catalog inclusion is a separate process.

## License

MIT for original code; third-party dependencies retain their own licenses. No affiliation with Home Assistant or the upstream device vendors.

