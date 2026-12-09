# Portable Air Conditioner: Tuya Data-Point Map and Local Control in Home Assistant

**Reverse-engineering an undocumented Tuya-based portable air conditioner into a fully local Home Assistant device. Every data point (DP) was mapped by changing one setting at a time on the unit and reading the raw values. The result is controlled over the LAN with LocalTuya, including a workaround for a mode-dependent feature.**

[![YouTube](https://img.shields.io/badge/YouTube-The%20Control%20Cabinet-red?logo=youtube)](https://www.youtube.com/channel/UC5Cupmz7vlfcodpCX7k8iuQ)
[![Portfolio](https://img.shields.io/badge/Portfolio-the--control--cabinet-24292f?logo=github)](https://github.com/the-control-cabinet)
![Protocol](https://img.shields.io/badge/Protocol-Tuya%20local%20(LAN)-orange)
![HA](https://img.shields.io/badge/Home%20Assistant-LocalTuya-41BDF5?logo=homeassistant)
![Status](https://img.shields.io/badge/Status-Live%20%E2%80%A2%20timer%20DP%20open-yellow)

> **The short version:** the unit had no documentation and its cloud integration only exposed some functions. I pulled its raw data points over the LAN, then changed one setting at a time (power, mode, fan, swing, sleep, temperature, timer) and recorded which DP changed. That gave a **10-DP map**:
> - a Fahrenheit duplicate of the setpoint
> - a sleep function the unit only accepts in Cool mode
> - a timer that **isn't exposed** over the protocol at all
>
> HA now controls it locally through LocalTuya. An automation forces Cool whenever sleep is switched on.
>
> **Update (2 Dec 2026), correcting 1 Dec:** the default scan interval made LocalTuya poll the unit every few seconds (~465 database rows an hour). A 60 s scan interval was set, and the first check showed no writes, but that was because **LocalTuya had stuck "Unloading" after the options change**, so the unit was simply unavailable. After a restart the climate entity writes **~262 rows an hour** (about one every 14 s, measured over 9.8 h): roughly 45 % fewer than before, not zero. What still drives that rate is being checked. See [section 8](#8-scan-interval-and-database-load-1-2-dec-2026).
>
> **Where it stands (9 Dec 2026):** live: every data point mapped by changing one setting at a time; the timer data point is still open; a Tuya window camera was tried in LocalTuya and doesn't expose data points.

**Portfolio position:** Field level · HVAC device integration. It's the domestic equivalent of mapping an undocumented packaged unit's points onto a BMS. Related: [HA integration schedule](https://github.com/the-control-cabinet/home-assistant-integration-schedule)

---

## 1. Objective and scope

| In scope | Out of scope |
|---|---|
| Discover and document every data point | Firmware modification |
| Local LAN control (no cloud dependency) | The unit's IR remote |
| HA entities: climate, mode/fan selects, swing/sleep switches | Energy metering of the unit |
| Workaround for mode-dependent behaviour | |

## 2. Method: one variable at a time

```mermaid
flowchart LR
    A["Get device ID, IP<br/>and local key"] --> B["Read raw DPs<br/>(tinytuya status)"]
    B --> C["Change ONE setting<br/>on the unit"]
    C --> D["Read DPs again<br/>and diff"]
    D -->|"next setting"| C
    D --> E["DP map"]
    E --> F["Configure LocalTuya<br/>entities"]
```

1. **Credentials:** device ID, LAN IP and local key (kept in secrets; never published). A **static DHCP reservation** keeps the IP fixed, so the integration doesn't break.
2. **Baseline read** of all DPs ([script](config/tinytuya-status-check.py)), using **protocol version 3.4**.
3. **Change one thing, re-read, diff:** power, then each mode, fan, swing, sleep, temperature up/down, then the timer.
4. **Record** each change in the [DP map](data/dp-map.csv).

The same discipline is used when commissioning an undocumented BMS device: exercise each point and watch what changes.

## 3. The data-point map

| DP | Meaning | Type | Values seen | HA entity | Notes |
|---|---|---|---|---|---|
| 1 | Power | bool | True / False | climate on/off | |
| 2 | Target temperature (°C) | int | 20 → 21 | climate target | |
| 3 | Current temperature (°C) | int | 23-24 | climate current | |
| 4 | Mode | enum | `cold` / `wet` / `wind` | select (mode) | Cool / Dry / Fan, with non-standard names (cooling-only unit, no heat) |
| 5 | Fan speed | enum | `low` / `med` / `high` | select (fan) | Non-standard names |
| 20 | Timer | int | 0 | not used | **Didn't change** when the timer was set on the unit |
| 103 | Sleep | bool | True / False | switch | **Only accepted in Cool** |
| 107 | Target temperature (°F) | int | 68 → 70 | not used | Mirrors DP 2: 20 °C = 68 °F, 21 °C ≈ 70 °F |
| 109 | Current action | int | 2 | climate current action | Constant in all tests |
| 110 | Swing | bool | True / False | switch | |

## 4. Findings

| Finding | Evidence | Consequence |
|---|---|---|
| **Two setpoint DPs** | Raising the temperature moved DP 2 (20 → 21) **and** DP 107 (68 → 70) together | Use DP 2 (°C); ignore DP 107 |
| **Non-standard enum names** | Mode values `cold/wet/wind`; fan `low/med/high` | LocalTuya's climate presets expect standard names (cool/dry/fan_only, auto/low/middle/high), so mode and fan are exposed as **select** entities rather than forced into climate presets |
| **Sleep only in Cool** | DP 103 only went True with the unit in `cold` | Automation: sleep on → set Cool first ([YAML](config/automation-sleep-forces-cool.yaml)) |
| **Timer not exposed** | Setting the on-unit timer (01-24 h) left every DP unchanged | Timer can't be read or set over the protocol; HA automations provide scheduling instead |
| **"Current action" constant** | DP 109 = 2 throughout | Not useful for live status |

## 5. Home Assistant configuration

All entities below are live and working.

| Entity | Source | Purpose |
|---|---|---|
| Climate | DPs 1, 2, 3 (and 109) | On/off, setpoint, room temperature |
| Select: mode | DP 4 | Cool / Dry / Fan |
| Select: fan | DP 5 | Fan speed |
| Switch: swing | DP 110 | Louvre swing |
| Switch: sleep | DP 103 | Sleep mode (forces Cool) |

**Issues dealt with:**

| Issue | Fix |
|---|---|
| Integration dropping when the device's IP changed | Static DHCP reservation |
| Unavailable/unknown flapping | Fixed by the static DHCP reservation: the device's IP had been changing |
| Climate presets wouldn't match the unit's names | Separate select entities |
| Sleep ignored outside Cool | Automation forces Cool |
| Debug visibility | LocalTuya debug logging enabled during mapping, then turned off |

## 6. Roadmap
- [ ] Timer DP: confirm it's genuinely unexposed (a cloud-side capture could reveal a DP the local protocol doesn't report).
- [ ] Use the HA climate entity in the supervisory layer, e.g. cooling interlocked with open windows.
- [ ] Energy: smart plug or CT to log consumption.

## 7. Skills demonstrated

| Skill | Evidence |
|---|---|
| Point discovery on an undocumented device | 10-DP map built by one-variable-at-a-time testing |
| Protocol integration | Tuya local protocol 3.4 over the LAN |
| Data typing and engineering units | bool / int / enum; °C vs °F duplicate identified |
| Handling vendor quirks | Non-standard enums, mode-dependent features, missing timer |
| Commissioning discipline | Baseline, single change, diff, record |

📺 [The Control Cabinet on YouTube](https://www.youtube.com/channel/UC5Cupmz7vlfcodpCX7k8iuQ)

*Built and documented by James · part of [The Control Cabinet BMS portfolio](https://github.com/the-control-cabinet). MIT Licence.*


## 8. Scan interval and database load (1-2 Dec 2026)
| Setting | Database rows | Why |
|---|---|---|
| Default scan interval | 41 per 5 min (~465 per hour) | LocalTuya polled every DP, and each poll rewrote unchanged values |
| 60 s scan interval, first check (1 Dec) | ~~0 in the next 2 min~~ **not valid** | the integration was stuck "Unloading" after the options change, so the entity was unavailable and wrote nothing |
| **60 s scan interval, after a restart (2 Dec, 10:00-19:47)** | **262 per hour** (`climate.` entity) | ~45 % fewer than the default; the rest is the unit's own pushes and/or attribute changes, still to be split |

**Lessons:** a LocalTuya options change can leave the entry stuck "Unloading" until Home Assistant restarts (reloading doesn't clear it); and **a rows count of zero needs the entity's availability checked alongside it**, or an outage looks like a fix.

Manual DPs 4, 5, 103 and 110 stay configured. This was found with a rows-per-entity query over the last hour of the recorder ([method](https://github.com/the-control-cabinet/ha-areas-dashboards-automations/blob/main/docs/08-housekeeping-audit-and-recorder.md)). The air-con was the largest single writer in the house. Fixing the source beats a recorder exclusion, because history stays available for the values that do change.

## 9. When LocalTuya can't help: a Tuya window camera (3 Dec 2026)

The same approach was tried on a Tuya-based window camera (category `cdsxj`), to get a local motion event for bird alerts. The official Tuya integration in HA 2026.12 now creates a camera entity for it and streams through Tuya's cloud (~30 s behind live), but exposes no data points.

| Step | Result |
|---|---|
| Auto-discovery | Not found: the camera doesn't broadcast on the LAN |
| Manual add (device ID, local key from the Tuya developer cloud, LAN IP) | Wrong IP first ("no route to host", a reminder to find devices by MAC, not by name); right IP then "failed to authenticate" until the right protocol version and the full 16-character key were used |
| Connected and authenticated | "**No datapoints found**": the camera doesn't answer a status request |
| Standard camera data points added by hand (101-212, incl. 134 motion switch, 115 motion event) | All stayed at -1 (no value); entities unavailable |
| Log | "Failed to get status" (timeout), then "Disconnected – waiting for discovery broadcast" every minute |

**Verdict:** this camera accepts a local session but shares nothing over it, and because it never broadcasts, LocalTuya can't reconnect after a drop either. Tuya cameras usually do everything over the cloud and their own peer-to-peer link, so this is common. The LocalTuya device was removed; the camera stays on the official cloud integration. Motion for the bird alerts will come from HA-side snapshots, or from Xtend Tuya (to try).

**Lessons:** "connects and authenticates" isn't "works locally"; check that the device answers a status request before adding entities. Find a device's LAN address by its MAC (Tuya's cloud has it in the device's factory information), not by the name a router shows.

