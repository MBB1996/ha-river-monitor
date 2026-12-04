# Release acceptance checklist

The included unit tests cover numeric parsing, not Home Assistant runtime. Before a release, use a separate HA test installation (target 2026.11+):

- [ ] Install fresh, restart, check logs, add integration via UI in EN and DE.
- [ ] Select valid numeric sensor; reject nonnumeric or self-referencing sensors.
- [ ] Source updates propagate; missing/unavailable source marks result unavailable; zero remains zero.
- [ ] Change source through Configure; verify stable output entity and no duplicate listeners.
- [ ] Add multiple entries, restart, reload, remove one, remove all.
- [ ] Register JS resource, add visual card and strategy, check mobile and dark/light mode.
- [ ] Change source, reload dashboard, remove resource after uninstall; browser console clean.
- [ ] Check diagnostics omit entity IDs, values and credentials; inspect logs.
- [ ] Run CI, hassfest and HACS validation on GitHub; resolve failures.
- [ ] Add domain-specific unit and HA integration tests (pytest-homeassistant-custom-component matching target HA) before publishing real functionality.
- [ ] Test upgrade from previous release and rollback. Publish a matching release only after checks pass.

The sample does not implement registry rename migration, historical storage, runtime HA fixture tests, or automatic frontend registration. These are production-project tasks, not pre-implemented capabilities.
