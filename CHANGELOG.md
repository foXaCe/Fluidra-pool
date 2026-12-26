# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.92.1] - 2026-12-26

### Changed

- **The AstralPool Solo 25 no longer raises the "Device profile not verified" repair (#297).** @toddc1976 compared the readings with the unit and the Fluidra Pool app over a full pump cycle: water temperature, chlorine output, Producing and Filtration running all match. Neither the unit nor the app shows a salinity figure, so that reading is plausible but not confirmed to the digit.

## [2.92.0] - 2026-12-24

### Added

- **AstralPool Solo 25 chlorinator, Australia (#297).** The unit (family `heswc`) uses registers c500-c582, so the generic chlorinator profile read nothing. It now has its own read-only profile: water temperature, salinity, chlorine output, a Producing sensor and a Filtration running sensor. There are no controls, because no write has been tested on this model, and no pH or ORP sensor, because the unit has neither probe. The mapping comes from the register dump of @toddc1976; the "Device profile not verified" repair stays until the readings are confirmed on hardware.

### Changed

- **The schedule services refuse a read-only device (#298).** They would otherwise write their default register, whose meaning is unknown on the Solo 25. Other devices are not affected.

## [2.91.1] - 2026-12-07

### Fixed

- **No more deprecation warning about `DeviceInfo.update()` on Home Assistant 2026.12 (#289).** From 2026.12 the device information of an entity is a dataclass, and the integration still updated it like a dictionary to link each device to its pool, which logged a warning for every linked device and would stop working in 2027.12. The link is now set as an attribute on 2026.12 and later, and as before on older versions. Devices stay linked to their pool as they were.

## [2.91.0] - 2026-12-06

### Added

- **Elite Connect CellGuard `DM25018810` (#267).** The unit reports the CellGuard register map, so it now resolves to the same profile as `DM25008408` instead of the generic domoticS2 catch-all: pH target c8 / measured c172, ORP target c11 / measured c177, chlorination target c4 / production c164, water c183 and salinity c185. The number entities show the targets again, and the "unverified profile" repair clears.
- **Live filtration state on the CellGuard (#262).** The profile declares c205 with c254 as fallback — `1` inside the filtration schedule, `0` outside and when the unit is switched off by hand. The filtration binary sensor is now created for those units. c20 remains the mode register: it stays `2` (AUTO) outside the schedule, so it cannot report the live state.

### Fixed

- **The pH sensor no longer reports 9.99 while the chlorinator is off (#271).** A unit that is switched off, or winterised with no flow, writes `999` into its pH register. Divided by 100 that decoded to a plausible-looking 9.99, so the sensor stayed available and kept firing pH alerts while ORP correctly went unknown. `999` is the register's "probe not measuring" sentinel: the sensor now reports unknown and never stores it as a last-known reading. Real readings are unchanged.

## [2.90.0] - 2026-12-05

### Added

- **Support for the Pro Elyo Touch heat pump (#284).** The unit reports the model `Pro Elyo Touch`; its name contains `elyo`, so it used to land on the LG Eco Elyo register map, which is wrong for it. It now has its own profile: target temperature on c13 (x10), water temperature on c20 (x10), on/off on c29 and the live compressor state on c68. C19 is no longer read as the water temperature. The climate entity exposes `off` and `heat`, follows c29 for the mode and c68 for the action, so an enabled but idle unit reports `idle` instead of `off`. Register map validated on hardware by @cefa79.

## [2.89.1] - 2026-12-05

### Fixed

- **The heat-pump preset no longer shows Smart Heating before component 14 is read (#285).** The first coordinator update of a fast startup polls no component, and the climate entity then fell back to Smart Heating with no target and no current temperature for one update, before the real preset and values arrived. An automation reacting to the preset therefore saw a change and back on every restart. The preset is now unknown until the pump has reported it; an unknown raw value still falls back to Smart Heating as before.

## [2.89.0] - 2026-11-30

### Added

- LG Eco Elyo heat pumps now offer the **Cool** and **Heat/Cool** modes, as well as Heat and Off (#266, thanks @pedroduartek). The mode follows the current preset (Smart, Boost or Silence Heating or Cooling, Smart Heat/Cool), and choosing a mode selects the matching preset before switching the pump on, keeping a Boost or Silence preset of the same direction. Swim & Fun inverter heat pumps, which use the same profile, get these modes too. Cooling has not been tested on a real unit yet.

### Changed

- Dependencies updated.

## [2.88.2] - 2026-11-09

### Fixed

- Bridged tecnoLC2 chlorinators (such as an Energy Connect published as `CC24018113.nn_1`) are now matched to the standard tecnoLC2 profile directly from their cloud thingType, instead of being reported as the generic chlorinator profile in diagnostics (#272).
- Diagnostics now state, for every device, the profile actually in use and whether it is verified.

### Changed

- Dependencies updated.

## [2.88.1] - 2026-10-29

### Fixed

- No more deprecation warning about `temperature_unit` on Home Assistant 2026.11: the climate entity now reports its unit and temperatures through the `native_*` properties, and keeps working on earlier Home Assistant versions.

### Changed

- Dependencies updated.

## [2.88.0] - 2026-09-26

### Added

- **Elite Connect Cell Guard: a salinity measurement status** (#242, #244, contributed by @jalochi).
  The Cell Guard only measures salinity while the cell is producing — its manual requires at least
  30 % production — and reports 0 when it cannot measure, which the Fluidra app then displays as
  0.0 g/L. A new status sensor says whether the salinity shown is a current reading or the last
  valid one, and why: production stopped, below the 30 % minimum, no flow, offline, or waiting for a
  new reading.

### Fixed

- **Cell Guard: the last valid salinity survives a restart.** The integration already ignored a
  zero and kept the last real salinity, but only in memory, so a Home Assistant restart while the
  cell was stopped left the sensor unknown. The last qualified reading is now kept across restarts,
  with the date of the report it came from, and only a newer report taken during production can
  replace it. With a flow alarm the value shows as unknown and the last reading stays in the
  attributes. Tested on a Cell Guard LS12 through a stop and resume of production and through a
  real loss of flow. The existing salinity entity keeps its ID, and no other model changes.

## [2.87.3] - 2026-09-25

### Fixed

- **Elite Connect Cell Guard: the pH and ORP targets no longer show the measured values** (#242,
  #243, contributed by @jalochi). These Domotic S2 chlorinators fell back to the generic chlorinator
  profile, which reads the pH setpoint back from the register that holds the measured pH. So the
  editable "pH setpoint" showed the live measurement — 9.24 where the app's target was 7.30 on one
  unit — and a change appeared to bounce back to the reading. Three Cell Guard serial prefixes
  (`DM24086706`, `DM24086206`, `DM25008408`) now have their own profiles, which keep the targets
  (pH c8, ORP c11, chlorination read on c263 and written to c4) separate from the measurements (pH
  c172, ORP c177, actual production c164). The mapping was confirmed on three units against the
  official app, including writes of the pH target and the chlorination level from Home Assistant.
  The profiles stay marked unverified until the remaining controls have been exercised.
- **Chlorinators: the `current_ph_reading` and `current_orp_reading` attributes show the
  measurement.** On the pH and ORP setpoint entities they read the target register and presented
  it as the current reading on any profile that keeps the two apart. They now read the measurement
  register, with the same scale as the pH sensor entity.

## [2.87.2] - 2026-09-14

### Fixed

- **Chlorinator: "UV lamp detected" no longer stays unknown on a unit without a lamp** (#237). The
  presence register is never reported on a lamp-less unit; an absent register is the same "no UV
  block" state as a zero mask, so the diagnostic now reports off.
- **Chlorinator: remaining boost time no longer stuck at 1 h with boost disabled** (#238). The hour
  register is not reset when a cycle ends; the countdown is now gated on the boost-mode register and
  reports 0 with boost off.

### Build

- Dependencies: `pytest-homeassistant-custom-component` bumped to 0.13.365 and the
  `home-assistant/actions` digest updated (#235, #236).

## [2.87.1] - 2026-09-11

### Fixed

- **Zodiac Z650iQ: no longer reported as cooling while it heats** (#233). The component-14 register
  was being read as a heat/cool direction — `1` (Boost) was mapped to COOL — but the Z650iQ is a
  heat-only unit: its four presets (Boost, Smart, Smart+, Eco-silence) are heating strategies, Boost
  being maximum heating power. The climate entity now takes its mode from the power register alone,
  reports `heating` whenever the unit runs (`idle` if flow is blocked) and no longer offers or writes
  the cooling modes.

### Changed

- **README: the supported backend is named correctly** (#201). The integration speaks to Fluidra Pool
  / iAquaLink+ / myFluidra (EMEA), not the Fluidra Connect Box — a separate platform with its own
  accounts and OAuth login. The Connect Box rejection is now called out in the troubleshooting table.

### Build

- pre-commit: `ruff-pre-commit` bumped to v0.16.6 (#230).

## [2.87.0] - 2026-09-08

### Added

- **Zodiac Z350iQ: the operating mode is now an entity** (#221). Boost, Silence and Smart shipped in
  2.86.4 as an attribute on the climate entity, where it was effectively invisible: attributes do not
  appear in the device view and need a template to be used in an automation. The mode now has its own
  sensor, next to the activity sensor that follows the same pattern. It stays read-only, because
  nothing establishes that the register accepts a write — its three values were confirmed by reading
  them, and the equivalent register on the Z550iQ refuses writes. A value outside those three, or a
  register that has not answered yet, reports nothing rather than inventing a mode. Available in all
  four supported languages.

## [2.86.4] - 2026-09-07

### Fixed

- **Zodiac Z350iQ: the operating mode is no longer read as a Z550iQ HVAC mode** (#221). The profile
  added in 2.86.3 borrows the Z550iQ register map, which is right for the power register, the
  running state and the temperatures — but not for component 16. On a Z550iQ that register selects
  heating, cooling or auto; on a Z350iQ, whose line has no cooling at all, it selects Boost, Silence
  or Smart. So a unit running in Silence reported itself as cooling and one in Smart as heat/cool,
  and the climate entity offered cooling modes that, if picked, would have written that register and
  changed how hard the unit runs. The mode now comes from the power register alone, only off and
  heat are offered, and the Boost/Silence/Smart setting is reported as an attribute instead. It is
  deliberately not writable: its three values were established by reading them, and nothing shows
  the register accepts a write.
- **Z350iQ: every register is now confirmed on hardware** rather than inherited from the Z550iQ
  map — setpoint, water and air temperatures, running hours and the running-state values were all
  read back against the Fluidra app by the reporter. Only the temperature bounds remain inherited.

## [2.86.3] - 2026-09-07

### Fixed

- **Zodiac Z350iQ: the heat pump no longer reads permanently OFF** (#221). This model reports the
  cloud family `hpc`, which no profile claimed, so it fell through to the generic heat-pump
  fallback — and that fallback assumes component 13 carries the ON/OFF flag. On a Z350iQ c13 stays
  at 0 while the unit runs, so Home Assistant showed it off whatever the equipment was doing, its
  switch did nothing, and automations built on it stopped working. The reporter's measurements,
  taken across two separate captures on live hardware, land on the register map already shipped for
  the Z550iQ: c21 follows the ON/OFF state in both directions, and c61 returned two distinct values
  of that map's state table (11 no-flow, then 2 heating). The Z350iQ now uses that map, which also
  stops c13 being read as an on/off flag at all — the actual repair. The setpoint, already working
  because the generic profile happens to scan c15, is unchanged. Mode, water temperature, air
  temperature and running hours come from the shared map and are not yet confirmed on this model;
  each is range-checked before display, so a register that means something else here is dropped
  rather than shown as a wrong reading.

## [2.86.2] - 2026-08-31

### Fixed

- **No more `via_device` deprecation warnings on Home Assistant 2026.9.** Every start logged two
  of them, one for the pool's child devices and one for each entity's `device_info`. HA 2026.9
  replaced `via_device` — the parent's identifiers — with `via_device_id`, its registry id. The two
  keys are mutually exclusive across the versions this integration supports (the declared floor,
  2025.4.0, knows only the first; 2026.9 declares only the second, and passing both raises), so the
  key is now chosen from what the running core actually declares. Writing the id needs the pool
  device's registry id, which is kept when those devices are created and published on the
  coordinator for the entities to use. Devices stay attached to their pool either way — the older
  key remains the fallback, since a deprecation warning is a better outcome than an orphaned
  device. Verified on a live 2026.9 install and by an import sweep against the declared floor.

## [2.86.1] - 2026-08-31

### Fixed

- **A device on an unverified profile can now be diagnosed.** A device that lands on a catch-all
  profile is the one whose register map nobody knows yet, and it was the one the integration could
  say the least about: `generic_heat_pump` polls only components 0-3 and 13/14/15, so a diagnostics
  download could never carry anything else. Diagnostics now include an `unverified_devices` section
  listing, for each device resolved on a `verified=False` profile, every register the bulk endpoint
  returns, next to the profile name, the cloud's `thingType` and the registers the profile actually
  scans. The unmapped-register debug dump also follows the device now — the full dump still goes out
  once, then each register whose value moved is logged on its own line, so "toggle the feature in
  the app and compare" no longer needs a Home Assistant restart between every step. Both changes are
  read-only and neither guesses a mapping; the poll path is untouched (#221).
- **A realtime push no longer wipes the polled setpoint.** `_handle_realtime_change` rebuilt the
  component entry from scratch and the state was assigned wholesale, so a push on c9/c10/c11
  discarded the polled `desiredValue`: `pump_desired`, `auto_desired` and `speed_level_desired` read
  as unknown until the next poll restored them. The pushed state is now seeded from the stored
  component.
- **Device identification no longer serves a stale generic profile for a whole poll.** The
  identification cache key does not hold the family id, and that id can arrive after a first
  identification — the device tree may omit it while the status tree, attached later in the same
  poll, carries it. It is now checked alongside the cache key.
- **A non-finite register value degrades to unknown instead of raising.** `int(float("inf"))` raises
  `OverflowError`, which two parsers did not catch, so a cloud value of `inf` propagated out of a
  property.
- **Unanswered WebSocket PING frames.** The realtime read loop skips every non-text frame, so a PING
  from the gateway was received and dropped. `autoping` is enabled; the custom keepalive is
  unchanged.
- **Home Assistant 2026.9 compatibility.** The core device registry reworked its API: `DeviceInfo`
  no longer declares `via_device`, and `async_get_device` is deprecated because identifiers are no
  longer unique across config entries. The firmware sync moves to `async_get_device_by_identifier`,
  scoped to the integration's own config entry, behind a shim that falls back on cores predating it.
  The parent-pool link keeps writing `via_device` — accepted by the registry until HA 2027.8 — but
  from a single `link_to_pool()` helper, the one place to migrate once the declared HA floor allows
  `via_device_id`.

## [2.86.0] - 2026-08-26

### Added

- **Realtime updates, opt-in** (#210): the Fluidra cloud can now push state changes as they
  happen instead of being polled for them — a change reaches Home Assistant in about **2 seconds**
  against a full poll interval before. Enable it under the integration's **Configure** button; it
  is off by default, and polling keeps running underneath either way, so the channel only ever
  shortens the wait. Every detail of its lifecycle comes from measuring the live channel: it
  authenticates with the access token as a query parameter (an `Authorization` header is refused),
  the token is checked only when the connection opens — so nothing reconnects when it is refreshed
  — and a silent connection is dropped at exactly 600 s, hence the keepalive and the treatment of
  an abrupt close as routine rather than an error. Pushed changes go through the very decoder the
  poll uses, so there is no second path that could drift from it.
- **UV lamp, boost countdown and filtration state on the tecnoLC2 line-up**: a UV lamp presence
  binary sensor and its running-hours counter, the boost countdown rebuilt from the hours and
  minutes registers the app itself joins, and the live state of the filtration block. Each stays
  unavailable or unknown when its register never answers, rather than reporting a made-up zero.
- **Three-speed pump select** for controllers that carry the speed on a single writable register.
  Both the read and write tables live in the device profile, so a family numbering its speeds
  differently is a profile edit rather than a code change. No profile declares it yet: the mapping
  is still unconfirmed on hardware, and this one writes.
- **Diagnostics now carry what the cloud itself declares** about each device's schedule register,
  next to the register the profile resolved and a flag saying whether the two agree (#174). One
  request when diagnostics are downloaded, never on the polling path.

### Changed

- **Devices are now recognised by Fluidra's own family identifier**, not only by their serial.
  That label ships with every device and was previously used for a single special case; it now
  scores between the product name and the generic strings the whole line-up shares, so a model
  nobody has reported yet lands on the right register map instead of a fallback that misreads it.
  Declared only where the cloud's own configuration files make the mapping unambiguous. Two
  families are deliberately left out and pinned by tests: the Z250iQ/Z260iQ pair, which is
  separated by a component signature, and the Z450/Z650iQ/Elyo family, too broad for one profile.
- **Blue Connect recognition widened** (#186, @Kal42): the family id is read from component 7 when
  the device entry does not carry it, so a unit whose serial matches neither known prefix and whose
  name says nothing now lands on the Blue Connect mapping instead of the chlorinator fallback,
  which reads its temperature, pH and ORP registers as something else. The Gold gains its own
  `QX…` serial prefix, keeping it apart from the Silver without the two competing on the family
  label they share.
- **The unmapped-register debug line now names the device's family id**, which is what identifies
  an unreported model. It is the line users paste into issues, and it previously gave register
  numbers with nothing to attach them to.

## [2.85.1] - 2026-08-25

### Fixed

- **Pump and chlorinator schedule times now release their edited value.** On the pump/chlorinator
  `time` entities, `native_value` returned the optimistic value directly and never reached
  `_optimistic_or`, so neither release condition (device echo, hold expiry) ever ran: an edit that
  failed or was refused kept masking the value shown by the Fluidra app until a restart (#219).
- **A refused schedule write no longer destroys the composition base of the next one.** A rejected
  PUT (HTTP != 200) or a transport failure discarded the register's pending-write base along with
  the verifier entry; since a refused write changes nothing on the device, that base is still the
  right one to compose on — dropping it sent the next edit back to the poll cache, which inside the
  confirmation window still reports the pre-write list, reopening the stale-field overwrite fixed in
  #218 on real hardware.

## [2.85.0] - 2026-08-25

### Added

- **The AstralPool Command Connect cabinet can now be scheduled from Home Assistant** (#210,
  @efgonzalez): the filtration pump (register c35) and the pool lights (c36) each gain a
  schedule entity on the `time` platform, written through the same `set_schedule` service as
  every other scheduler — a new optional `component_id` field targets the cabinet registers
  instead of the default one. The wire format follows what @efgonzalez verified against his
  unit from captures of the official app: CRON `mm HH * * 0-6` in local time, no state field
  ever sent, an empty list clears the slot, and every write is re-read afterwards because
  HTTP 200 alone is not proof — the same post-write verification every other schedule path in
  this integration goes through. The c16 register stays read-only, exposed as a diagnostic.
  As everywhere else, these are armed windows, not guaranteed stops.

### Fixed

- **Editing a Command Connect schedule time no longer snaps back — or worse, corrupts the slot.**
  The edited value used to be released three seconds after the write, while the cabinet takes five
  to ten seconds to report the change back, so the refresh that followed always read the pre-write
  value and put it straight back into the UI; and because every write recomposed the register's
  whole slot list from the poll cache, two edits inside that window each re-sent a stale value for
  the field they were not editing — which is how @efgonzalez ended up with endTime holding the old
  startTime, an inverted window the cabinet then actually armed. The edited value now survives
  until the device echoes the new time (with a hard cap so a dead device cannot freeze the field),
  writes compose on the last-sent list instead of the stale poll cache, and composing plus writing
  runs under one lock per device and register, so two quick edits can no longer overwrite each
  other (Issue #210).
- **A bridged heat pump is no longer identified as a chlorinator** (#216, @vicsol00-collab): on one
  Fluidra account carrying both an AstralPool Elite Connect LS chlorinator and a Zodiac PX50 heat
  pump, only the chlorinator produced entities — the PX50 had no climate entity at all. Both devices
  are bridged and share the `nn` protocol marker in their cloud ids (`*.nn_*`), and the chlorinator
  catch-all profile listed that marker among its identifier patterns, scoring enough points on the
  heat pump to outrank every heat-pump profile. That marker says how a device reaches the cloud, not
  what it is, so no profile claims it any more; model-specific profiles no longer lean on a family
  match they never needed either. The PX50 now resolves to the generic heat-pump behaviour with a
  working climate entity, and since its exact register map is still unverified, the existing
  unverified-profile repair issue asks its owner for a diagnostics dump. The Elite Connect LS keeps
  resolving exactly as before.

## [2.84.0] - 2026-08-23

### Added

- **Zodiac Freedom Lite robotic cleaner support** (#212, @MDBENNANI): a new `robot`
  device type matched on `NLX*` serials and the model name, with a real Home Assistant
  **battery sensor (%)** (register c26) and an **automatic-schedule days sensor**
  (c25, day-name strings shown in week order). Only the two registers the reporter
  confirmed from a live coordinator dump are mapped — the rest stay in the
  unmapped-register debug log until someone correlates them with an app toggle.

- **AstralPool Command Connect cabinet** (#210, @efgonzalez): the `Cabinets` family now
  classifies as a cabinet instead of falling through to `unknown` and producing no
  entities. One API device exposes **four independent switches**: filtration pump
  on/off (c13) + auto mode (c15), pool lights on/off (c24) + auto mode (c26), mapped
  and verified in both directions on real hardware by the reporter. ⚠ This cabinet
  silently ignores integer writes, so every control goes through boolean write paths;
  profiles can also declare their own extra toggles via the new `toggle_switches`
  feature. Unclassified devices now log their `(family, name)` pair at debug level,
  as requested in the issue.

- **Heat-pump activity sensor** (#211): every heat pump gains an enum sensor reporting
  `off` / `idle` / `heating` / `cooling`, driven by the same per-family logic as the
  climate entity's HVAC action (including the Smart Heat+Cool ±2 °C deadband
  inference), so graphing when the unit actually runs no longer requires reading the
  climate entity. Pump activity sensors are unchanged.

## [2.83.0] - 2026-08-21

### Added

- **Actual chlorination % on the Zodiac GenSalt OE iQ Evo** (tecnoLC2, Issue #207): the
  `cc25051112` profile — which also covers serials `CC26009948*` — now exposes the
  `chlorination_actual` sensor on register **c154**, the real cell-output percentage that
  falls to 0 once the ORP target is reached, distinct from the c10 setpoint. c154 had never
  been scanned for this unit, so it could not appear in any diagnostics export either; it is
  now polled, so any mismatch against the app can be settled by a single capture (pending
  live confirmation by the reporter, @albo-yo).

### Fixed

- **pH and ORP setpoints no longer invent values when no reading exists** (#209,
  @Pep190272): on every reconnection the first refresh carried no component data yet, so
  `number.ph_setpoint` reported a fabricated 7.2 and `number.orp_setpoint` a fabricated
  700 mV until the real value arrived ~35 s later — plausible enough to skew statistics and
  mislead automations. Both entities now read `unknown` instead, matching what
  `number.heating_setpoint` already did.

## [2.82.0] - 2026-08-21

### Fixed

- **Schedules can be written to the Zodiac eXO iQ again** — the chlorination-only (c19) and
  simple-pump (c20) registers. Writes had been refused outright since v2.80.0 because the
  device stored something other than what was sent: a slot asked for 01:02–03:04 on one day
  came back as "03 02" / "00 04" on four days, and the device *acted* on the mangled result.
  @Inervo then captured the official app's PUT bodies (Issue #174), which settled it — the
  wire format differs from what the integration used to send in three ways:

  - **Days travel in mobile numbering, 1=Mon..7=Sun**, not CRON's 0..6. The integration
    converted Sunday to `0` on the way out; the app sends `7` and the backend converts when
    storing. A Monday+Sunday slot now goes out exactly as the app sends it: `"02 01 * * 1,7"`.
  - The action value travels under `desiredValue` with `operationName` alongside, not echoed
    back from the read shape.
  - No synthesised `state` — that field is added by the device, never sent by a client.

  With all three corrected, a schedule written from Home Assistant round-trips byte-for-byte
  on his unit (PR #205). Deciding which payload shape a device takes also moved: it now comes
  from the declared schedule registers — i.e. the pump type — rather than from whatever slots
  happen to be stored, because a freshly added device has no slots to learn from, which is
  what used to send the wrong shape on its very first write.

- **The variable-speed register (c21) stays refused, on purpose**: its slots also carry a
  target RPM this service cannot set, and an RPM-less slot leaves the Fluidra app unable to
  load the device at all until the pump type is changed on the unit itself. Aux registers
  (c22–c25) are not reachable through this service yet.

## [2.81.1] - 2026-08-20

### Fixed

- **The GenSalt OE iQ mode select is gone — it was writing into the ORP setpoint.** On these
  units the OFF/ON/AUTO select landed on component 20, which is not a mode register but the
  ORP target in millivolts: it read back 700, found no match in `{0, 1, 2}` and fell through
  to "Off", and picking On or Auto wrote `1` or `2` into that 700 mV setpoint before the next
  poll snapped the select back to "Off" (Issue #195). v2.79.1 already routed tecnoLC2 units to
  a profile that has no mode select, but it read the cloud's `thingType` from the device status
  tree — which is only attached on the *second* poll, well after the platforms have built their
  entities from the discovery snapshot. So the select was created anyway, on every unlisted
  tecnoLC2 serial, and survived a full uninstall/reinstall. Discovery already fetches the tree
  that carries `thingType`; it now keeps it on the device instead of discarding it, and the
  profile override reads it from there first, falling back to the status tree as before. The
  routing therefore happens before the first entity is created, for any tecnoLC2 unit the
  registry has never seen.

- **Zodiac GenSalt OE iQ pH Evo with ORP kit (CC26009948) now uses the tecnoLC2 profile that
  maps the ORP setpoint.** Its c20 reads 700 mV next to a measured c170 of 710 mV, so the
  setpoint register is genuinely live on this unit — unlike the ORP-less sibling model, where
  c20 is left unmapped (Issue #195, @albo-yo).

## [2.81.0] - 2026-08-20

### Added

- **A command the cloud accepts but never applies is now reported instead of vanishing.**
  Fluidra answers every control write with HTTP 200 and a `reportedValue` that simply echoes
  the `desiredValue` just sent — byte for byte the same response whether the device really
  changed or the cloud silently dropped the order. A read-only (viewer) account, a
  per-component ACL, a device that is offline and a schedule resetting the setpoint all look
  identical from the write path, which is why "my setpoint keeps reverting" (#133, #195) could
  only ever be described, never measured. Each accepted write is now recorded together with
  the value the device reported *before* it, then judged at the end of a later poll cycle once
  a grace period of several intervals has passed: reported value equal to the requested one is
  verified, a value moving towards the target is progressing (a setpoint climbing by steps is
  not a lost write), a value that moved elsewhere or disappeared is unknown, and a value that
  did not budge at all is a lost write — logged as a single warning for that component. The
  verdict is read from the state the poll already fetched, so it costs no extra request and it
  goes through the normal read path the echo bypasses; offline devices are skipped, since their
  components are carried over from an earlier poll and say nothing about the write. Nothing is
  ever blocked: which access levels are allowed to write is still unknown, and guessing would
  break a legitimate owner.

  Lost writes are also exported in the integration's diagnostics — the component, the value
  asked for and the value the device kept — which is what turns the report into evidence an
  issue can be answered on (Issue #133, Refs #195).

## [2.80.2] - 2026-08-19

### Changed

- **The README no longer under-sells the Z250iQ.** It still described the model as on/off,
  target temperature and current temperature only — the state it was in before v2.48.0
  (2026-07-08) promoted it to the full Z260iQ feature set. The profile has carried HVAC modes, presets,
  the no-flow alarm, running hours and the WiFi signal since then, so a Z250iQ owner reading
  the supported-devices list was told their unit does less than it does. The two profiles are
  now also locked together by a test: their entity lists and feature dicts must stay equal,
  and a Z250iQ must resolve to the Z260iQ climate behaviour. @Kal42's register-by-register
  comparison on #139 is the evidence that both models ship the same firmware; the profiles
  stay separate only for identification, never for behaviour (Issue #139, @Kal42).

  No integration code changes in this release: the profiles were already identical, only the
  documentation of them was wrong. Installing it changes nothing about how a device behaves.

## [2.80.1] - 2026-08-19

### Changed

- **The login form now says what actually went wrong instead of always blaming the password.**
  Every AWS Cognito rejection used to render as the same "check your email and password" message,
  with the real cause reachable only in a debug log nobody enables before opening an issue. The
  Cognito error type is now mapped to its own message: account not found on the EMEA servers,
  account not yet confirmed, password reset required by Fluidra, and too many attempts each get
  distinct, actionable wording in all five translation files. `NotAuthorizedException` keeps the
  generic message on purpose — Cognito returns it both for a genuinely wrong password and for an
  account absent from this user pool. Any unknown error type falls back to the same generic message
  rather than failing, and the raw Cognito response body never reaches a displayed string; it stays
  in the debug log exactly as before (Refs #201).

### Fixed

- **Schedules are now written in the exact shape the official app sends on the Zodiac eXO iQ.**
  A capture of the app's own PUT body for every eXO scheduler shows three differences the
  integration could not see before: `componentActions` carry their value under `desiredValue` (the
  device echoes reads back as `reportedValue`, and every write path re-sent that key verbatim —
  a key the backend does not consume), `operationName` is sent *alongside* `componentActions`
  rather than instead of it, and `state` is not sent at all (v2.78.5 synthesised `"state": "IDLE"`
  from the device's own reported slots; the capture shows the device adds it, the client does not).
  All three are corrected inside `fluidra_api.set_schedule`, so no write path can drift from the
  others again. The eXO chlorination write guard added in 2.80.0 stays in place: the corrected
  payload is a plausible cause of the mangling, not a verified one, and it has not been re-run on
  hardware (Issue #174, @Inervo).
- **An auxiliary output driving a colour LED no longer reads as having no schedules.** Each aux uses
  two registers, not one: `c22` for a plain on/off output and `c23` for a colour LED, `c24`/`c25`
  the same way for Aux 2. Only `c22`/`c24` were scanned. Both are scanned now and the live one is
  resolved from whichever register actually holds slots; when both do, the choice is genuinely
  ambiguous, so the pre-existing register is kept and the assigned-function label logged rather than
  guessed at. Together with `c19`-`c21` that accounts for all seven schedulers the unit declares. A
  colour slot's index is exposed as a raw `colour_index` attribute with both `colour_candidates`
  names: the two LED colour tables share neither a base nor a length (LumiPlus 0-13, Zodiac NL
  2-15) and nothing read from the device says which family an aux drives, so naming one would be
  wrong for the other (Issue #174, @Inervo).
- **Changing a schedule's mode no longer breaks the Fluidra app's ability to load the device.** The
  schedule mode select rebuilt a slot's `componentActions` from id 0 alone, dropping the target RPM
  a variable-speed slot carries under id 1 — after which the official app could not open the device
  until the pump type was changed on the unit itself. Every other action is now preserved
  (Issue #174, @Inervo).
- **An overnight schedule is now refused with an explanation instead of silently sent.** A slot is
  two CRON expressions over one day set, so a window crossing midnight has no representation; the
  service used to send an end time preceding its own start. It now raises an error naming the
  workaround — two schedules, one until 23:59 and one from 00:00 (Issue #174).

## [2.80.0] - 2026-08-17

### Changed

- **`set_schedule` now refuses to write on the Zodiac eXO iQ instead of writing a schedule the
  device alters** — verified across four hardware runs: a slot sent as 01:02-03:04 on one day is
  stored as `"03 02"` / `"00 04"` on *four* days, with the stored day set tracking the sent day
  deterministically (day *n* → `{0, n+2, n+5, n+6}`). The payload matches a slot the Fluidra app
  itself created field for field, key order included, so the shape is not the cause — the backend is
  transforming it. Since the device then *acts* on the altered schedule, running equipment at hours
  nobody chose, the service now returns an explanatory error. **Reading schedules is unaffected**:
  those created in the Fluidra app still appear correctly. Use the Fluidra app to set schedules on
  this device meanwhile (Issue #174, @Inervo).

## [2.79.2] - 2026-08-17

### Fixed

- **A pool that discovers no equipment now says why** — device discovery returned an empty list on
  any non-200 response without logging anything, so a refused request looked exactly like a pool
  that genuinely owns no equipment: `total_devices: 0`, and a log containing nothing but the
  successful authentication. The HTTP status and response body are now logged at WARNING, as is an
  unusable payload and a legitimately empty pool — the latter pointing at account-level access as
  the likely cause (Issue #196, @oskarreiners987-commits).

## [2.79.1] - 2026-08-17

### Fixed

- **GenSalt OE iQ mode select stuck on `Off`** — unknown-serial tecnoLC2 units fell to the
  generic catch-all, which reads c20 as the mode; on tecnoLC2 units c20 is the ORP setpoint
  (mV), so the select always showed `Off`. The integration now routes by the device
  `thingType` (available from the first fetch) → correct profile, no bogus mode select.
  (#195, #199)

## [2.79.0] - 2026-08-16

### Added

- **Zodiac eXO iQ: Aux 1 / Aux 2 schedule entities** — the auxiliary-output
  schedules (Aux 1 on register c22, Aux 2 on c24, up to two slots each) were
  never read because the registers were missing from the profile scan, so no
  schedule entity existed for the aux outputs (Issue #174). The registers are
  now scanned and decoded per aux, and each slot gets a start time, an end
  time and an enable switch — writing back to the correct register and
  preserving the configured windows and modes. Entities are only created for
  devices whose profile declares the feature, and an empty aux register
  leaves them unavailable rather than pretending a schedule exists.

## [2.78.7] - 2026-08-16

### Fixed

- **Stale sensor values when the chlorinator goes offline** — the `device_offline` + `last_known_at`
  staleness guard, previously only on the alarm binary_sensor, now applies to all 8 `sensor_type`
  values of `FluidraChlorinatorSensor` (ph, orp, salinity, chlorination_actual, water_temperature…).
  Value sensors now hold the last known reading instead of reporting stale/misleading values during
  a disconnect. (#194)

## [2.78.6] - 2026-08-14

### Fixed

- **Schedules including Sunday were written with an undefined day number** — the `set_schedule`
  service takes mobile-app day numbers (1=Mon..7=Sun) and wrote them straight into the CRON field,
  but CRON has no day 7: Sunday is `0`. Reading already converted the other way round; writing never
  converted back. Checked against schedules the Fluidra app itself created on an eXO iQ — a Sunday
  18:00 slot reads `"00 18 * * 0"` and an all-days 05:45 slot reads `"45 05 * * 0,1,2,3,4,5,6"`,
  both of which the service now produces exactly (Issue #174, @Inervo).

### Changed

- Schedule payload keys are now ordered as the device reports them, with `state` third rather than
  appended last, in case the backend transform is positional (Issue #174).

## [2.78.5] - 2026-08-13

### Fixed

- **`set_schedule` writes were never applied on the eXO iQ** — comparing a schedule the Fluidra app
  created against the payload the service produces showed them identical field for field, except
  that the device's own slots carry `"state": "IDLE"` and ours did not. Writes therefore sat in
  `desiredValue` unapplied. The field is now mirrored from the device rather than assumed, so only
  devices whose own schedules carry one receive it — a synthesised `state` was rejected by other
  devices back on #89. This also confirms the time and day encoding was never at fault
  (Issue #174, @Inervo).

## [2.78.4] - 2026-08-11

### Fixed

- **Salinity kept showing a reading while the pump was off** — v2.78.2 falls back to the last real
  value when the register reads 0, because chlorine production below ~40% stops the probe measuring
  while it still sits in the same water. A no-flow condition reads 0 identically but means the cell
  holds no flowing water, so the held value describes water that is no longer at the probe. The
  fallback is now suppressed while the device reports an active `FLOW` alarm, restoring the previous
  "unknown" for that case only; low production is unchanged, and a live non-zero reading always wins.
  A `no_flow` attribute exposes which case applies (Issue #193, @FoxP).
- **`set_schedule` could leave a variable-speed pump unreachable from the Fluidra app** — a VS-pump
  schedule slot carries two component actions, chlorination and the target pump speed, and the
  service only sets the first. The resulting slot had no speed, after which the app's device page
  hung on loading until the pump type was changed on the unit itself. The service now refuses that
  write with an explanatory error instead of performing it. Chlorination-only and simple-pump
  schedules are unaffected (Issue #174, @Inervo).

## [2.78.3] - 2026-08-09

### Performance

- **Faster setup on every HA restart** — the config-entry setup previously ran
  four sequential HTTP round-trips (refresh token → profile → pools → devices).
  The profile fetch and the pool/device discovery only depend on the freshly-obtained
  access token, so they now run concurrently, and per-pool device discovery is
  parallelized for multi-pool accounts. Measured on the HA dev instance:
  `config_entry_setup` drops from ~2.18s to ~1.19s (-45%).

## [2.78.2] - 2026-08-09

### Fixed

- **Enabling/disabling a schedule could bounce with an API error** — the schedule toggle echoed each
  slot back to the API verbatim, including the read-only runtime fields `state`/`endActions`. The
  Fluidra backend rejects those in a write payload (`invalid scheduleUser`, Issue #89), so toggling a
  schedule on any device failed. The write now strips them (Issue #174).
- **Zodiac eXO iQ: editing a schedule's start/end time reset its mode and shifted the days** — the
  time entities rebuilt every slot from scratch as `operationName` with a `"0"` default, so a unit
  whose schedule mode lives in `componentActions` silently lost it, and the cron day field was run
  through a 0→7 conversion on every write even though it had just been read back from the API in its
  own format. Entries are now copied verbatim and only the edited time changes, preserving the mode
  and the days (Issue #174).

## [2.78.1] - 2026-08-06

### Fixed

- **Zodiac eXO iQ: schedule entities were unavailable for anything but a simple pump** — the eXO
  keeps chlorination-only schedules on `c19`, simple-pump ones on `c20` and variable-speed ones on
  `c21`, honouring only the register that matches its configured pump. The integration always read
  `c20`. Reading "whichever register has entries" is not an option either: stale schedules survive a
  configuration change, so two registers can hold data at once with one of them dead, which would
  show a schedule the device ignores and write edits into a register nothing reads. Six captures pin
  the discriminator instead — no pump leaves `c82`/`c83` both false, a simple pump sets `c82`, a
  variable-speed pump sets `c83` — and the register now follows from those. Profiles that declare no
  such map are unaffected (Issue #174, @Inervo).

### Changed

- **Zodiac eXO iQ: six schedule slots instead of four**, matching what the app offers
  (Issue #174, @Inervo).

## [2.78.0] - 2026-08-06

### Added

- **Z250iQ / Z260iQ: `hvac_action` now reflects the live compressor state** — the action was derived
  from `c14`, which only reports the mode the unit was *set to*, so a heat pump sitting idle at its
  setpoint still showed as heating. `c75` reports what the compressor is actually doing: `0` idle,
  `16` heating, `24` cooling, confirmed on hardware by driving the unit through Boost/Silent and
  Heating/Cooling. Only those three values are trusted — a transient `8` was seen for a few seconds
  after a mode change and remains unexplained, so any other value falls through to the previous
  mode-derived behaviour, and units that never report `c75` are unaffected (Issue #139, @Kal42).

## [2.77.0] - 2026-08-06

### Added

- **Blue Connect Gold: conductivity sensor** — `c15` reports water conductivity in µS/cm. It had
  already been identified in passing while pinning salinity on #75 (`c15` ≈ 8461, which is why
  salinity is `c16`), and is now confirmed independently against the app's Information page reading
  1362 µS/cm (Issue #186, @Kal42).

### Fixed

- **Blue Connect: the ESP32 firmware version was reported as a hardware fault** — the BC3 carries
  two firmwares, nRF on `c3` and ESP32 on `c4`, both shown on the app's Information page. `c4` fell
  through to the standard layout's `hardware_errors` slot, so a version string surfaced as a fault
  on the device-info sensor. It is now a `secondary_firmware` attribute (Issue #186, @Kal42).

## [2.76.0] - 2026-08-06

### Added

- **Blue Connect: WiFi signal sensor** — the BC3 reorders the info slots and the integration was
  already decoding `c0` as the RSSI, but neither the Silver nor the Gold profile declared an entity
  for it, so the value arrived with nowhere to go. Confirmed against a Blue Connect Gold dump
  reading `-67` on `c0`. Declared on both profiles, since a Gold can resolve to either depending on
  the serial it reports (Issue #186, @Kal42).

## [2.75.2] - 2026-08-06

### Fixed

- **Z250iQ WiFi signal reported unknown** — v2.75.1 made the sensor appear but it read the wrong
  register. The iQ heat pumps use a second info layout — `c0`=running hours, `c1`=RSSI, `c2`=IP
  address, `c3`=serial, `c4`=firmware — not Fluidra's standard `0`=id/`1`=parts/`2`=RSSI/`3`=firmware
  slots, so the sensor was being handed an IP string that `float()` could not parse. Confirmed by
  @Kal42's live Z250iQ register map on #139 ("c1: Wi-Fi RSSI", "c2: IP address"). The Z650iQ already
  had this layout hardcoded behind its own flag; it is now a shared `info_layout` the LF* profiles
  declare too, which also corrects their serial and firmware readings (Issue #183, @paradox37).
- **CC24018506: chlorination level, boost, pH and ORP setpoints now reach the device** (PR #185,
  @luistf76) — four write/read pairs inherited from the generic catch-all were never verified against
  real hardware. `c8` and `c11` turned out to be dead write sinks (writes landed and stayed, the
  device never consumed them) and the declared boost component did not exist on this model. All four
  now use the single component the official app reads and writes, matching the rest of the tecnoLC2
  family. `c103` was also added to the scan set: that list is exhaustive, so a mapped-but-unlisted
  register is written and never read back — the boost switch would have snapped to off after each poll.

## [2.75.1] - 2026-08-05

### Fixed

- **WiFi signal sensor now actually reaches Z250iQ units** — v2.75.0 declared the sensor only on
  the Z260iQ profile, but LF* heat pumps split across two profiles by reported name and a real
  Z250iQ resolves to its own. The entity is now declared on both. The test that let this ship
  asserted against one profile's entity list rather than following a device through identification,
  so it passed while the feature was unreachable; it now starts from a device (Issue #183,
  @paradox37).
- **CC24018506: live pH (c165) and salinity (c174) are mapped** (PR #184, @luistf76) — the earlier
  "no live pH/salinity on this bridge" conclusion compared `c165` against `c8`, itself only a
  setpoint write echo, and both registers sat outside the scan list so they never reached
  diagnostics to be checked. Live reads compared against the official app confirm both. This
  brings the profile back in line with the standard tecnoLC2 layout used by its sibling profiles.

## [2.75.0] - 2026-08-05

### Added

- **Zodiac eXO iQ: heating setpoint** — when an aux output is assigned to heating, the target
  temperature (`c43`, whole °C) is now a number entity. Proven by an isolated capture: changing
  only the setpoint in the app moved `c43` from 27 to 23, with nothing else shifting but the RSSI
  and the clock. The entity stays unavailable until `c88` reports heating as configured, since an
  aux has to be assigned to heating on the unit itself first (Issue #175, @Inervo).
- **Zodiac Z250iQ / Z260iQ: WiFi signal sensor** — the RSSI was already being decoded from `c2`
  under the standard info layout; the profile simply never exposed an entity for it. This is the
  same value Fluidra support reads in the cloud (Issue #183, @paradox37).

## [2.74.0] - 2026-08-04

### Added

- **Zodiac eXO iQ: Aux 1 / Aux 2 outputs** — each auxiliary output is now a three-state select
  (Off / On / Auto) on `c30` and `c31`. Both values were observed directly in @Inervo's captures:
  `c30` went 0 → 1 when Aux 1's light was switched on, and `c31` sat at 2 with Aux 2 on Auto,
  dropping to 0 when switched off. The eXO can wire an aux to a light, a backwash valve, heating
  or a plain relay — that assignment is made on the unit and only changes what the official app
  offers, not how the register behaves, so this stays a neutral three-state select rather than
  guessing at a light or a switch. What the output is actually wired to (`c90`/`c91`, e.g.
  `Lighting`) is exposed as an `assigned_function` attribute (Issue #175, @Inervo).

## [2.73.1] - 2026-08-03

### Fixed

- **Crash when a chlorinator reports a malformed alarm entry** (PR #182, @luistf76) — an active
  alarm whose `default` field was a truthy non-dict (a bare string, a list, a number) went
  straight through `alarm.get("default") or {}` and raised `AttributeError` on the following
  `.get()`. Such entries are now rejected before flattening. An explicit `default: None` is
  deliberately still accepted: it cannot crash, and dropping it would hide a genuinely active
  alarm just because its display strings are missing. Affected v2.72.0 and v2.73.0.

### Changed

- **Corrected the eXO iQ `c36` documentation** — it was recorded as the low-salt threshold; it is
  in fact the pump RPM setpoint, tracking 2750 → 2748 → 2413 as the pump is reconfigured. 2750 is
  the default speed, which is why it read as a static, salinity-plausible value. The conclusion it
  supported is unchanged and now proven rather than inferred: a complete 76-register dump from an
  NS25 contains no salinity-shaped value at all, so the eXO iQ correctly maps no salinity sensor
  (Issue #143, @AminShAT / Issue #175, @Inervo).

## [2.73.0] - 2026-08-03

### Added

- **Zodiac eXO iQ: Boost, Low, Freeze protection and boost countdown** — the unmapped-register
  logger paid off: @Inervo pinned each control by toggling it in the app and diffing the full
  register dump, which isolated `c46` (boost), `c45` (Low), `c48` (freeze protection) and `c51`
  (boost minutes remaining, 1438 on a fresh 24 h cycle). Boost had previously been marked
  unsupported on the eXO because the first attempt targeted `c14`, which is unreadable there and
  403s on write. Unlike the CC/tecnoLC2 units the eXO accepts boost while in AUTO, so its switch
  no longer forces the unit to ON first — which would have silently dropped the user's mode
  (Issue #175, @Inervo).

## [2.72.0] - 2026-08-03

### Added
- **Z650iQ heat pump support** (PR #180, @jheizmann) — new device profile, added and reverse-engineered
  from ~24h of live-unit captures (bulk-fetch snapshots plus Home Assistant
  history across full on/off cycles): climate entity (HVAC modes, Smart+/Smart/
  Ecosilence/Boost presets, target/water/air temperature), on/off switch,
  instantaneous power sensor (Watts), running-hours and compressor-running-hours
  sensors, a compressor-modulation sensor (percent) and a WiFi signal sensor.
  Only registers whose meaning is confirmed are polled — the rest stay visible
  through the unmapped-register debug log added in 2.71.0, for whoever decodes
  them next.

- **All active chlorinator alarms are now listed** (PR #179, @luistf76). The alarm sensor previously exposed only the first active alarm; it now also carries the complete list as an `active_alarms` attribute, so simultaneous alarms can all be identified. The existing single-alarm attributes are unchanged.

### Fixed
- **`start_pump`/`stop_pump` hardcoded component 13 as the on/off register for
  every heat pump family.** That's a live water-temperature register on the
  Z650iQ, so writing 0/1 to it silently corrupted the reading instead of
  turning the unit on/off. Both now resolve the on/off component per-family
  via a new `on_off_component` device-config feature (still defaults to
  component 13 for existing families, so no behavior changes for them).

## [2.71.1] - 2026-08-03

### Fixed
- **Schedules were being corrupted when changed from Home Assistant** (Issue #175, @Inervo). Enabling or disabling a schedule — or using the `set_schedule` action — could scramble its times, days and mode, with the damage carried back into the official Fluidra app. The integration rebuilt the whole schedule payload on every write, assuming one particular format; on equipment using a different one (such as the eXO iQ) that silently reset the mode and shifted the configured days. Toggling a schedule now changes only the on/off flag and leaves everything else exactly as the device reported it, and the `set_schedule` action writes whichever format your equipment actually uses.

## [2.71.0] - 2026-08-01

### Added
- **Easier reporting of unsupported features** (Issues #174/#175). When debug logging is enabled, the integration now lists once per device the registers your equipment reports but no profile understands, with their current values. If a feature works in the Fluidra app but is missing in Home Assistant, enabling debug logging and toggling that feature in the app makes the responsible register visible directly — much quicker than sending several diagnostics exports that can only contain the already-supported values.

## [2.70.3] - 2026-08-01

### Fixed
- **Wasted repeated requests for devices that don't support the fast component fetch** (Issue #175, @Inervo). Some accounts include virtual devices (such as a manual test-strip entry) that reject the bulk endpoint introduced in v2.66.0. The integration is meant to give up on that endpoint per device after a few failures, but the counter was shared: every other device's success reset it, so the unsupported one was retried on every single poll forever. Each device now tracks its own failures, so it falls back once and stays there while everything else keeps the faster path.

## [2.70.2] - 2026-07-31

### Fixed
- **The chlorinator alarm sensor was missing on almost every chlorinator** (PR #173, @luistf76). The sensor added in v2.70.0 was accidentally created only for the two profiles that also report cell production, so 50 of the 52 chlorinator profiles never got it. It is now created for every chlorinator, as intended.
- **An active alarm could be cleared by a failed status poll** (PR #173, @luistf76). If the cloud request that carries the alarm list failed or came back without that device, the alarm silently reset to "no alarm" instead of keeping the last known state — the same stale-data trap the sensor's offline guard already protects against. Alarms are now preserved across a failed poll, exactly like the component readings already were.

## [2.70.1] - 2026-07-30

### Fixed
- **Sensors could freeze on old values indefinitely after a network problem** (PR #172, @fredfrazao). If every component read for a device kept failing — as happened after a brief DNS outage tripped the API circuit breaker — the integration had no way to tell "nothing changed" from "everything is broken". The affected device's sensors quietly kept showing their last known values, with no error, no repair notification and no reauthentication prompt; only restarting Home Assistant recovered it (observed frozen for 6+ hours). Repeated empty reads for a device are now treated as the failure they are, so the usual connection warning appears instead of stale data pretending to be current.

## [2.70.0] - 2026-07-29

### Added
- **Chlorinator alarm sensor** (Issue #163, PR #170, @luistf76) — the alarms Fluidra's cloud reports for a chlorinator (e.g. a stopped pH pump) were only visible in the official app. They now appear as a problem sensor, with the error code and description as attributes. It deliberately reports *unknown* rather than "no alarm" when the device is offline, because the cloud keeps serving a cached alarm snapshot for disconnected equipment — the last confirmed state stays available as an attribute so a dashboard can still show something useful.
- **No-flow fault sensor for Z250iQ / Z260iQ heat pumps** (Issue #139, @Kal42) — error **E03** (no water flow) was already detected but only surfaced as an attribute of the climate entity, so it couldn't trigger an automation. It now has its own problem sensor, alongside the air-temperature fault added in v2.69.0.

### Fixed
- **AstralPool Energy Connect chlorinator `CC26027341`** (PR #171, @fredfrazao) — the unit fell back to the generic profile, which read the water temperature (c172) as pH (2.59-2.60 instead of 25.9-26.0 °C) and did not surface a working ORP/salinity reading matching the app. Added to the Energy Connect tecnoLC2 profile: pH (c165), ORP (c170) and salinity (c174) now report live values matching the Fluidra app. This unit's c8 was non-blank (720), so the automatic tecnoLC2-signature detection never routed it here on its own.

## [2.69.0] - 2026-07-28

### Added
- **Air-temperature fault sensor for Z250iQ / Z260iQ heat pumps** (Issue #139, @Kal42). These units raise error **E13** when the intake air goes above ~43 °C and then refuse to run. That fault is now exposed as a problem sensor, so you can be notified instead of wondering why the pool isn't heating.

## [2.68.0] - 2026-07-28

### Added
- **Run your Victoria pump's quick functions from Home Assistant** (Issue #144, @renaatski). A new **Quick function** select lists the presets configured on the pump itself — Clean, High/Mid/Low speed, your flow-rate presets — with their targets, and selecting one starts it, exactly as the app's quick-function tiles do. The list is read from the pump, so renaming or reconfiguring a preset is reflected automatically, and the select shows which one is currently running.

## [2.67.0] - 2026-07-28

### Added
- **See which schedule is running your Victoria pump, and for how long** (Issue #144, @renaatski). While a pump runs under one of its automations, the **Activity** sensor now shows the schedule's **name**, its **target** (speed % or flow m³/h) and a **remaining-time countdown**. The pump itself publishes none of this while a schedule drives it — its setpoint registers read zero — so the integration reads the pool's automation list and matches the entry that's actually running, exactly like the official app does. Pools without schedule-driven equipment don't make the extra request.

## [2.66.0] - 2026-07-28

### Changed
- **Far fewer requests to the Fluidra cloud** (Issue #144, endpoint discovered by @renaatski). Each poll used to issue one request *per component per device* — dozens per cycle on a well-equipped pool, which is what triggered the cloud's rate limiting (HTTP 429) in the first place. The integration now fetches every component of a device in a **single request**, using the same endpoint the official app uses. Expect noticeably less traffic and fewer rate-limit hiccups, with no change to what you see in Home Assistant.
- The bulk fetch is best-effort: if it fails or returns something unexpected, that poll transparently falls back to the previous per-component reads, and after a few consecutive failures the integration stops trying it for the session. Installations whose backend doesn't support it keep working exactly as before.

## [2.65.0] - 2026-07-28

### Added
- **Victoria Smart Connect VS activity sensor** (Issue #144, @renaatski). A new **Activity** sensor reports what the pump is actually doing — including the transient **priming** and **calibration** phases it cycles through when starting — instead of those phases leaking into the speed reading. It also distinguishes a scheduled run from a manual (quick-function) one.
- **Active quick-function details.** When the pump runs a quick function or preset, the activity sensor exposes its name, mode (speed vs flow) and setpoint; for a *timed* function (e.g. Clean) it also exposes the end time and a live remaining-seconds countdown. These are deliberately hidden during a schedule-driven run, where the underlying register goes stale.

### Fixed
- **Auto toggle no longer flaps while the pump settles** (Issue #144). Victoria pumps take 15-30 s for the cloud to reflect a command, and arming the schedule kicks off a ~1 minute priming/calibration sequence. The toggle now holds the state you selected for up to 2 minutes instead of 10 seconds, so it no longer bounces through intermediate values before the pump catches up.

## [2.64.2] - 2026-07-27

### Fixed
- **Pool owner wrongly blocked as "viewer (read-only)"** (Issue #166, @HugoMontenegro). The read-only guard classified an account as viewer whenever every contract on the pool was viewer-only and the account wasn't matched in that list — but a legitimate owner whose consumer id doesn't equal `pool.owner` (multi-consumer or migrated accounts, or an unresolved user id) lands there too, with the contracts listing only the people they shared with. Because "viewer" actively blocks control commands, this locked such owners out of everything. Viewer is now only concluded from a positive per-account contract match, never inferred; an unmatched account is treated as unknown (non-blocking). Genuine viewers (whose own contract says viewer) are unaffected.

## [2.64.1] - 2026-07-27

### Fixed
- **Swim & Fun inverter heat pump not recognised** (Issue #164, PR #165, @jens3105). This unit reports the component-7 signature `BXWAB` instead of the Eco Elyo's `BXWAA`, so it missed the score bonus that selects the LG heat-pump profile and fell through to the generic pump profile — no climate entity. `BXWAB` is now recognised as an LG heat pump (its component map is identical, verified against live values), so it gets the climate entity with setpoint, presets, water temperature and the 10-40 °C range.

## [2.64.0] - 2026-07-24

### Changed
- **The Victoria Smart Connect VS profile is now verified** (Issue #144, @renaatski). On-device testing confirmed the on/off + auto-schedule control behaves correctly, so the profile is no longer a best-guess and the "device profile not verified" warning no longer appears for Victoria pumps. Direct speed control (via the pump's `/schedulers` API) and activity/telemetry polish are still being added, but the core control and readings are solid.

## [2.63.2] - 2026-07-21

### Fixed
- **Victoria auto-mode toggle wrongly showed "off" while a quick function ran** (Issue #144, @renaatski). The Auto state was read from the running-mode register (c16), which becomes `QUICK FUNCTION` / `PUMP CALIBRATION` etc. during a run — so starting a quick function made HA report Auto off even though the schedule was still armed. Auto is now read from c13 (the schedule-armed flag), matching the app.

## [2.63.1] - 2026-07-21

### Fixed
- **Boost switch missing on tecnoLC2 "Evo" chlorinators** (Issue #162, @FoxP). The shared Evo profile (Astralpool Clear Connect Evo, Zodiac Ei2 iQ Evo, IBASEL Evoflex) scanned the boost register c103 but never mapped it, so no boost switch was created even though the app exposes it. Boost (c103) is now mapped for all serials on this profile.

## [2.63.0] - 2026-07-21

### Added
- **Victoria Smart Connect VS — app-like control** (Issue #144, @renaatski). The pump is schedule-driven, so control now mirrors the native app: an **Auto-schedule toggle** and a dedicated **Stop button** (a new `button` entity) that halts the motor *without* disarming the schedule — future scheduled blocks still run. To fully park the pump (stop + disarm), turn the Auto toggle off. The speed-preset dry-contact inputs (Low/Medium/High) are exposed as diagnostic **binary sensors** so an external relay (e.g. an ice-guard interlock) can drive Home Assistant automations.

### Changed
- **The Victoria's plain on/off switch is replaced** by the Auto toggle + Stop button above. The old pump on/off switch entity will disappear after updating (you can delete the leftover entity from Settings → Entities). This matches how the pump actually behaves and fixes the earlier stop action that wrongly disarmed the schedule.

## [2.62.0] - 2026-07-21

### Added
- **Victoria Smart Connect VS speed-preset digital inputs** (Issue #144, @renaatski). The pump's physical dry-contact input terminals — Low (c29, 50 %), Medium (c28, 75 %), High (c27, 100 %) — are decoded and surfaced as attributes on the pump speed sensor. They're only active when an external relay is wired to a terminal (e.g. an ice-guard interlock), so they're attributes rather than always-off entities.

### Fixed
- **Victoria on/off toggle flipped through intermediate states** (Issue #144, @renaatski). Stopping the pump now writes only `c13=0` (disarm the scheduler), which on-device already forces the STOP / NOT-RUNNING state and cuts power — the extra `c15` write that followed was redundant and caused the toggle to bounce through several states before settling.

## [2.61.1] - 2026-07-21

### Fixed
- **Removed the always-0 "chlorination actual" sensor on Irripool iSalt** (Issue #156). The c164 register added in v2.60.0 turned out to read 0 even while the cell is actively producing (confirmed by @pierredf31-tech's dump, salinity non-zero at the same moment), so it was never the live-output value. The misleading sensor is gone; on this family, salinity rising above 0 is the real "cell is producing" signal.

## [2.61.0] - 2026-07-21

### Added
- **Victoria Smart Connect VS — on/off and auto-schedule control** (Issue #144, from @renaatski's verified write-path capture). The pump ignores the E30iQ on/off registers; control now routes through the real ones — the pump switch stops the motor (disable the auto schedule then fire the STOP trigger) and resumes it (re-enable the auto schedule), and the auto-mode switch toggles the schedule directly. Direct speed / quick-function control is the remaining piece. The profile stays *unverified* pending on-device confirmation, so please report how it behaves.

## [2.60.0] - 2026-07-21

### Added
- **Victoria Smart Connect VS — flow-rate sensor and richer state** (Issue #144, @renaatski, from a full traffic capture). New **flow rate** sensor (c25, m³/h) alongside the existing power and head sensors. The pump's hardware limits (min/max speed % on c42/c43, min/max flow m³/h on c44/c45) are now read too — kept for the upcoming write-path work. The `PRIMING` motor state now counts as running, and the `AUTO PRIMING` / `STOP` operating states are recognised.
- **Live chlorination output sensor for Irripool iSalt** (Issue #156, @pierredf31-tech). A new "chlorination actual" sensor reads the real production output (c164) — 0 when the cell is idle (ORP at target) — as opposed to the chlorination-level setpoint. Currently mapped on the Irripool iSalt profile.

## [2.59.1] - 2026-07-20

### Fixed
- **Victoria Smart Connect VS speed sensor showed "not running" while the pump was turning** (Issue #144, @renaatski). In AUTO / schedule mode the pump doesn't publish its live output % (c21 stays 0) even though it's running — the power (c22) and head (c24) telemetry confirm it turns. The speed sensor now reads a dedicated **running** state in that case instead of the misleading "not running". Pumps that do report a live % are unchanged.

## [2.59.0] - 2026-07-19

### Added
- **Zodiac Ei2 pH Evo `CC25001311` — now with ORP** (Issue #157, @Stephox68). The unit was first mapped on the pH-only Ei2 profile, but the reporter confirmed the Fluidra app shows an ORP/Redox value for it, so it carries the ORP probe. It now maps on a dedicated standard tecnoLC2 profile with ORP: pH (c165), ORP (c170), water temperature (c172), salinity (c174), pH setpoint (c16), ORP setpoint (c20), chlorination (c10) and boost (c103).

## [2.58.0] - 2026-07-19

### Added
- **Irripool iSalt `LC25029922`** (Issue #156, @pierredf31-tech) — added to the existing Irripool iSALT tecnoLC2 profile. pH now reads on c165 (7.41), ORP on c170 (687 mV), water temperature on c172 (26.1 °C — the generic profile misread it as pH 2.61), with the pH setpoint on c16, ORP setpoint on c20 and chlorination on c10, and the "unverified profile" warning clears.

### Fixed
- **Auto-detected tecnoLC2 chlorinators kept reading water temperature as pH.** A chlorinator with an unrecognised serial is first matched to the generic domoticS2 catch-all (pH on c172) and only re-routed to the correct tecnoLC2 profile (pH on c165) one poll later — after its entities were already built. Because the measurement sensors froze their component at creation and are never rebuilt, pH stayed on c172 and displayed the water temperature (e.g. 2.61 instead of 7.4) indefinitely, even after a full restart. The chlorinator sensors now resolve their component from the current profile on every read (as the pH/ORP setpoint controls already did), so the automatic tecnoLC2 detection added in v2.54.0 actually corrects the readings without a dedicated profile.

## [2.57.0] - 2026-07-18

### Added
- **Zodiac Ei2 pH Evo `CC25001311`** (Issue #157, @Stephox68) — added to the pH-only tecnoLC2 Ei2 iQ pH Evo profile. The generic profile read c172 (the water temperature, 31.9 °C) as pH → 3.19 while the app showed 7.4; the unit now reads pH on c165, water temperature on c172 and salinity on c174, with the pH setpoint on c16 and chlorination on c10, and the "unverified profile" warning clears.

## [2.56.0] - 2026-07-18

### Added
- **Victoria Smart Connect VS — read-side support** (Issue #144, @MiguelCosta; register captures by @renaatski) — the pump reports its state as *strings* on registers the numeric E30iQ layout never used, decoded from five running/stopped/flow/speed captures: c14 `RUNNING`/`NOT RUNNING`, c16 `AUTO`/`QUICK FUNCTION`, c17+c18 the target and its kind (`SPEED` % or `FLOW` m³/h), c21 the live output %. The pump and auto-mode switches now show the real state (previously always "off"), the speed sensor reads the live output % even under a schedule, and the mode/setpoint are exposed as attributes. Two new sensors surface telemetry cross-checked against the pump's local HMI: **Power** (c22, W — exact at high speed, factory performance-curve data below) and **Head** (c24, reported in cm, shown in m). The write path (start/stop, speed control from HA) is still unknown — captures of what the official app writes are welcome in Issue #144 — so the profile stays unverified and control commands are not wired yet.

## [2.55.0] - 2026-07-14

### Added
- **Astra Pool Energy Connect `CC26002143`** (Issue #153, @Squallium) — added to the AstralPool Energy Connect profile (tecnoLC2, pH + ORP). pH (c165, 7.3), ORP (c170, 706 mV), water temperature (c172, 28.8 °C — the generic profile misread it as pH 2.88) and salinity (c174) now map correctly and the "unverified profile" warning clears.

## [2.54.0] - 2026-07-14

### Added
- **Automatic detection of unknown tecnoLC2 chlorinators** — a chlorinator with an unrecognised serial that would otherwise land on the generic domoticS2 catch-all is now re-routed to the correct tecnoLC2 profile when its components give it away (c8, the domoticS2 pH setpoint, is blank and c172 sits in the water-temperature band rather than the pH band). These units get the right pH (c165), ORP (c170), water temperature (c172) and salinity (c174) registers and the "unverified profile" warning clears, without waiting for the serial to be added by hand. Recognised serials and genuine domoticS2 units are unaffected.
- **Astralpool Clear Connect `CC25060723`** (Issue #152, @ClaudeK83) — self-diagnosed as the existing Clear Connect layout; added to that verified profile.

## [2.53.0] - 2026-07-13

### Added
- **AstralPool Advance Connect support** (Issue #149, @sergielez) — the LC24025216 serial (a tecnoLC2 chlorinator) now resolves to a verified profile instead of the generic catch-all. pH (c165), ORP (c170), water temperature (c172) and salinity (c174) are mapped on the right registers instead of misreading c172 (water temperature, 28.2 °C) as pH, and chlorination control writes to c10. This also clears the "unverified device profile" repair issue for this unit.

### Changed
- CI maintenance: bumped `actions/cache` to v6, and Renovate no longer opens PRs bumping the hand-pinned `python-version` values in the workflows (the Floor compat job deliberately pins the HA floor 3.13).

## [2.52.0] - 2026-07-13

### Added
- **Zodiac/Fluidra Victoria Smart Connect VS — initial recognition** (Issue #144, @MiguelCosta) — the variable-speed Victoria pump now matches a dedicated profile (by model name) instead of the generic pump fallback. A capture taken while the pump ran at 100 % showed the standard on/off (c9) and auto (c10) registers both reading 0, so — unlike the E30iQ — this pump reports its speed and running state on other components that the narrow generic scan never fetched. This profile widens the diagnostic scan to the full pump register window (c9-c24) so the next running capture reveals the real registers; it is intentionally left **unverified** (the "device profile not verified" warning stays, and control is still the basic generic on/off) until the speed/state mapping is confirmed and wired up.

## [2.51.0] - 2026-07-12

### Added
- **Zodiac GenSalt OE iQ 20" support** (Issue #145, @Ibizagrove) — the CC26009743 serial (a tecnoLC2 chlorinator) now resolves to a verified profile instead of the generic catch-all. Chlorination control writes to the correct register (c10, fixing the "cannot set device value" error), and pH (c165), ORP (c170), water temperature (c172) and salinity (c174) are mapped on the right registers instead of misreading c172 (water temperature) as pH. This also clears the "unverified device profile" repair issue for this unit.

### Fixed
- **eXO iQ (NS25) salinity sensor no longer shows a frozen placeholder** (Issue #143, @AminShAT) — the eXO iQ exposes no live salinity over the API (the official app shows only pH/ORP/temperature and merely raises a low-salt alarm), and the register the integration read (c36) is a static low-salt threshold that stayed pinned at 2.75 g/L for days. The salinity sensor is now dropped from the NS25/eXO profile rather than reporting a value that never changes; pH, ORP and water temperature are unaffected.

## [2.50.1] - 2026-07-12

### Fixed
- **Heat/cool `hvac_action` no longer over-reports in the 1-2 °C band** (Issue #139, @Kal42) — the Smart Heat+Cool direction is inferred from the water-vs-setpoint delta, and the deadband is now ±2.0 °C instead of ±1.0 °C. A Z250iQ power-meter capture showed the compressor stays off until the water is 2 °C past the setpoint (28 °C setpoint → engages at 30 °C), so the previous ±1 °C window claimed *heating*/*cooling* a full degree before the unit actually ran. The entity now stays *idle* through the 1-2 °C band on the Z250iQ / Z260iQ / Z550iQ family.

## [2.50.0] - 2026-07-12

### Added
- **pH-only Domotic S2 chlorinator support** (Issue #144, @MiguelCosta) — the DM25028908 serial (a domoticS2 chlorinator with no ORP probe and no salt) now resolves to a verified device profile instead of the generic catch-all. Chlorination (c4 desired / c164 reported), pH setpoint (c8), pH probe (c172), water temperature (c183) and salinity (c185) are mapped on the correct registers, with ORP left unmapped since the unit has no ORP probe. Every value was cross-checked against the official app (chlorination 50 %, pH 7.4 / 7.04, water 28.7 °C). This also clears the "unverified device profile" repair issue for this unit.

## [2.49.2] - 2026-07-10

### Added
- **AstralPool Clear Connect EVO 12 support** (Issue #142, @LudovicOmarini) — the CC25059122 serial is a rebadged Energy Connect (tecnoLC2): it now resolves to the verified Energy Connect profile instead of the generic catch-all. pH moves to the live probe (c165), ORP to the calibrated register (c170, the raw c177 reads ~50 mV high), water temperature to c172 (anchored against the app: 239 → 23.9 °C, previously misread as pH 2.39) and salinity to c174. This also clears the "unverified device profile" repair issue for this unit.

## [2.49.1] - 2026-07-09

### Added
- **Neolysis Connect chlorinator support** (Issue #141, @overcraft47) — the Neolysis Connect (domoticS2 family) now resolves to a verified device profile instead of the generic catch-all: pH (c172), ORP (c177), water temperature (c183), salinity (c185), free chlorine (c178) and the chlorination level (c4 desired / c164 reported) are mapped on the correct registers, and the pH / ORP setpoint number entities read the actual targets (c8 = 7.20, c11 = 700 mV) rather than the live measurements. This also clears the "unverified device profile" repair issue for this unit — the very repair issue that surfaced the mapping in the first place.

## [2.49.0] - 2026-07-09

### Added
- **Repair issue for unrecognized device profiles** — when a device (typically a not-yet-supported chlorinator) matches a generic catch-all profile whose sensor mapping is only a best guess, Home Assistant now surfaces a repair issue guiding you to download the diagnostics and open an issue, instead of silently reporting possibly-wrong pH / ORP / temperature readings.

### Changed
- **Minimum Home Assistant version raised to 2025.4.** The integration already imported a core API (`AddConfigEntryEntitiesCallback`) that only exists since HA 2025.4, so it would in fact fail to load on the 2025.1–2025.3 range the manifest previously claimed to support. The declared floor now matches reality, and a new CI job re-checks floor compatibility on every change.
- Sensor devices now expose the firmware version (`sw_version`), consistent with the other platforms.
- Internal refactoring with no user-facing behaviour change: the heat-pump climate entity is split into per-family behaviour objects, and the per-platform entity setup is factored into a single shared helper. Verified behaviour-preserving against the full test suite.

### Security
- **Device serial numbers and pool ids are no longer exposed in diagnostics dumps.** The raw device `status` block (`status.id`, plus bridged children under `status.devices[]`) and the pool id value are now redacted like every other identifier. Diagnostics dumps shared before this release should be considered as having leaked those ids.

## [2.48.1] - 2026-07-08

### Fixed
- **`hvac_action` no longer stuck on `idle` in Smart Heat+Cool** (Issue #139 follow-up, @Kal42) — mode 2 (Smart H+C) carries no direction register, so the previous code always reported `idle` even while the unit was actively heating or cooling. The action is now inferred from the water-vs-setpoint delta with a ±1.0 °C deadband (heating below, cooling above, idle when the setpoint is satisfied) — the same approach the unit's own regulation uses. Applies to the Z260iQ family (incl. the promoted Z250iQ) and LG heat pumps; explicit heating/cooling presets and the no-flow/off guards keep priority. Heuristic until a real state register (like the Z550's c61) is identified.

## [2.48.0] - 2026-07-08

### Added
- **Viewer (read-only) pools now reject control commands with a clear error** (Issue #133, follow-up) — an owner-side diagnostics dump (@Kal42) confirmed the sharing model: the owner is identified by `pool.owner` only, and `contracts[]` lists the other accounts with `accessLevel: "viewer"`. Every control entry point (switches, selects, numbers, times, climate, light, and the `set_schedule`/`clear_schedule`/`set_preset_schedule` services) now fails fast with a translated `pool_read_only` error on confirmed-viewer pools, instead of letting the cloud fake-accept the write (HTTP 200 that never persists). Owner/shared/unknown levels are untouched.
- **Z250iQ heat pump promoted to the full Z260iQ feature set** (Issue #139, @Kal42) — a live register dump validated the complete Z260iQ layout on the Z250iQ (c0 running hours, c17 status, **c28 no-flow captured during a real no-flow**, c81/c82 setpoint bounds 7–40 °C), and the official app confirms the full Smart/Boost/Silence presets in both heating **and cooling**. The Z250iQ now gets the mode/preset select with cooling, the no-flow alarm on the climate entity, the running-hours sensor and the 7–40 °C setpoint bounds. Device identification is unchanged (LF* serial + z250/z25 name).

## [2.47.0] - 2026-07-08

### Added
- **Blue Connect Gold battery voltage sensor** (Issue #138, @Kal42) — component 19 carries the probe's battery voltage in millivolts (samples 4116/4104 mV ≈ a near-full cell on this 3.6 V-nominal probe). Exposed as a diagnostic `voltage` sensor in mV.

### Changed
- **One status fetch per pool instead of one per device** (Issue #140 follow-up) — `poll_device_status` fetched the entire pool device tree once *per device*, i.e. N identical HTTP requests per poll cycle. The coordinator now fetches the tree once per pool and distributes the per-device statuses, cutting request volume and rate-limiting pressure (cf. Issue #63).
- **HA 2026.6 deprecation fixed ahead of the 2026.12 enforcement** — the reauth and reconfigure flows no longer use `async_update_reload_and_abort` (deprecated when the integration also registers an entry update listener, as this one does for options changes). The flows now update the entry and schedule exactly one reload explicitly; behaviour is unchanged and the minimum supported HA version stays 2025.1.0.

### Fixed
- **Heat-pump entities no longer flip `unavailable` for a single poll cycle** (Issue #140, @edmondharty) — the Fluidra cloud heartbeat routinely misreports a healthy WiFi device (e.g. Z550iQ+) as disconnected for one poll, and the coordinator wrote that flag straight through, making every entity of the device unavailable for ~30 s several times a day. The offline transition is now debounced: a device is marked offline only after 2 consecutive offline reports, and recovers immediately on the first online one. Same unreliable flag already worked around for chlorinators in Issue #63.
- **Active-schedule detection now follows the Home Assistant timezone** — the pump *schedules* sensor computed its `current_schedule_*` attributes from the host's naive local clock instead of `dt_util.now()` (used everywhere else). On systems where the OS timezone differs from the HA-configured one, the currently-active schedule window could be misreported.

## [2.46.0] - 2026-07-05

### Added
- **Pool access-level awareness** (Issue #129 follow-up) — the integration now records whether the account **owns** a pool or only has **viewer** (read-only) access, exposed as the `access_level` / `read_only` attributes on the pool status sensor. A viewer account is a known trap: the Fluidra cloud accepts control writes (setpoints, switches) with an HTTP 200 that echoes the requested value but never persists it, so commands silently have no effect. When a pool is viewer-only, a clear warning is logged once at setup. (Control entities are intentionally left enabled — the permission model isn't fully known and owner accounts must keep working.)
- **Air temperature sensor for the Z250iQ heat pump** (Issue #131, @Kal42) — the Z250iQ exposes the same air-temperature register (component 67, ×0.1) as the Z260iQ, confirmed against the official app. It now gets water and air temperature sensors like the Z260iQ, without otherwise changing its behaviour (it keeps its own on/off + preset handling — no Z260 mode/no-flow/running-hours).

## [2.45.4] - 2026-07-05

### Fixed
- **AstralPool / Fluidra Energy Connect chlorinator `CC24018506`** (tecnoLC2, fw 40 — Issue #129, @luistf76). The unit fell back to the generic profile, which read c172 (water temperature, 31.5 °C) as pH and c177 (raw, uncalibrated ORP) as ORP — ~72 mV higher than the app. Dedicated profile validated register-by-register against the Fluidra app: **calibrated ORP on c170**, temperature c172, pH/ORP setpoints c16/c20, legacy chlorination c4/c164. The unit exposes no live pH-measured component (c8 only echoes the pH setpoint) and no live salinity (c185 stays 0), so those misleading sensors are no longer created, and the mode select is skipped (c20 is the ORP setpoint, not a mode register).
- **Impossible-zero guard extended to pH and salinity** (Issue #129) — a pH or salinity reading of exactly 0 (a setpoint-echo register clearing to 0, or a frozen salinity slot) now shows *unknown* instead of a physically-impossible 0.0, mirroring the existing ORP guard (Issue #111).

## [2.45.3] - 2026-07-04

### Changed
- **Region limitation documented** (Issue #91) — the integration only supports myFluidra / Fluidra Connect accounts registered in the **EMEA** region (Europe). Accounts from other regions (North America, Australia/APAC) use a different Fluidra backend and are rejected with an "invalid credentials" error even though the same login works in the official app. The config-flow login screen now states this upfront, the `invalid_auth` error mentions it as a possible cause, and the README has a dedicated note.

## [2.45.2] - 2026-07-03

### Fixed
- **Zodiac Ei2 iQ 20 pH Evo chlorinator `CC26010842`** (Issue #104, @terminator1992) — the unit fell back to the legacy generic profile, which read the water temperature (c172 = 289 → 28.9 °C) as pH *and* as the pH-setpoint read-back (pH stuck mirroring the setpoint), left salinity/temperature at 0 and exposed a non-working mode select. Dedicated pH-only tecnoLC2 profile: pH (c165), temperature (c172), salinity (c174), pH setpoint (c16), chlorination level (c10) — no ORP entities (no probe, c20 is null on this unit). The scan also polls the candidate CLE/COU production registers (c9/c13/c14/c103/c154) like the sibling Ei2 iQ Evo profile.

## [2.45.1] - 2026-07-02

### Fixed
- **Ducere 21 chlorinator `LC24008202`** (Issue #125, @onslope) — the unit fell back to the generic profile, which read the water temperature (c172) as pH. Dedicated tecnoLC2 profile (mapping supplied and validated by the reporter): pH (c165), ORP (c170), temperature (c172), salinity (c174), free chlorine (c178, probe-dependent), pH/ORP setpoints (c16/c20), boost (c103) and the cell-production register (c154) feeding the *producing* binary sensor.

## [2.45.0] - 2026-07-02

### Added
- **`connection_error` repair issue is now actually raised** — after 3 consecutive failed poll cycles (including "every pool failed to refresh" outages where entities keep their previous data), and cleared automatically on the next successful cycle. The repairs feature was previously dead code.
- **Firmware version on device pages** — `DeviceInfo.sw_version` is populated from the reported firmware and mirrored into the device registry after each successful refresh.
- Field-level help texts (`data_description`) for the login form and the `scan_interval` option, in all 5 languages.
- `ARCHITECTURE.md` developer documentation and a `[tool.coverage]` config so a plain `pytest --cov` reproduces the CI gate locally.

### Changed
- **Availability no longer defaults to offline** — entities are unavailable only when the coordinator fails, the device disappears from the cloud data, or the cloud *explicitly* reports it offline. Previously, missing connectivity info (first poll after startup, statuses without `connectivity.connected`, discovery entries without a connection type) read as offline: entities were unavailable for up to one scan interval after every restart, and some devices stayed unavailable forever.
- **Light effect select** now keeps its optimistic value until the backend confirms it (or 10 s expire) instead of snapping back between the write and the next poll; a rejected command raises `light_set_failed`. The chlorinator mode select also raises on rejection instead of silently reverting.
- **`control_status` attribute of the pump speed select** now uses the stable tokens `auto`/`manual` instead of hardcoded French sentences (attribute values are not translatable; update your automations if they matched the old strings).
- **Pump speed select stays readable in auto mode** — it previously flipped to *Unavailable* whenever auto mode drove the pump. It now keeps reporting the effective speed (derived from schedules) with the `mdi:autorenew` icon; a manual change while auto mode is active raises a clear "disable auto mode first" error instead of a greyed-out control.
- **Uniform error feedback on every control entity** — pump/auto-mode/schedule switches, chlorinator schedule-speed select and all number entities now raise a translated `HomeAssistantError` when the Fluidra API fails or rejects a command (several of them previously failed silently).
- Options flow modernized: `NumberSelector` for `scan_interval`, zero-arg `OptionsFlow` pattern.
- Auth client hardening: the token-refresh call now sends the app `User-Agent` (it was the only Cognito call without it), and parallel 401s no longer trigger duplicate Cognito refreshes (double-checked locking).
- The 23 strictly-identical tecnoLC2 chlorinator profiles are generated by a factory (registry content proven byte-identical; adding a new model is now a 5-line change).
- HACS minimum Home Assistant raised to 2025.1.0 — the integration uses 2024.11+ config-flow APIs that would crash on the previously advertised 2024.4 floor.
- README: Quality Scale badge finally says Platinum (true since v2.43.0); Gre HPGIC and Blue Connect Gold added to the supported devices list.

### Fixed
- Running-hours sensor now has `device_class: duration`; ORP entities use the typed millivolt unit.
- The devcontainer referenced a `requirements_dev.txt` that never existed (failure silently masked) — it now installs `requirements_test.txt`.

### Removed
- Dead code swept across the integration: 5 unused API client methods, the never-raised `FluidraRateLimitError`, the never-consumed `id_token` storage, ~24 unused constants, the never-read `skip_ph_orp`/`mode_control` feature flags, and the `offline_device`/`firmware_update` repair helpers that could never fire.

## [2.44.2] - 2026-07-01

### Fixed
- **AstralPool Clear Connect chlorinator `CC25011632`** (Issue #123, @josgaming) — the unit fell back to the generic profile whose legacy layout both mis-read the sensors (c172 = 263 shown as pH 2.63 instead of 26.3 °C) and shared component IDs between setpoint read-back and measurement (pH setpoint and pH sensor both on c172, ORP both on c177), so moving the "Consigne pH/ORP" slider overwrote the measured pH/ORP values. Added a dedicated tecnoLC2 profile with setpoints on c16/c20 — distinct from the c165/c170 measurements — so the collision is gone and pH (c165), ORP (c170), temperature (c172) and salinity (c174) read correctly.

## [2.44.1] - 2026-06-30

### Fixed
- **AstralPool Energy Connect chlorinator `CC25017029`** (Issue #121, @luiscosta1979) — the unit fell back to the generic profile, which read the water temperature (c172 = 254) as pH (2.54 instead of 25.4 °C, confirmed by the API `status_data.waterTemperature`) and left the temperature entity at 0 (generic c183 reads 0). Added to the Energy Connect tecnoLC2 profile so pH (c165), ORP (c170), temperature (c172) and salinity (c174) all match the Fluidra app.

## [2.44.0] - 2026-06-30

### Added
- **Chlorinator "Producing" binary sensor** (Issue #109, @christian123125) — a new `binary_sensor.chlorinator_producing` reports whether the cell is actively producing chlorine. A resting/producing capture pair on the Clear Connect Evo 12 (`CC25019224`/`CC25009932`) confirmed component 154 is the real production register: it flips 0 (idle) → 100 (producing) with the ORP hysteresis, while the configured chlorination level (c10) stays at 100 %. Exposed with the `running` device class so it overlays cleanly on ORP history graphs.

## [2.43.6] - 2026-06-30

### Changed
- **Zodiac Ei2 iQ Evo component scan widened** (Issue #104, @crdo78) — the `cc25102423` Evo profile now also scans c9/c13/c14/c103/c154 to locate the production-mode registers. This layout has no 0/1/2 Auto/Manual/Off selector (c20 is the ORP setpoint, 750 mV); production is driven by two binary mainboard features — CLE (External Chlorine Control, a remote on/off) and COU/COV (Pool Cover, low-production mode) — which weren't polled until now. They need to appear in a fresh capture pair (toggled once ON, once OFF) before they can be mapped as binary sensors/switches. No new entity yet.

## [2.43.5] - 2026-06-29

### Changed
- **Clear Connect 12 component scan widened** (Issue #109, @christian123125) — the `CC25019224`/`CC25009932` profile now also scans c9/c103/c154 to locate the cell production-state register for a future `binary_sensor`. The resting/producing diagnostics showed no on/off flip among the currently-mapped components (c10 only ranges 50→100), so the actual-production register — not polled until now — needs to appear in a fresh capture pair before the sensor can be mapped reliably. No new entity yet.

### Fixed
- **AstralPool Energy Connect chlorinator `CC25008731`** (Issue #117, @yannickuhrig1) — the unit fell back to the generic profile, which read the water temperature (c172) as pH (2.88 instead of 28.8 °C) and left measured pH/ORP equal to their setpoints. Added to the Energy Connect tecnoLC2 profile so pH (c165), ORP (c170, calibrated), temperature (c172) and salinity (c174) all match the Fluidra app.
- **Zodiac GenSalt OE iQ pH 12 Evo chlorinator** (Issue #116, @elefantomas) — the `CC26028741` unit fell back to the generic profile, which read the water temperature (c172) as pH (3.07 instead of 30.7 °C) and missed salinity/ORP. Added to the GenSalt OE iQ profile so pH (c165), ORP (c170), temperature (c172) and salinity (c174) all match the Fluidra app.

## [2.43.4] - 2026-06-29

### Fixed
- **Zodiac eXO iQ LS ORP always 0** (Issue #111, @felisida) — the eXO iQ LS ships without an ORP probe (an optional Dual Link add-on), so component 63 stays a flat `0`. An immersed redox probe never reads exactly 0 mV, so the ORP sensor now reports "unknown" instead of a misleading `0 mV`, and surfaces a real value automatically if a probe is added later. pH, temperature and salinity are unaffected.

## [2.43.3] - 2026-06-27

### Fixed
- **Zodiac Ei2 iQ Evo chlorinator** (Issue #104, @crdo78) — the `CC25021136` Evo unit fell back to the generic profile, leaving pH and ORP "Unavailable". Added to the tecnoLC2 Evo profile so pH (c165), ORP (c170), temperature (c172) and salinity (c174) all read correctly.

## [2.43.2] - 2026-06-24

### Fixed
- **Editing a pump schedule from its entity page** (time / switch / select) no longer fails with `OVERLAP in sched` (Issue #105, @ihadx) — the schedule write no longer pads pump schedules to 8 slots with identical placeholder windows; it now sends only the configured schedules, matching the `fluidra_pool.set_schedule` service and the official app.

## [2.43.1] - 2026-06-24

### Added
- **Gre HPGIC heat pump** (Issue #92, @sterubbg) — dedicated device profile so it's recognised on its own instead of matching the LG Eco Elyo by serial coincidence (its cloud serial is LG-prefixed). ON/OFF, mode and target temperature read from the correct components, and the component scan is widened to surface the remaining sensors.

## [2.43.0] - 2026-06-24

### Added
- **Dynamic device discovery (`dynamic-devices`)** — pool devices added in the Fluidra app now appear in Home Assistant automatically on the next poll, with no reload required. Every platform (sensor, switch, select, number, time, climate, light) wires up newly-discovered devices through a coordinator listener.

### Changed
- **Reached Platinum quality scale** — with `dynamic-devices` and `stale-devices` now done (and `strict-typing` already enforced), the integration meets every Bronze→Platinum rule; `quality_scale` is bumped to `platinum`.
- **Safer stale-device cleanup (`stale-devices`)** — a removed device is purged from the registry only after it has been absent from several consecutive successful polls, so a transient partial cloud response can no longer wipe devices, entities and their history on a single hiccup.
- **Platinum `strict-typing`** — the integration passes `mypy --strict` (120 type issues resolved across 29 modules); CI enforces it via `[tool.mypy] strict = true`. Type annotations only; no runtime behaviour change.
- Test/CI stack updated to Python 3.14 and Home Assistant 2026.6.x.
- **Test coverage raised 94% → 97%** (1171 → 1268 tests); every module is ≥ 90%.
- Declared an explicit config-entry-only `CONFIG_SCHEMA`, silencing the hassfest configuration-schema warning.

### Fixed
- **Chlorinator `LC25024524` read wrong sensor values** (Issue #73, @Ausstriken) — this tecnoLC2 unit fell back to the generic profile, which read component 172 (water temperature) as pH (÷100 → 3.16). A dedicated profile now reads pH (c165), ORP (c170), temperature (c172) and salinity (c174) correctly — confirmed against the Fluidra app.

## [2.42.2] - 2026-06-19

### Fixed
- **`fluidra_pool.set_schedule` was always rejected by the Fluidra API** (Issue #89, thanks @ihadx) — the write payload didn't match the schema the official app uses. It now sends an integer `id`/`groupId` per slot and a single `startActions.operationName`, and drops the `componentToChange`, `endActions` and `state` fields the API rejected (server-side "invalid scheduleUser"). A rejected schedule write is now logged at WARNING with the HTTP status and response body, so the reason is visible in the system log by default.

## [2.42.1] - 2026-06-16

### Fixed
- **Irripool iSalt** second serial (`LC24009805`, Issue #73) — this unit reports as `LC24009805` (not `LC24013306`), so it fell back to the generic profile: it read the water temperature (c172) as pH and the temperature from c183 (= 0 °C). Added to the Irripool iSALT tecnoLC2 profile so temperature, pH, ORP, salinity and the setpoints read from the correct components.

## [2.42.0] - 2026-06-15

### Added
- **Z550iQ+ running-hours sensor** (Issue #88) — total running hours are now exposed as a sensor, read from component 60 (matches `status.totalRunningHours`).

### Fixed
- **Z550iQ+ no-flow now reads as IDLE, not OFF** (Issue #88) — when the heat pump is powered but circulation is blocked (component 61 = 11, typically an external pump is off), the climate entity reports `idle` with an explicit `no_flow` attribute instead of looking switched off.
- **Z550iQ+ preset writes no longer fail** (Issues #56, #88) — component 17 is a read-only status (its values don't match a silence/smart/boost scheme and writes return HTTP 403), so the climate entity no longer offers or writes presets for this unit. The water-flow component (18) is exposed as a diagnostic attribute pending value confirmation.

## [2.41.2] - 2026-06-15

### Fixed
- **Irrijardin iSalt chlorinator** (`LC24004804`, Issue #87) — added a dedicated tecnoLC2 profile (chlorination c10, pH setpoint c16, pH c165, temperature c172, salinity c174, ORP c170, boost c103) so it stops falling back to the generic config (which read the water temperature as pH). Same iSalt OEM cell as the Irripool iSALT; mapping verified by the reporter.

## [2.41.1] - 2026-06-15

### Fixed
- **AstralPool Energy Connect** second serial (`CC25010924`, Issue #85) — added to the existing Energy Connect tecnoLC2 profile so this pH + ORP unit stops falling back to the generic config (same model as `CC24047102`).

## [2.41.0] - 2026-06-15

### Added
- **AstralPool Energy Connect** (`CC24047102`, Issue #85) — dedicated tecnoLC2 profile (pH c165, ORP c170, temperature c172, salinity c174, chlorination c10, pH/ORP setpoints c16/c20, boost c103), validated by @Goetz67 against the Fluidra app with the pump running. The generic profile was reading the water temperature (c172) as pH.

### Fixed
- **Zodiac Ei2 iQ chlorinator** (`CC25016001`, Issue #84) — pump-running diagnostics showed the v2.40.9 mapping was wrong (c185 stayed 0 while the app showed salinity, c4 stayed 70 while the app showed 60 % chlorination) and that the narrowed component scan stopped fetching the relevant components. Salinity is now read from c174 and chlorination from c10 (standard tecnoLC2), temperature stays on the confirmed c172, and the scan is widened again.

## [2.40.9] - 2026-06-14

### Fixed
- **Zodiac Ei2 iQ chlorinator** (`CC25016001`, Issue #84) — this salt-only tecnoLC2 unit was falling back to the generic legacy profile, which read chlorination from c164 (0 instead of the real 70 % on c4) and exposed phantom pH / ORP / free-chlorine sensors (the pH was the water temperature, c172 = 28.9 °C, read as pH 2.89). It now maps to a dedicated profile: chlorination level on c4, water temperature on c172, salinity on c185, and no pH / ORP / free-chlorine sensors, setpoints, boost or mode controls. The salinity component and write path will be confirmed from a pump-running capture.

## [2.40.8] - 2026-06-13

### Fixed
- **KLINWASS chlorinator** (`LC24009904`, Issue #82, PR #83 by @Pep190272) — this tecnoLC2 unit was falling back to the generic legacy profile, which read the water temperature as pH (4.27) and mapped each sensor to its own setpoint (sensor == setpoint). It now maps to a dedicated tecnoLC2 profile (pH c165, ORP c170, temperature c172, salinity c174, chlorination c10) with distinct pH/ORP setpoints (c16 / c20).

## [2.40.7] - 2026-06-11

### Fixed
- **Zodiac GenSalt OE iQ pH 25 IVO** (`CC25051112`, Issue #80) — this tecnoLC2 variant was falling back to the generic legacy profile, which read the water temperature as pH and left chlorination / temperature / salinity at 0. It now maps to a dedicated profile (pH c165, ORP c170, temperature c172, salinity c174, chlorination c10) including the ORP setpoint on c20 that this variant exposes.
- **Astralpool Clear Connect 12** (`CC25009932`, Issue #81) — added to the Clear Connect 12 profile so ORP reads from the calibrated c170 and pH / temperature / salinity read correctly (the generic profile was reading the uncalibrated ORP and the water temperature as pH).

## [2.40.6] - 2026-06-09

### Fixed
- **IBASEL Evoflex 30 chlorinator** (`LC26033146`, Issue #73) — mapped to the tecnoLC2 "Evo" profile so pH / ORP / salinity / temperature / chlorination level and the pH/ORP setpoints read correctly (the generic profile was reading the water temperature as pH).

## [2.40.5] - 2026-06-07

### Fixed
- **Devices/entities disappearing after a restart** — the integration now retries setup when the Fluidra cloud returns no pools (it is often not ready right after a Home Assistant restart) instead of loading empty, and the coordinator no longer purges the device registry on a transient empty poll. Previously a restart could lose the pump/devices and require a second reboot.
- **Astralpool Clear Connect Evo 21** (`CC25106623`, Issue #73) — mapped to the Clear Connect Evo profile so pH / ORP / salinity / temperature read correctly.

## [2.40.4] - 2026-06-07

### Fixed
- **Spurious "circuit breaker opened" warnings** (Issue #64) — returned HTTP 5xx/429 responses no longer count as circuit-breaker failures, so a transient burst during parallel component polling no longer trips the breaker. It now opens only on real connection failures, and the warning is logged once per open instead of once per failed request in the batch.

## [2.40.3] - 2026-06-04

### Fixed
- **Astralpool Clear Connect Evo 12** (`CC25066724`, Issue #73) — moved to the Clear Connect Evo profile it actually uses, instead of the Zodiac GenSalt OE iQ profile it was mistakenly added to in v2.40.2.

## [2.40.2] - 2026-06-04

### Fixed
- **GenSalt OE iQ / Astralpool Clear Connect Evo ORP** (Issue #73) — ORP is now read from c170 (matching the Fluidra app) instead of the uncalibrated raw value on c177 (~50 mV off). Also adds the Astralpool Clear Connect Evo 12 serial `CC25066724` to the same profile.

## [2.40.1] - 2026-06-03

### Fixed
- **Blue Connect Gold salinity** (Issue #75) — the salinity sensor now reads the correct component (c16, ~5.1 g/L), instead of the conductivity raw value that the v2.40.0 best guess (c15) was showing.

## [2.40.0] - 2026-06-03

### Added
- **Zodiac Blue Connect Gold** water analyser (Issue #75) — a dedicated profile that adds a **salinity** sensor on top of the shared Blue Connect pH / ORP / temperature mapping. The Gold is matched by its product name (it shares the `BC3` thingType with the Silver but uses a `QX…` serial).

### Fixed
- **Gre SWGA40 chlorinator** (`LC24076417`, Issue #76) — mapped to the Gre SWGA (tecnoLC2, no-ORP) profile so pH / temperature / salinity / chlorination level read correctly and the spurious ORP entities are dropped (the generic profile was reading the water temperature as pH → 2.18).

## [2.39.3] - 2026-06-02

### Fixed
- **Second Zodiac GenSalt OE iQ pH 12 Evo unit** (`CC25046312`, Issue #73) — the same model carries a different cloud serial per unit, so a second reported serial is now matched to the dedicated profile. The c172 = temperature / c165 = pH / c174 = salinity / c177 = ORP mapping is confirmed by two independent device dumps.

## [2.39.2] - 2026-06-01

### Fixed
- **Zodiac GenSalt OE iQ pH 12 Evo chlorinator** (`CC25052635`, Issue #73) — the generic profile read component 172 as pH, but on this Zodiac OE iQ (tecnoLC2) model component 172 is the water temperature, so pH showed ~2.9 and temperature/salinity stayed empty. A dedicated profile now maps pH (c165), temperature (c172), salinity (c174) and ORP (c177) and scans the correct components.

## [2.39.1] - 2026-05-30

### Added
- **Localized error feedback for every device command** — heater / heat-pump / chlorinator / boost switches, pump-speed / chlorinator-mode / light-effect selects, the pH/ORP/chlorination/effect-speed numbers and the light brightness/colour now raise a translated `HomeAssistantError` when the Fluidra API call fails, instead of silently reverting or leaking a raw exception. New exception strings in all four languages (en/fr/es/pt): `pump_speed_set_failed`, `chlorinator_mode_set_failed`, `chlorinator_set_failed`, `boost_set_failed`, `heater_set_failed`, `heat_pump_set_failed`, `number_set_failed`.
- **Exhaustive test suite** — coverage raised from 66% to 94% (587 → 1160 tests): end-to-end setup/unload/services, reauth/reconfigure/MFA and options flows, climate/sensor/number/light/select/switch/time entities, platform-setup paths and API error paths.
- **CI now runs tests and type-checking** — a `Tests` job runs the full suite with a 90% coverage gate and a `Typing (mypy)` job runs a baseline (non-strict) type check, both pinned via a new `requirements_test.txt`. Previously CI only ran ruff + HACS + hassfest, so coverage and typing were unenforced.

### Changed
- **Config-flow credentials use modern selectors** — email renders an email keyboard and the password field is now masked (`TextSelector`) across the user, reauth and reconfigure steps.
- **API client closed on unload** — `async_unload_entry` now closes the API client (a no-op for the shared HA session, tidy for an owned session).
- **Coordinator typing** — `FluidraDataUpdateCoordinator` is now `DataUpdateCoordinator[dict[str, Any]]` with an explicit `_async_update_data` return type and precise generic annotations on internal helpers.
- **Quality scale** — `config-flow-test-coverage` and `test-coverage` flipped to `done` now that reauth/MFA/reconfigure flows and every platform are exercised. `dynamic-devices`, `stale-devices` and `strict-typing` remain `todo`.
- **Heat-pump & heater switches** clear their optimistic state as soon as a coordinator poll confirms it (matching the pump/chlorinator switches) and wait `SWITCH_CONFIRMATION_DELAY` before the post-command refresh, instead of pinning the UI for the full 10-second timeout.
- **Climate target temperature** optimistic value now clears on a tolerant match (±0.05 °C, absorbing decidegree quantization) or after a 5-second fallback, so a never-confirmed setpoint (panel/app change, device clamping) no longer pins the UI indefinitely.

### Fixed
- **Reconfigure with a changed email** now updates the config-entry `unique_id` to the new address (it previously kept the old one).
- **Malformed pool without an id** no longer crashes the coordinator's update (which sent the entry to retry); such pools are skipped with a warning.
- **`select.chlorinator` mode getter** no longer mutates state — the optimistic value is cleared in the coordinator-update callback, keeping `current_option` a pure read.
- **Light brightness/colour command failures** roll back the optimistic state and raise a localized error instead of leaving an unconfirmed UI state.
- **Pump/chlorinator schedule time entities** catch CRON/parsing errors (`ValueError`/`TypeError`/`KeyError`/`AttributeError`) and surface a localized error.
- **Chlorination-level number** dropped the misleading `POWER_FACTOR` device class (it is a dimensionless percentage).
- **Circuit breaker now opens on sustained HTTP outages** — a persistent 5xx/429 (retries exhausted) records a breaker failure, so the breaker can fast-fail an HTTP-level outage instead of hammering the endpoint; previously only raw network/timeout errors counted.
- **Auto-mode pump speed across midnight** — an overnight filtration schedule (e.g. 22:00→06:00) is now reported with its real speed instead of 0% for the whole night.
- **Pump schedule-mode select** raises a localized `HomeAssistantError` on a failed/ rejected write instead of swallowing it silently.
- **Light effect/scene select** surfaces a localized error on backend rejection, coerces string `reportedValue`s so the active scene resolves (no longer always “static color”), and the effect-speed number logs on a rejected write.
- **Chlorinator schedule-speed select** clears its optimistic option on early returns, so it no longer sticks on an unconfirmed value indefinitely.
- **Light `turn_on`** aggregates the brightness/colour sub-command results, so a non-exception backend rejection of a sub-command now rolls back and raises like the power command.
- **Z550iQ+ HVAC mode change** rolls the power write back off when the subsequent mode write fails, avoiding a half-applied (powered-on, wrong-mode) device state.
- **ORP setpoint** guards a non-numeric value (returns the default) instead of raising, matching the pH setpoint and chlorinator-sensor paths.
- **Chlorination level** re-clamps to the configured maximum after rounding to the device step (round-to-step could exceed the advertised max).
- **Device-registry cleanup** is now fully best-effort — a stray registry `KeyError` from a concurrently-removed device no longer fails the whole coordinator poll.
- **Heat-pump component-15 reading** preserves a legitimate reported `0` instead of falling back to the desired value.

### Removed
- Dead code: the unused `CannotConnect`/`InvalidAuth` config-flow exceptions, the never-called `_cleanup_schedule_sensor_if_empty` coordinator method, the unused discovery `confirm` step from `strings.json` and all four translations, and redundant sensor property overrides.
- Dead device-config tokens: `binary_sensor_no_flow` on the Z260iQ heat pump (no binary_sensor platform exists; no-flow is surfaced on the climate entity) and `sensor_temperature` on the generic heater (never created — no temperature source).

## [2.39.0] - 2026-05-30

### Added
- **Gre SWGA chlorinator** support (PR #71 by @Manuvilla233)
  - New `LC25050627*` config (tecnoLC2 family): chlorination level (10), pH setpoint (16), boost (103), and pH/temperature/salinity sensors (165/172/174). Mapping confirmed against the official Fluidra Pool app.

### Fixed
- **Pump auto mode now activates from standby** — a variable-speed pump in standby silently ignored the auto-mode command (the API returned 200 but the toggle snapped back off, mirroring the official app's "equipment off, turn it on to start receiving data"). `enable_auto_mode` now powers the pump on first, then enables auto mode.
- **Blue Connect device-id / signal-strength swap** (Issue #69) — the BC3 probe reorders its info components (0 = RSSI, 1 = serial, 2 = hardware UID) versus the Fluidra standard layout, which made Device Info show the signal value as the device id and vice versa. A new per-family `info_layout` flag remaps the slots for `WA*` / BC3 devices; all other devices keep the default layout.
- **Duplicate offline/connected device entries** (Issue #69) — the device-tree endpoint can return the same WiFi/BLE unit twice (an offline cloud-shadow plus a live connected entry sharing one id). Discovery now de-duplicates by device id, keeping the connected entry.

## [2.38.0] - 2026-05-29

### Added
- **Zodiac Blue Connect Silver water temperature** (Issue #69, confirmed against the Fluidra Pool app by @LykkeConsult)
  - Component 12 is now mapped as the water-temperature sensor (direct °C) on the `WA*` / thingType `BC3` probe, completing the pH (13) / ORP (14) mapping. The component scan targets 12/13/14.

### Changed
- **API client typing** — the `fluidra_api` mixins now share a typed `FluidraAPIBase` declared under `TYPE_CHECKING`, clearing all 82 mypy errors at zero runtime cost (no MRO or `__slots__` impact).
- **Entity naming aligned with Home Assistant conventions** — pump, auto-mode, chlorinator and heat-pump switches plus the climate entity now rely on `_attr_translation_key` instead of a custom `name` property. This fixes the duplicated device name in friendly names (e.g. "Heat Pump My Pool Heat Pump"); names now read as "{device} Heat Pump", "{device} Pump", etc. The bespoke "Eco Elyo" label is dropped in favour of the translated function name.

### Fixed
- **Full code-review pass — correctness issues across the integration:**
  - **Device identification** — a pump/heat-pump matched only by its declared type no longer resolves to a wrong device-specific config (e.g. `e30iq_pump`, `lg_heat_pump`); it correctly falls through to the generic config (off-by-one fallback threshold).
  - **Schedule services** — `set_schedule` / `set_preset_schedule` now target the device's real schedule component. DM24049704 chlorinator schedules were written to component 20 instead of 258 and skipped the required CRON→programs/slots conversion, so they silently failed to apply.
  - **Chlorination level** — dict-form `chlorination_level` configs (generic bridged chlorinators) no longer crash on write (`TypeError`) and read from the correct component instead of always showing 0; the UI step now matches the value actually written. Read-only probes (Blue Connect) no longer get a phantom chlorination-level slider that returns HTTP 403.
  - **Heat-pump switch** — no longer raises `IndexError` for generic heat-pump configs with empty identifier patterns.
  - **Climate `hvac_action`** — Z260iQ and LG heat pumps in a cooling mode now report `COOLING` instead of always `HEATING`.
  - **Reauth** — verifies the re-entered account matches the existing entry, preventing a silent rebind to a different Fluidra account.
  - **Bridged pumps** — variable-speed pumps behind a bridge now expose their speed-select entity; `poll_device_status` accepts the `{"devices": [...]}` response envelope so per-device connectivity stays fresh.
  - **Token refresh** — a 401 on the final HTTP retry now re-sends the refreshed request instead of failing with a misleading "after N attempts" error and wrongly tripping the circuit breaker.
  - **Silent command failures** — failed light on/off, climate setpoint, and schedule-time writes now surface a localized error instead of silently reverting.
  - **Optimistic state** — pump/auto/chlorinator switches and the light keep their optimistic value until the next poll confirms it (no more visible flip-back); light brightness/RGBW are no longer dropped before confirmation.
  - **Auto-mode pump speed** — recomputed after the full component scan so it no longer reads stale/empty schedule data.
  - **Schedule editing** — an in-progress inverted (start > end) edit no longer spuriously rejects as a ~24 h overnight overlap.
  - **Config reload** — persisting a refreshed token no longer triggers a full integration self-reload (only genuine options changes reload now).
  - **Diagnostics** — the OpenWeather `lon` coordinate is now redacted; the pool status sensor tolerates partial weather payloads without raising `KeyError`.
  - **Availability** — schedule selects, switches and time entities go unavailable when the coordinator update fails or the device is offline, instead of serving stale values.
  - Removed dead brightness / current-temperature sensor branches that never produced an entity.
- **Hassfest placeholder formatting** — exception-message placeholders are no longer wrapped in single quotes.

## [2.37.0] - 2026-05-28

### Added
- **Zodiac Blue Connect Silver support** (Issue #69, dump confirmed by @LykkeConsult)
  - New `WA*` device pattern matched as a water-analyser probe. pH (component 13, decimal direct) and ORP (component 14, mV direct) sensors are now created — both values match the Fluidra Pool app readings. Temperature mapping still pending diagnostic confirmation; the device entity surfaces only the confirmed sensors plus device info for now.
- **AstralPool Clear Connect Escalable (model 77020)** support (Issue #70, reported by @VICTOR28N)
  - New `CC25024927.nn_*` config maps the bridged child to the tecnoLC2 family (same as CC24009711 / LC25000122). Chlorination level (10), pH/ORP setpoints (16/20), and the standard 165/170/172/174 sensor quartet now expose values instead of staying at 0.

### Changed
- **Diagnostics dump redaction tightened**
  - Components 1/2/6/8 (typical serial/MAC/SKU/IP slots) now have their string `reportedValue`/`desiredValue` masked unconditionally. Device-extracted mirror fields (`part_numbers_component`, `signal_strength_component`, `comm_errors_component`, `device_id_component`) are also redacted. A defensive regex pass catches IPv4 / MAC / Fluidra serials / hardware UIDs anywhere they surface. New TO_REDACT entries: `sn`, `alias`, `bleAccessCode`, `sessionIdentifier`, `ip`/`ipAddress`. Telemetry components (pH, ORP, temperature, signal dBm) stay readable so users can keep self-debugging device mappings.
- **Exception messages now translatable** (Quality Scale Gold #17)
  - All 17 user-facing exceptions (`mfa_required`, `device_not_found`, `invalid_time_format`, `empty_schedule_days`, `unknown_preset`, the six `schedule_*_failed/rejected` + `preset_schedule_*` variants, `hvac_mode_set_failed`, `heat_pump_control_failed`, `preset_mode_set_failed`, `preset_mode_control_failed`) now use `translation_domain` + `translation_key` + `translation_placeholders`. Messages display in the user's language.
- **Services translated**
  - `set_schedule`, `clear_schedule`, `set_preset_schedule` names and field descriptions moved from `services.yaml` to `strings.json` + 4 language files (EN/FR/ES/PT). The Developer Tools UI now shows them in the user's language.
- **Code structure refactored**
  - Seven large modules (1167 to 645 lines) split into focused packages: `sensor/`, `switch/`, `select/`, `time/`, `device_registry/`, `fluidra_api/` (mixin pattern), `coordinator/`. Public imports unchanged — `from custom_components.fluidra_pool.X import Y` still works.

### Fixed
- **Missing `running_hours` translation** — the Z260iQ running-hours sensor was displaying its raw translation key.

## [2.36.0] - 2026-05-27

### Added
- **Scan interval max raised to 30 minutes** (Issue #69, requested by @EricBx33)
  - The options-flow ceiling moves from 300 s (5 min) to 1800 s (30 min), letting users match each device's natural cadence — useful for slow-measuring units like the Zodiac Blue Connect Silver (refreshes every ~20 min) and for accounts with many bridged devices who want lighter polling.

## [2.35.4] - 2026-05-27

### Fixed
- **Schedule toggles required multiple clicks** before the UI stuck
  - `FluidraScheduleEnableSwitch.async_turn_on/off` cleared the optimistic state immediately after a debounced refresh, before the new value had actually landed in coordinator data. The UI fell back to the stale value and flipped back to the previous state, so users clicked again. The optimistic state now holds until the server confirms or a 15 s safety timeout elapses.
- **Local rate-limit ceiling raised** from 30 to 90 req/min
  - The legacy 30 req/60s value left almost no headroom once polling consumed ~25 req/min, so a user toggle queued behind 20-30 s of wait time and the UI felt frozen. 90/60s leaves room for the coordinator plus interactive actions while staying well below the real Fluidra cloud limit.

## [2.35.3] - 2026-05-23

### Performance
- **Component scan no longer floods the API** (Issue #63, analysis by @baracouda57)
  - When a device config declares `specific_components`, the coordinator was *also* sweeping `range(0, components_range)` — ~25 redundant requests per device on top of the specific ones. With several bridged `*.nn_*` devices this triggered HTTP 429 rate limiting and pushed poll time to 60-70 s.
  - The full sweep is now skipped when `specific_components` exists: only device-info components (0-3) plus the specific list are scanned (~11 requests instead of ~32). Poll time drops back to a few seconds. Unknown hardware with no specific list keeps the full sweep as a discovery fallback.

## [2.35.2] - 2026-05-21

### Fixed
- **CC25019224 Clear Connect 12 G/H** — pH/ORP sensors and setpoints now exposed (Issue #66, confirmed by @alapedra)
  - The unit actually ships with pH and ORP probes (not the base model as initially assumed). Diagnostics confirmed: pH on 165 (7.21), ORP on 170 (654 mV), pH setpoint on 16, ORP setpoint on 20. Same mapping as the rest of the tecnoLC2 family.

## [2.35.1] - 2026-05-19

### Fixed
- **Diagnostics no longer redact component values** (Issue #66)
  - `_redact_component_data` was hiding every component reading (pH, ORP, temperature, salinity, …) behind `**REDACTED**`, making diagnostics dumps useless for debugging device mappings. Component values are water-quality readings / telemetry, not sensitive — they are now kept in clear text; only explicitly sensitive keys (credentials, IDs, location) remain redacted.

## [2.35.0] - 2026-05-15

### Added
- **CC25019224 — Astralpool Clear Connect 12 G/H** (tecnoLC2) chlorinator support (Issue #66, reported by @alapedra)
  - Same model as CC25064524: chlorination level on component 10, temperature on 172, salinity on 174. pH/ORP components (165/170) kept in scan for later probe additions.

## [2.34.1] - 2026-05-07

### Fixed
- **CC25064524 — Astralpool Clear Connect 12** salinity now exposed (Issue #55, confirmed by @eabin)
  - Added `salinity` sensor on component 174 (e.g. 634 → 6.34 g/L). The base model still has no pH/ORP probes, but components 165/170 stay in the scan so they surface automatically if probes are added later.

## [2.34.0] - 2026-05-07

### Added
- **CC25102423 — Astralpool Clear Connect Evo21** (tecnoLC2) chlorinator support (Issue #63, analysis by @baracouda57)
  - Mapping: pH 165 (÷100), ORP 170, temperature 172 (÷10), salinity 174 (÷100), pH setpoint 16, ORP setpoint 20
- **CC25019007 — Zodiac OE iQ 12** (tecnoLC2) preliminary support (Issue #55 follow-up)
  - Same mapping as the rest of the tecnoLC2 family; awaiting diagnostics confirmation

### Fixed
- **LC25012727 — KLINWASS MARK SALT 12 GR/H** (tecnoLC2) — finalised the sensor mapping (Issue #55, thanks @FernandoArnanz for the fresh diagnostics)
  - pH measured on 165 (e.g. 7.19), temperature on 172, salinity on 174 (e.g. 6.20 g/L). No ORP/chlorine probes on this model.
- **Bridged chlorinator sensors stuck unavailable** (Issue #63)
  - `*.nn_*` children often report `online=False` even while polling succeeds; sensor availability now keys off the presence of fresh component data instead of the `online` flag, so values surface as soon as the device responds.
- **Spurious "Circuit breaker opened" warnings** (Issue #64, reported by @flyman1664)
  - Each retry inside `_request` was bumping the failure counter, so a single transient hiccup that succeeded after 3 retries still pushed the breaker by 3. Failures are now counted at most once per request, only when all retries have been exhausted.

## [2.33.0] - 2026-04-29

### Added
- **CC25064524 — Astralpool Clear Connect 12** (tecnoLC2 minimal model) chlorinator support (Issue #55 follow-up)
  - Chlorination level on component 10, temperature on 172. No pH/ORP entities (components 13-20 are null on this model)
- **LC25012727 — KLINWASS MARK SALT 12 GR/H** (tecnoLC2) chlorinator support (Issue #55 follow-up, reported by @FernandoArnanz)
  - Chlorination level on component 10, pH setpoint on 16, temperature on 172
- Both configs scan components 165/170/174 to surface measured pH/ORP/salinity if exposed on a fresh diagnostics dump

## [2.32.0] - 2026-04-25

### Added
- **LC24026011 — IrriPool iSalt** (tecnoLC2) chlorinator support (Issue #58, reported by @rmechineau)
  - Same mapping as LC25000122: chlorination 10, pH setpoint 16, ORP setpoint 20, pH 165, ORP 170, temperature 172, salinity 174

### Fixed
- **CC24009711 Clear Connect Scalable** — measured pH/ORP/salinity wired up (Issue #55 resolved, thanks @smartincervera for the diagnostics)
  - pH measured on component 165 (e.g. 7.51), ORP measured on 170 (e.g. 657 mV), salinity on 174 (e.g. 3.27 g/L)
  - Component 16 confirmed as pH setpoint (target value)

## [2.31.4] - 2026-04-23

### Fixed
- **Zodiac Z550iQ+** preset modes disabled (Issue #56, reported by @3stradastone)
  - Component 17 is not the preset component — writing it returns HTTP 403 and the reported raw value 6 doesn't match our \[0,1,2\] mapping (likely the LG 7-value scheme on a different component)
  - Remove `preset_modes` / `preset_component` from the Z550 config so HA stops offering a control that always fails. Temperature and HVAC mode still work; presets will be re-enabled once diagnostics identify the correct component

## [2.31.3] - 2026-04-21

### Fixed
- **CC24009711 Clear Connect Scalable** ORP mapping (Issue #55 follow-up, thanks @smartincervera)
  - Component 177 isn't the measured ORP (stuck near 700 while the app shows 661)
  - Drop the wrong sensor, mark component 16 as pH setpoint (same pattern as LC25000122)
  - Widen the component scan to `[165, 170, 174, 178, 183, 185]` so the real measured pH/ORP can be discovered from a fresh diagnostics dump

## [2.31.2] - 2026-04-21

### Fixed
- **LC25000122 IrriPool iSalt** — real measured sensors wired up (Issue #53 resolved, thanks @flyman1664 for the diagnostics)
  - pH measured on component 165 (÷100, e.g. 7.31)
  - ORP measured on component 170 (mV, e.g. 727)
  - Temperature on component 172 (÷10, e.g. 18.8°C)
  - Salinity on component 174 (÷100, e.g. 5.89 g/L)
  - Same mapping as the other tecnoLC2 models (LC24013306, LC24015802)

## [2.31.1] - 2026-04-21

### Fixed
- **LC25000122 IrriPool iSalt** mapping corrected (Issue #53 follow-up, confirmed by @flyman1664)
  - Component 16 is the pH **setpoint** (not the measured value) — moving the app's pH target did update component 16 while the measured pH stayed put
  - Component 177 (= 782) is **not** the measured ORP — the app shows 733 mV; removed the sensor until the correct component is found
  - Widen the component scan to `[165, 170, 174, 177, 178, 183, 185]` to discover the real measured pH/ORP on next diagnostics dump

## [2.31.0] - 2026-04-21

### Added
- **CC24009711 — AstralPool Clear Connect Scalable 21 G/H** (tecnoLC2) chlorinator support (Issue #55, reported by @smartincervera)
  - Component mapping: chlorination 10, ORP setpoint 20, pH sensor 16 (÷100), ORP 177, temperature 172 (÷10)
  - Previously fell back to the generic `*.nn_*` config which read temperature (component 172) as pH, showing 2.36 instead of 7.50

### Fixed
- **LC25000122 IrriPool iSalt** sensor mapping (Issue #53)
  - Move component 16 from pH setpoint to pH sensor (it's actually the measured pH, 7.30)
  - Remove free_chlorine and salinity sensors — this model doesn't expose them through this API path (values stay at 0)

## [2.30.0] - 2026-04-21

### Added
- **LC25000122 — IrriPool iSalt (tecnoLC2)** chlorinator support (Issue #53, reported by @flyman1664)
  - Component mapping: chlorination level 10, pH setpoint 16 (÷100), ORP setpoint 20, ORP 177, temperature 172 (÷10), free chlorine 178, salinity 185
  - Previously fell back to the generic `*.nn_*` config, which read temperature as pH and missed the real temperature on component 172

## [2.29.0] - 2026-04-19

### Added
- **CC24000304 — Fluidra Energy Connect (basic tecnoLC2)** chlorinator support (Issue #52, reported by @Srekcah007)
  - Basic model without pH/ORP probes — `skip_ph_orp` enabled
  - Component mapping: chlorination level 164, boost 245, temperature 172 (÷10), salinity 185 (÷100)
  - Previously fell back to the generic `*.nn_*` config, which misread temperature as pH

## [2.28.0] - 2026-04-19

### Added
- **CC24042517 — AstralPool Clear Connect Evo 21g** chlorinator support (Issue #51, reported by @benoitma)
  - Full mapping for pH (component 165, ÷100), ORP (170), water temperature (172, ÷10), salinity (174, ÷100) and free chlorine (178, ÷100)
  - Chlorination level on component 10, pH/ORP setpoints on 16/20, boost mode on component 103
  - Previously fell back to the generic chlorinator config, which misread the temperature as pH

## [2.27.1] - 2026-04-18

### Fixed
- **HTTP client connection leaks and dangerous fallbacks** (`fluidra_api.py` rewrite)
  - Responses were returned without `async with`/`release()`, eventually saturating the aiohttp connection pool on long-running HA instances
  - `close()` could shut down the session shared with every other HA integration when the API was reused outside the HA lifecycle
  - `set_heat_pump_temperature` fell back to components 12/13/14/16 on failure — component 13 is the pump ON/OFF, so a retry could silently switch the heat pump off instead of adjusting the setpoint
  - A hidden `test_pool` fallback exposed a fake device in the UI when the account returned no pools
  - Tokens are now refreshed from `_request` without the call-site recursion that could loop
- **Home Assistant crash on repair flow** (`repairs.py`)
  - `connection_error` was declared `is_fixable=True` with no `async_create_fix_flow`, so clicking "Fix" in the UI raised `ValueError`
- **`FluidraHeaterSwitch` was a no-op**
  - Constructor was called with the wrong arity and `async_turn_on/off` used `hasattr(dict, "turn_on")`, which is always false
- **Entities were mutating shared coordinator data**
  - Switch, number, select and light platforms wrote optimistic state directly into `coordinator.data`, which raced with the poll cycle and bypassed state-change notifications; all optimistic state is now local
- **Retry loop ignored HTTP 429/5xx**
  - Transient server errors (503, rate limiting) are now retried with `Retry-After` honoured, instead of surfacing as "device unavailable"
- **Schedules interpreted in the wrong time zone**
  - `_calculate_auto_speed_from_schedules` used `datetime.now()` (system TZ) instead of `dt_util.now()` (HA TZ)
- **One broken pool marked every entity unavailable**
  - `_async_update_data` wrapped the whole poll in a single try/except; per-pool failures are now isolated and keep previous data

### Changed
- **`device_id` / `pool_id` URL-encoded** in every endpoint path (`fluidra_api.py`) to stop path injection through user-supplied service payloads
- **Logs redact credentials** via new `mask_email` / `mask_device_id` helpers; response bodies containing tokens are no longer echoed to the warning logs
- **Dependencies**: drop unused `PyJWT` from `manifest.json`, raise `aiohttp` floor to `3.11` to match HA Core
- **Quality Scale**: add `quality_scale.yaml` declaring the `silver` level with explicit `todo`/`exempt` annotations for the rules not yet met
- **`config_flow` exception handling** narrowed to `FluidraAuthError` / `FluidraConnectionError` / `aiohttp.ClientError` so transient errors no longer look like bad credentials

### Performance
- **`identify_device` cached** on the device dict keyed by the component-7 signature, and wildcard patterns compiled through `functools.lru_cache` — reduces per-tick work from thousands of regex matches to near-zero

### Removed
- Dead classes and no-op properties: `FluidraSpeedControl`, `FluidraPumpComponentNumber`, `entity_picture` returning `None`, duplicated `device_class = "switch"` string literals, the unused `UPDATE_INTERVAL` constant in `__init__.py`
- `_cached_device_data` / `_cached_pool_data` anti-pattern on the sensor base class

### Translations
- **MFA step** and `invalid_mfa_code` error added to `en.json`, `es.json`, `pt.json` (previously only French was complete; other locales showed the raw keys when MFA was required)

## [2.27.0] - 2026-04-17

### Added
- **LC25007119 chlorinator support** (PR #49 by @keltakmaster)
  - Same mappings as other LC models (pH, ORP, temperature, salinity)

### Changed
- Removed EXO debug scan and component log dump (Issue #39 — investigation complete, cover mode not exposed by Fluidra API)
- CI: bump `softprops/action-gh-release` from v2 to v3 (Node 24)

## [2.26.2] - 2026-04-14

### Fixed
- **No more reauth prompts on transient network errors** (Issue #29)
  - DNS timeouts, Cognito unreachable, or short internet outages (Starlink micro-outages, etc.) were incorrectly triggering the reauth prompt
  - Connection errors (`FluidraConnectionError`, `FluidraCircuitBreakerError`) now propagate as `UpdateFailed` so the coordinator simply retries on the next polling cycle
  - Reauth flow is now only triggered for actual auth failures (invalid credentials, MFA required)

## [2.26.1] - 2026-04-13

### Changed
- **Debug scan for EXO chlorinators** (Issue #39)
  - Extended component scan to 0-200 on NS25 EXO devices
  - Added WARNING log dumping all non-null components per polling cycle
  - Temporary diagnostic release to find the "actual production" component for cover mode detection

## [2.26.0] - 2026-04-12

### Added
- **MFA / 2FA authentication support** (PR #43 by @PhilJung)
  - Handles Cognito MFA challenges (SOFTWARE_TOKEN_MFA, SMS_MFA)
  - New MFA verification step in config flow with translated UI (EN/FR)
  - Persists refresh token in config entry data to bypass MFA on HA restart
- **LC24015802 iSALT 7 chlorinator support** (PR #44 by @PhilJung)
  - Bridged tecnoLC2 device with full pH/ORP/temp/salinity sensors
- **CC24041107 chlorinator support** (Issue #36 reported by @StenGarny)
  - Added to the Energy Connect bridged chlorinator family

## [2.25.1] - 2026-04-11

### Fixed
- **Token refresh loop causing reauthentication** (Issue #29)
  - Fluidra Cognito returns short-lived tokens (ExpiresIn=300s)
  - Fixed 300s safety margin made tokens expire immediately, triggering ~50 refreshes per polling cycle (3722 in a single user log)
  - Use adaptive margin: `min(300, max(30, expires_in // 10))` → 30s for short tokens, 300s for long tokens
  - Add `asyncio.Lock` with double-check pattern to serialize concurrent refresh attempts from parallel requests

## [2.25.0] - 2026-04-10

### Added
- **Full Zodiac Z260iQ feature exposure** (PR #42 by @h3nnes)
  - Air temperature sensor (c67) now properly exposed as HA entity
  - Running hours sensor (c0) with TOTAL_INCREASING state class
  - No-flow alarm state tracking (c28)
  - HVAC mode control via c13 (ON/OFF) + c14 (mode/preset)
  - Heat/Cool/Heat+Cool modes with proper preset preservation
  - Custom temperature range (7-40°C, 1°C step)
  - BXWAD component 7 signature check to differentiate from Z250iQ (both use LF* prefix)

## [2.24.0] - 2026-04-08

### Added
- **Zodiac Z260iQ heat pump support** (Issue #41)
  - Combined mode/preset via c14 (smart/boost/silence × heat/cool/auto)
  - Air temperature sensor via generic `air_temp_component` handling
  - Status c17, no flow alarm c28

### Fixed
- **Detailed auth logging** for diagnosing reauthentication issues (Issue #29)
  - Logs token expiration, refresh attempts, re-auth fallback, and exact failure reason
  - Helps users provide actionable debug data

## [2.23.0] - 2026-03-27

### Added
- **CC24054221 Energy Connect bridged chlorinator support** (Issue #36 by @cortalys)
  - ON/OFF control via c0, pH setpoint c157 (÷10), salinity c160 (÷1000)
  - Custom sensor divisors for non-standard component formats

### Fixed
- **Auto-retry with token refresh on HTTP 401** — when token expires mid-polling during parallel requests, each request now automatically refreshes the token and retries once instead of failing silently
- **Chlorinator ON/OFF switch** reads state from `on_off_component` (device-specific) instead of always using c9

## [2.22.0] - 2026-03-19

### Added
- **CC24058902 chlorinator support** (Issue #35 by @Enkil13)
  - pH, ORP (c177), free chlorine (c178), temperature, salinity sensors

### Changed
- Add `PARALLEL_UPDATES = 0` to all 7 entity platforms (coordinator-based optimization)

### Fixed
- Config flow tests now mock `_cognito_initial_auth` instead of `authenticate` (119/119 tests pass)

## [2.21.0] - 2026-03-17

### Added
- **CC24017504 chlorinator support** (PR #34 by @Profusio83)
  - Energy Connect tecnoLC2 with pH/ORP probes
  - Same component mappings as CC24068402

## [2.20.0] - 2026-03-17

### Added
- **CC24068402 Energy Connect chlorinator support** (Issue #33)
  - AstralPool Energy Connect (tecnoLC2 with pH/ORP probes)
  - pH, ORP, temperature, salinity, chlorination actual sensors
  - Correct component mappings (c165, c170, c172, c174, c154)

## [2.19.1] - 2026-03-16

### Fixed
- **Boost switch unavailable for chlorinators without mode select** (Issue #25)
  - Boost switch was always marked `unavailable` for devices with `skip_mode_select` (CC24042711, CC25005502, all LC models) because mode component c20 was null
  - Skip unnecessary mode ON command before activating boost on these devices

## [2.19.0] - 2026-03-14

### Added
- **LC24013306 Irripool iSALT chlorinator support** (Issue #31)
  - pH, ORP, temperature, salinity sensors with correct component mappings

### Fixed
- **Diagnostics 500 Internal Server Error** — removed reference to non-existent `_optimistic_entities` attribute that caused diagnostics download to fail

## [2.18.0] - 2026-03-08

### Added
- **LC24056317 Gre chlorinator support** (Issue #28)
  - Gre chlorinator (I.D. Electroquimica/Fluidra) device config
  - pH, temperature, salinity sensors (no ORP on this model)
  - User-tested and validated

### Fixed
- **Token refresh fallback to full re-authentication** (Issue #29)
  - When Cognito refresh token expires (~30 days), the integration now re-authenticates with stored credentials instead of showing a reauth prompt
  - Reauth flow now tests only Cognito auth, preventing false "invalid credentials" errors from transient API issues
  - Better logging for token refresh failures

### Changed
- Updated codeowner and documentation URLs

## [2.17.0] - 2026-03-03

### Added
- **CC24042711 tecnoLC2 chlorinator support** (Issue #25)
  - AstralPool Clear Connect non-scalable device config
  - Correct temperature mapping (c172 instead of c183)
  - Correct salinity mapping (c174 instead of c185)
  - No pH/ORP sensors (device has no probes)
  - Chlorination actual production sensor (c154)

## [2.16.0] - 2026-02-26

### Added
- **EXO iQ35 schedule output select** — schedule selects now show hardware outputs (Pump/Aux 1/Aux 2) instead of speed levels for EXO chlorinators
  - Detects `schedule_output_type` from device config to adapt options, read and write logic
  - Supports both `componentActions` (EXO) and `operationName` (DM) API formats
  - Translations in EN, FR, ES, PT

### Changed
- GitHub release workflow now uses CHANGELOG.md as release notes source

## [2.15.0] - 2026-02-26

### Added
- **Zodiac EXO iQ35 chlorinator** (NS25*) full support (Issue #24)
  - Device detection for WiFi-direct chlorinators (NS25* pattern)
  - Component mappings: pH, ORP, temperature, salinity, schedules
  - Chlorinator ON/OFF switch via `on_off_component`
  - Dynamic chlorination level range (0-10 for EXO vs 0-100% for CC*)
  - Custom sensor divisors (salinity in mg/L)
- 122 new tests (was 4): api_resilience, device_registry, config_flow, coordinator, base entities

### Changed
- **Full i18n refactoring** — all sensor names and states now use HA's built-in translation system
  - Removed hardcoded `name` properties and French strings from all sensor classes
  - Added `_attr_translation_key` + `_attr_has_entity_name = True` on all sensors
  - Converted `speed_mode`, `pool_status`, `water_quality`, `device_info` sensors to `SensorDeviceClass.ENUM` with translated states
  - Converted schedule sensor from text to numeric (returns count as `int`)
  - Added translation keys for all 6 chlorinator sensors
  - Converted `device_info` dicts to `DeviceInfo` objects across sensor, entity, and chlorinator classes
- **Code quality refactoring**
  - Created base entity classes (`entity.py`) to eliminate duplication across 6 platform files
  - Extracted `api_resilience.py` from `fluidra_api.py` (circuit breaker, rate limiter, exceptions)
  - Centralized scattered constants in `const.py` (LG presets, LumiPlus IDs)
  - Fixed 34 bare `except Exception: pass` patterns with specific exceptions and debug logging
  - Fixed `ConfigEntryAuthFailed` being swallowed by generic except in coordinator (broke reauth flow)
- Complete Spanish (es.json) and Portuguese (pt.json) translations synchronized with all 136 translation keys

### Fixed
- Chlorinator switch `unique_id` collision — added unique suffix
- Hassfest validation: lowercase schedule speed state keys (`S1`→`s1`, `S2`→`s2`, `S3`→`s3`)
- Coordinator component 20 handling for chlorinator schedule lists

## [2.14.2] - 2025-02-03

### Fixed
- Add support for LC24019518 chlorinator (Issue #21)

### Changed
- Pre-commit autoupdate

## [2.14.1] - 2025-01-23

### Fixed
- Duplicate URL parameter in API component control request
- API session not closed after credential test in config flow
- Python 3.11+ compatibility (TypeAlias instead of `type` keyword)
- Private attribute access (`api._pools` → `api.cached_pools`)
- Dead code in exception handlers
- Missing `CoordinatorEntity` import at runtime
- Unused variables in sensor and select platforms
- Service response key alignment with schema

## [2.14.0] - 2025-01-22

### Added
- Platinum Level - Full Home Assistant Quality Scale compliance
- Circuit breaker pattern (5 failures → 5 min pause)
- Rate limiting with sliding window
- Retry with exponential backoff and jitter
- `py.typed` marker for strict typing support
- `SupportsResponse.OPTIONAL` on all services for automation responses
- `__slots__` on all entity classes for memory optimization
- `logbook.py` for event descriptions
- `.devcontainer/` for instant development setup
- `async_migrate_entry` for future config migrations
- Complete CI/CD pipeline (hassfest, HACS, releases)
- MIT License

### Changed
- Upgraded to `runtime_data` pattern
- Services now return `ServiceResponse` with success/error info
- Minimum Home Assistant version: 2024.4.0
- Improved startup performance (non-blocking first refresh)
- Extracted timing constants for maintainability
- Moved inline imports to module level

### Fixed
- `hacs.json` iot_class alignment with manifest
- Removed invalid `zeroconf`/`ssdp` discovery (cloud-only API)
- `_format_cron_time_chlorinator` method in base class

## [2.13.0] - 2025-01-19

### Added
- Gold Level - Reconfigure flow for credential updates
- Options flow for configurable scan interval
- Reauth flow for expired tokens
- Diagnostics with proper data redaction
- Repair issues for offline devices and firmware updates

### Changed
- Config flow now uses `async_update_reload_and_abort`
- Options listener reloads integration on change

## [2.12.0] - 2025-01-17

### Added
- Z550iQ+ heat pump full support (heating/cooling modes)
- LumiPlus Connect RGBW light control
- DM24049704 chlorinator schedule support
- Spanish translation (es.json)

### Fixed
- Remove invalid 'state' key from strings.json (hassfest)
- Add LE* pattern for E30iQ pumps (device LE24500883)
- Sync strings.json with fr.json, add missing keys and state translations
- Add missing domains to hacs.json (climate, time, light)

## [2.11.0] - 2024-12

### Added
- Z550iQ+ heat pump support with preset modes
- Optimistic updates for chlorinator schedule entities

### Fixed
- Switch optimistic updates and error handling

## [2.10.4] - 2024-12

### Added
- Schedule speed control for DM24049704 chlorinator
- Support for DM24049704 Domotic S2 chlorinator (SheepPool)

### Fixed
- DM24049704 schedule API format to match official app
- DM24049704 real-time updates
- Schedule time parsing for CRON and numeric formats

## [2.9.0] - 2024-11

### Added
- Support for CC25005502 chlorinator model (Issue #15)
- Support for CC25013923 chlorinator model (Issue #14)
- LumiPlus Connect effect/scene selector (component 18)
- LumiPlus Connect scheduler support (component 40)
- LumiPlus effect speed slider (1-8)

### Fixed
- Light schedule entities - use DeviceIdentifier
- Light effect selector and add optimistic state for light control
- Exclude pump select entities from light devices
- Only create light schedule entities for existing schedules

## [2.8.0] - 2024-11

### Added
- LumiPlus Connect RGBW light support

## [2.7.0] - 2024-10

### Changed
- Clean up repository and switch README to English
- Add development tooling and documentation

## [2.6.0] - 2024-10

### Added
- Ruff linting and code formatting

## [2.5.54] - 2024-10

### Fixed
- IndentationError issues in number.py and time.py
- IndentationError in __init__.py

## [2.5.52] - 2024-10

### Added
- Support for CC24018202 chlorinator model
- Support for CC25002928 chlorinator (Energy Connect 21 Scalable)

### Changed
- Clean up excessive logging - reduce logs by 98%

### Fixed
- CC24033907 sensor component mappings
- Remove free chlorine sensor from CC25002928

## [2.5.47] - 2024-09

### Added
- Support for CC24021110 chlorinator
- Support for CC25113623 chlorinator
- pH, ORP and free chlorine sensors for CC24033907 chlorinator
- pH and ORP setpoint controls for chlorinator

### Fixed
- Salinity sensor component for CC25113623 chlorinator
- Temperature sensor component for CC25113623 chlorinator
- Use measured value components for CC24033907 pH/ORP sensors
- Chlorination values rounded to nearest multiple of 10
- Use 10% increments for CC24033907 chlorination slider
- Use desiredValue for all sliders to prevent state reversion
- Temperature sensor and boost switch improvements
- Optimistic state for chlorinator sliders

### Changed
- Automatic cleanup of removed devices
- Remove emojis from error logs
- Improve startup performance (perf event for full scan)

## [2.5.0] - 2024-08

### Added
- Complete chlorinator support with bridged devices
- Translations for chlorinator mode and pool status
- Portuguese translation

### Changed
- Remove manual translation from pump speed sensor
- Use brand logo from Home Assistant brands repository

### Fixed
- Pump speed states translation

## [2.4.0] - 2024

### Added
- Initial release with pool device support

[2.16.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.15.0...v2.16.0
[2.15.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.14.2...v2.15.0
[2.14.2]: https://github.com/foXaCe/Fluidra-pool/compare/v2.14.1...v2.14.2
[2.14.1]: https://github.com/foXaCe/Fluidra-pool/compare/v2.14.0...v2.14.1
[2.14.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.13.0...v2.14.0
[2.13.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.12.0...v2.13.0
[2.12.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.11.0...v2.12.0
[2.11.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.10.4...v2.11.0
[2.10.4]: https://github.com/foXaCe/Fluidra-pool/compare/v2.9.0...v2.10.4
[2.9.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.8.0...v2.9.0
[2.8.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.7.0...v2.8.0
[2.7.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.6.0...v2.7.0
[2.6.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.5.54...v2.6.0
[2.5.54]: https://github.com/foXaCe/Fluidra-pool/compare/v2.5.52...v2.5.54
[2.5.52]: https://github.com/foXaCe/Fluidra-pool/compare/v2.5.47...v2.5.52
[2.5.47]: https://github.com/foXaCe/Fluidra-pool/compare/v2.5.0...v2.5.47
[2.5.0]: https://github.com/foXaCe/Fluidra-pool/compare/v2.4.0...v2.5.0
[2.4.0]: https://github.com/foXaCe/Fluidra-pool/releases/tag/v2.4.0
