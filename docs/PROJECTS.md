# Planned repositories

| Repository | Domain | Primary source |
|---|---|---|
| ha-birdfy-analytics | birdfy_analytics | adkulik/ha-birdfy |
| ha-smart-shading | smart_shading | cover and environmental entities |
| ha-advanced-weather | advanced_weather | weather and sensor entities |
| ha-unifi-guest-manager | unifi_guest_manager | UniFi Network API |
| ha-health-analytics | health_analytics | ResiyHome/resiyhome-health-sync |
| ha-river-monitor | river_monitor | Swiss hydrological data or other sensors |
| ha-household-action-center | household_action_center | user-selected entities and actions |
| ha-roborock-cleaning-center | roborock_cleaning_center | Roborock core integration |

Suggested development sequence: River Monitor, Advanced Weather, Birdfy, Shading, Household Actions, UniFi, Roborock, Health. Each starts from a fresh template; none depends on the template at runtime.
