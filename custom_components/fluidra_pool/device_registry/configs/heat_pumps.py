"""Heat-pump device configurations (LG Eco Elyo, Z250, Z260, Z550).

Model-specific profiles here declare no ``family_patterns``. The Fluidra cloud reports
``family: "Heat Pumps"`` for every unit of the lineup, so a family match carries no model
information: it would let any one of these profiles outrank ``generic_heat_pump`` on a
unit it was never written for and pin it to a foreign register map. Issue #216 is the
case in point — a Zodiac PX50 (``thingType`` ``proelyo``) shares no register with the
Z250/Z260/Z550/Z650 maps. A genuine unit of a listed model always matches on its serial
prefix, its product name or its component-7 signature; that is the identity. The HPGIC
profile below spells out the same rule in its own comment.
"""

from __future__ import annotations

from ..types import DeviceConfig

HEAT_PUMP_CONFIGS: dict[str, DeviceConfig] = {
    "pro_elyo_touch": DeviceConfig(
        # Zodiac/AstralPool Pro Elyo Touch (Issue #284). The cloud reports the
        # model "Pro Elyo Touch"; its name contains "elyo", so it may match
        # lg_heat_pump too, and this profile must win. The LG register map is
        # wrong for this unit: c13 is the setpoint (x10), not ON/OFF, and the
        # real on/off, water and compressor registers are c29, c20 and c68.
        device_type="heat_pump",
        name_patterns=["pro elyo touch"],
        model_patterns=["pro elyo touch"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        entities=["climate", "switch", "sensor_info", "sensor_temperature"],
        features={
            "pro_elyo_touch": True,
            "temperature_control": True,
            "hvac_modes": ["off", "heat"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "min_temp": 10.0,
            "max_temp": 40.0,
            "temp_step": 1.0,
            # Register map validated on a real unit by @cefa79 (Issue #284):
            # - 13: target temperature (x10, read/write)
            # - 20: water temperature (x10, read)
            # - 29: heat pump enabled (0=off, 1=on, read/write)
            # - 68: compressor state (0=stopped, 2=running, read)
            # c19 is not the water temperature on this model, and c68=0 (idle)
            # must not be confused with c29=0 (off).
            "setpoint_component": 13,
            "water_temp_component": 20,
            "on_off_component": 29,
            "state_component": 68,
            "specific_components": [7, 13, 20, 29, 68],
        },
        priority=105,
    ),
    "lg_heat_pump": DeviceConfig(
        device_type="heat_pump",
        identifier_patterns=["LG*"],
        name_patterns=["eco", "elyo"],
        family_patterns=["eco elyo"],
        model_patterns=["astralpool"],
        components_range=5,  # Minimal scan; specific components below.
        required_components=[0, 1, 2, 3],
        entities=["climate", "switch", "sensor_info", "sensor_activity"],
        features={
            "preset_modes": True,
            # The c14 presets select heating, cooling or heat/cool, so the HVAC
            # mode follows the preset (Issue #266).
            "lg_cooling": True,
            "temperature_control": True,
            "hvac_modes": ["off", "heat", "cool", "heat_cool"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            # 7=signature (BXWAA), 13=ON/OFF, 14=preset, 15=target temp, 19=water temp.
            "specific_components": [7, 13, 14, 15, 19],
        },
        priority=100,
    ),
    "z250iq_heat_pump": DeviceConfig(
        device_type="heat_pump",
        identifier_patterns=["LF*"],
        name_patterns=["z250", "z25"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=[
            "climate",
            "switch",
            "sensor_info",
            "sensor_temperature",
            "sensor_running_hours",
            # Same as the Z260iQ: c2 already decodes to signal_strength_component and
            # is already scanned, so only the entity declaration was missing. A unit
            # whose name matches "z250"/"z25" lands on THIS profile rather than the
            # Z260iQ one, so declaring it there alone left the sensor unreachable for
            # every Z250iQ owner (Issue #183, @paradox37).
            "sensor_wifi_signal",
            "sensor_activity",
        ],
        features={
            # Same firmware family as the Z260iQ — full register-by-register
            # validation from a live Z250iQ dump (Issue #139, @Kal42): c0=161 h
            # running hours, c13=1 ON, c14=2 Smart H+C, c15=280 setpoint,
            # c17=0 status, c19=267 water, c28=1 during a REAL no-flow,
            # c67=237 air, c81/c82=7/40 setpoint bounds; the official app
            # offers the full Smart/Boost/Silence heating AND cooling presets.
            # Identification (LF* + z250/z25 name, priority 95) is untouched.
            "z260iq_mode": True,
            # c0=running hours, c1=RSSI, c2=IP, c3=serial, c4=firmware —
            # not the standard 0=id/1=parts/2=RSSI/3=firmware slots
            # (Issue #139 register map, Issue #183).
            "info_layout": "iq_heat_pump",
            "preset_modes": True,
            "temperature_control": True,
            "hvac_modes": ["off", "heat", "cool", "heat_cool"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "min_temp": 7.0,
            "max_temp": 40.0,
            "temp_step": 1.0,
            "specific_components": [0, 7, 13, 14, 15, 17, 19, 28, 39, 67, 75, 81, 82],
        },
        priority=95,
    ),
    "z260iq_heat_pump": DeviceConfig(
        device_type="heat_pump",
        identifier_patterns=["LF*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=[
            "climate",
            "switch",
            "sensor_info",
            "sensor_temperature",
            "sensor_running_hours",
            # c2 already decodes to signal_strength_component under the standard
            # info layout, so the RSSI Fluidra support reads in the cloud only
            # needed an entity to surface it (Issue #183, @paradox37).
            "sensor_wifi_signal",
            # No-flow is surfaced on the climate entity (no_flow_alarm attribute /
            # hvac_action "no_flow"), not as a separate binary_sensor: there is no
            # binary_sensor platform, so "binary_sensor_no_flow" was a dead token.
            "sensor_activity",
        ],
        features={
            "z260iq_mode": True,
            # c0=running hours, c1=RSSI, c2=IP, c3=serial, c4=firmware —
            # not the standard 0=id/1=parts/2=RSSI/3=firmware slots
            # (Issue #139 register map, Issue #183).
            "info_layout": "iq_heat_pump",  # Flag for Z260iQ-specific handling.
            "preset_modes": True,
            "temperature_control": True,
            "hvac_modes": ["off", "heat", "cool", "heat_cool"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "min_temp": 7.0,
            "max_temp": 40.0,
            "temp_step": 1.0,
            # Component mappings:
            # - 0:  Running hours (raw integer, unit h) — read-only
            # - 13: ON/OFF (0=OFF, 1=ON)
            # - 14: Operation mode / preset (0=Smart Heating, 1=Smart Cooling,
            #        2=Smart H+C, 3=Boost Heating, 4=Silence Heating,
            #        5=Boost Cooling, 6=Silence Cooling) — same values as LG
            # - 15: Setpoint temperature (×0.1, e.g. 260=26.0°C)
            # - 17: Device status (0=OK, 7=Error) — read-only info
            # - 19: Water temperature (×0.1)
            # - 28: No-flow alarm (0=OK, 1=No Flow)
            # - 67: Air temperature (×0.1)
            # - 81: Min setpoint (15°C, informational)
            # - 82: Max setpoint (40°C, informational)
            "specific_components": [0, 7, 13, 14, 15, 17, 19, 28, 39, 67, 75, 81, 82],
        },
        priority=97,  # Higher than z250iq (95) and z550iq (96); component-7 check elevates further.
    ),
    "z550iq_heat_pump": DeviceConfig(
        device_type="heat_pump",
        identifier_patterns=["LD*"],
        # Cloud family id covering Z550iQ and Z550iQ+ (Z550iQR32), which this
        # profile already handles together.
        thing_type_patterns=["zs500"],
        name_patterns=["z550", "z55"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=["climate", "switch", "sensor_info", "sensor_temperature", "sensor_running_hours", "sensor_activity"],
        features={
            "temperature_control": True,
            # preset_modes stay disabled: component 17 is a read-only status whose
            # values (0/1/8 seen in polling) don't match a silence/smart/boost scheme
            # and writes return HTTP 403 (Issues #56, #88). The climate entity no
            # longer advertises or writes presets for this unit.
            "hvac_modes": ["off", "heat", "cool", "auto"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "z550_mode": True,  # Flag for Z550iQ+ specific mode handling.
            # Component mappings for Z550iQ+:
            # - 21: ON/OFF (0=OFF, 1=ON)
            # - 15: Temperature setpoint (decidegrees, 290=29.0°C)
            # - 16: Mode (0=heating, 1=cooling, 2=auto)
            # - 17: Read-only status (writes return 403) — not a preset.
            # - 18: Water-flow indicator (raw exposed as an attribute; values TBC — #88)
            # - 37: Water temperature (decidegrees)
            # - 40: Air temperature (decidegrees)
            # - 60: Total running hours (raw integer h, matches status.totalRunningHours)
            # - 61: State (0=idle, 2=heating, 3=cooling, 11=no flow)
            "on_off_component": 21,
            "setpoint_component": 15,
            "mode_component": 16,
            "water_temp_component": 37,
            "air_temp_component": 40,
            "state_component": 61,
            "specific_components": [15, 16, 17, 18, 21, 37, 40, 60, 61],
        },
        priority=96,  # Higher than z250iq.
    ),
    "z350iq_heat_pump": DeviceConfig(
        # Zodiac Z350iQ — Issue #221 (@HHjung1981). Cloud family id "hpc",
        # which no profile claimed, so it fell through to generic_heat_pump.
        # That fallback assumes c13 carries ON/OFF; on this unit c13 stays 0
        # while the heat pump runs, so Home Assistant reported it permanently
        # OFF and its switch did nothing.
        #
        # The register map is the Z550iQ one. Every entry below was then read
        # back on the reporter's own unit, against the Fluidra app:
        #   - c21 ON/OFF     — 1 running, 0 off; c13 stayed 0 throughout, and a
        #                      write to c13 from Home Assistant was recorded as a
        #                      lost write while the unit kept running.
        #   - c15 setpoint   — 280 = 28.0 degC
        #   - c37 water      — 251 = 25.1 degC
        #   - c40 air        — 194 = 19.4 degC
        #   - c60 hours      — 1151 h
        #   - c61 state      — 0 off, 2 heating, 11 no flow
        #   - c16 mode       — 0 Boost, 1 Silence, 2 Smart. NOT the Z550iQ
        #                      meaning (heating/cooling/auto): this line is
        #                      heat-only and c16 sets how hard it works. Hence
        #                      z350_mode below, which keeps the shared decoding
        #                      but takes the HVAC mode from c21 alone — see
        #                      Z350Behavior in climate_behaviors.py.
        # Only the temperature bounds are still inherited rather than measured.
        device_type="heat_pump",
        thing_type_patterns=["hpc"],
        name_patterns=["z350", "z35"],
        model_patterns=["z350", "z35"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=[
            "climate",
            "switch",
            "sensor_info",
            "sensor_temperature",
            "sensor_running_hours",
            "sensor_activity",
            # c16 cannot be an HVAC mode here and is not writable, so the
            # Boost/Silence/Smart setting gets its own read-only sensor.
            "sensor_mode",
        ],
        features={
            "temperature_control": True,
            "hvac_modes": ["off", "heat"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            # Drives the shared Z550iQ decoding: c21 as the on/off state, c61 as
            # the running action, c37/c40 as water and air. It also stops c13
            # being read as an on/off flag, which is the bug this profile fixes.
            "z550_mode": True,
            # Overrides the part of that family which does not carry over: c16
            # is Boost/Silence/Smart here, not heating/cooling/auto, so it is
            # reported as an attribute and never written as an HVAC mode.
            "z350_mode": True,
            "on_off_component": 21,
            "setpoint_component": 15,
            "mode_component": 16,
            "water_temp_component": 37,
            "air_temp_component": 40,
            "state_component": 61,
            "specific_components": [15, 16, 17, 18, 21, 37, 40, 60, 61],
        },
        priority=98,  # Above z550iq (96) — "hpc" is this model alone.
    ),
    "hpgic_gre_heat_pump": DeviceConfig(
        device_type="heat_pump",
        # Gre HPGIC full-inverter heat pump — Issue #92 (@sterubbg). Its cloud
        # serial is LG-prefixed (e.g. LG25363734), so it was matching the LG Eco
        # Elyo profile by coincidence (LG* → priority 100). Match it by model/name
        # instead and win the tie with a higher priority. No family_patterns: a
        # bare "heat pump" match would steal genuinely-unknown heat pumps from the
        # generic fallback. comp7 here is CXWAB (the LG Eco Elyo signature is
        # BXWAA). Confirmed layout from the reporter's diagnostics: c13 ON/OFF
        # (1=ON), c14 mode (0=Smart Heating), c15 target temperature (×10,
        # 300=30.0°C), c19 water temperature (×10). The scan is widened beyond the
        # narrow LG set to surface the remaining components — the app's "current
        # temperature" sits on one the LG scan never read.
        name_patterns=["hpgic"],
        model_patterns=["hpgic"],
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=["climate", "switch", "sensor_info", "sensor_activity"],
        features={
            "preset_modes": True,
            "temperature_control": True,
            "hvac_modes": ["off", "heat"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "specific_components": [7, 13, 14, 15, 17, 19, 28, 67, 81, 82],
        },
        priority=101,
    ),
    "z650iq_heat_pump": DeviceConfig(
        # Canonical register map for this family — the decoders in
        # coordinator.py, climate.py and climate_behaviors.py refer back here
        # instead of repeating it. Derived from live-unit captures (raw bulk
        # snapshots across on/off/compressor cycles plus a day of Home
        # Assistant history), not from vendor documentation. Its thingType
        # signature on c5 reads "nhpp".
        device_type="heat_pump",
        identifier_patterns=["ZB*"],
        name_patterns=["z650", "z65"],
        model_patterns=["z650", "z65"],
        # No family_patterns — see the module note (Issue #216).
        components_range=5,
        required_components=[0, 1, 2, 3],
        entities=[
            "climate",
            "switch",
            "sensor_info",
            "sensor_temperature",
            "sensor_running_hours",
            "sensor_compressor_hours",
            "sensor_wifi_signal",
            "sensor_power",
            "sensor_compressor_modulation",
            "sensor_activity",
        ],
        features={
            "z260iq_mode": True,
            "z650iq_mode": True,
            "preset_modes": True,
            "temperature_control": True,
            # Smart+ automatically heats/cools; Boost/Smart/Ecosilence heat.
            # c14 selects the preset, not the current thermal direction.
            "hvac_modes": ["off", "heat", "heat_cool"],
            "skip_auto_mode": True,
            "skip_schedules": True,
            "min_temp": 15.0,
            "max_temp": 35.0,
            "temp_step": 0.5,
            "setpoint_component": 12,
            # c9 looks like the on/off flag by analogy with other families but
            # stays constant through real on/off toggles; c10 tracks the state
            # exactly. Read in coordinator.py, written by start_pump/stop_pump.
            "on_off_component": 10,
            # Only registers with a confirmed meaning are polled, so the
            # unmapped-register debug log (Issues #174/#175) keeps surfacing
            # the rest for whoever decodes them next.
            #   0  running hours         4  firmware       6/7 SKU/signature
            #   9  generic running flag  10 ON/OFF          12 setpoint (write)
            #  13  water temperature     14 preset/mode     28 no-flow alarm
            #  32  compressor modulation 39 compressor hrs  44 outdoor air
            #  48  power (W)
            # Confirmed against the official app: c12 by writing, c13 (275 ==
            # 27.5 degC), c44 (395 == 39.5 degC) and c39's compressor counter
            # by reading. c48 tracked the compressor across a full day (3 W
            # idle, ~640 W at start-up, ~455-525 W settled) but is not
            # meter-verified — treat the absolute value as approximate.
            # c32 is the compressor's modulation level in percent: 0 when it
            # is off, and otherwise linear in the power draw at a consistent
            # ~13 W per unit, from idling in the 30s up to 92-93 under a
            # Boost/max-load test — a 0-100 range, not an arbitrary Hz figure.
            # c31/c111 carry a coarser version of the same signal.
            "specific_components": [0, 4, 6, 7, 9, 10, 12, 13, 14, 28, 32, 39, 44, 48],
        },
        priority=98,
        verified=True,
    ),
}
