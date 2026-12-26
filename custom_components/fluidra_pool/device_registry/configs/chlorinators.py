"""Chlorinator device configurations.

Each model lives in its own DeviceConfig because of subtle component-mapping
differences across the CC/LC/DM/NS lineups.

Only the ``chlorinator`` catch-all declares ``family_patterns``. Every unit of the
lineup reports ``family: "Chlorinators"``, so a family match carries no model
information: on a serial-specific profile it would outrank the catch-all on a unit that
profile was never written for, purely on its higher priority. The serial in
``identifier_patterns`` is the identity (Issue #216).
"""

from __future__ import annotations

from typing import Any

from ..types import DeviceConfig


def _standard_tecnolc2(
    identifier_patterns: list[str],
    *,
    priority: int,
    boost_mode: int | None = None,
    free_chlorine: int | None = None,
    cell_production_state: int | None = None,
) -> DeviceConfig:
    """Build a DeviceConfig for the standard tecnoLC2 chlorinator layout.

    Shared by many rebadged tecnoLC2 units (AstralPool Clear Connect, Zodiac,
    IrriPool/Irripool/Irrijardin iSalt, KLINWASS, ...) that expose the same
    component mapping: c10 = chlorination level (0-100%), c16 = pH setpoint
    (÷100), c20 = ORP setpoint (mV), c103 = boost mode (when present),
    c165 = pH measured (÷100), c170 = ORP measured (mV), c172 = water
    temperature (°C × 10), c174 = salinity (g/L × 100), c178 = free chlorine
    (mg/L, when present), c154 = cell actual-production register (when
    present — drives the `chlorinator_producing` binary sensor, Issue #109).
    The OFF/ON/AUTO mode select does not drive these units (skip_mode_select).
    """
    features: dict[str, Any] = {
        "chlorination_level": 10,
        "ph_setpoint": 16,
        "orp_setpoint": 20,
    }
    if boost_mode is not None:
        features["boost_mode"] = boost_mode
    features["skip_mode_select"] = True
    sensors = {
        "ph": 165,
        "orp": 170,
        "temperature": 172,
        "salinity": 174,
    }
    if free_chlorine is not None:
        sensors["free_chlorine"] = free_chlorine
    features["sensors"] = sensors
    if cell_production_state is not None:
        features["cell_production_state"] = cell_production_state

    specific_components = [10, 16, 20]
    if boost_mode is not None:
        specific_components.append(boost_mode)
    specific_components.extend([165, 170, 172, 174])
    if free_chlorine is not None:
        specific_components.append(free_chlorine)
    if cell_production_state is not None:
        specific_components.append(cell_production_state)
    features["specific_components"] = specific_components

    return DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=identifier_patterns,
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features=features,
        priority=priority,
    )


CHLORINATOR_CONFIGS: dict[str, DeviceConfig] = {
    "chlorinator": DeviceConfig(
        device_type="chlorinator",
        # No identifier_patterns: ".nn_" is the *bridge protocol* marker
        # (status.bridgedInfo.protocol == "nn"), not a chlorinator serial. Every
        # device behind an iQBridge/Connect bridge carries it, whatever its family,
        # so "*.nn_*" scored the 50-point identifier signal on a Zodiac PX50 heat
        # pump and beat every heat-pump profile — the unit came out as a chlorinator
        # with no climate entity (Issue #216, @vicsol00-collab). The family match
        # below is what actually identifies a chlorinator; the serial-specific
        # profiles still win on their own ids, at their own priority.
        family_patterns=["chlorinator"],
        components_range=25,  # Scan only basic components; specific ones added below.
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "chlorination_level": {"write": 4, "read": 164},  # Component 4 (write) / 164 (read).
            # Mode on component 20: 0=OFF, 1=ON, 2=AUTO.
            "ph_setpoint": {"write": 8, "read": 172},  # Component 8 (write) / 172 (read).
            "orp_setpoint": {"write": 11, "read": 177},  # Component 11 (write) / 177 (read).
            "boost_mode": 245,  # Component 245.
            "sensors": {
                "ph": 172,  # pH reading.
                "orp": 177,  # ORP/Redox (mV).
                "free_chlorine": 178,  # Free chlorine (mg/l).
                "temperature": 183,  # Pool temperature (°C * 10).
                "salinity": 185,  # Salinity (g/L * 100).
            },
            # Avoids scanning 0-300.
            "specific_components": [4, 8, 11, 20, 164, 172, 177, 178, 183, 185, 245],
        },
        priority=80,  # High to avoid confusion with pumps.
        verified=False,
    ),
    "cc25052635_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Zodiac GenSalt OE iQ pH 12 Evo (tecnoLC2) — Issue #73.
        # The Fluidra API exposes no model field (name/family/model are all the
        # generic "Chlorinator"/"Chlorinators" and comp7 is empty), so units are
        # matched by their cloud serial. Add new ones here as they are reported.
        # Mapping confirmed by several users: c165 = pH, c172 = water temperature
        # (×10 — the generic config wrongly read c172 as pH → 2.9), c174 = salinity,
        # c170 = ORP measured (matches the app; c177 is a close but uncalibrated raw
        # value, ~50 mV off), c20 = ORP setpoint.
        # CC26028741 (Issue #116, @elefantomas) is the same GenSalt OE iQ pH 12 Evo that
        # fell back to the generic profile (read c172 water temperature as pH → 3.07, and
        # missed c165/c170/c174 so salinity/temperature showed 0).
        identifier_patterns=["CC25052635*", "CC25046312*", "CC26028741*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "on_off_component": 0,
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # pH measured (÷100).
                "orp": 170,  # ORP measured (mV) — matches the app (c177 is uncalibrated).
                "temperature": 172,  # Water temperature (°C × 10).
                "salinity": 174,  # Salinity (g/L × 100).
            },
            "specific_components": [0, 10, 16, 20, 103, 165, 170, 172, 174],
        },
        priority=90,
    ),
    "cc25051112_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Zodiac GenSalt OE iQ pH 25 IVO (tecnoLC2) — Issue #80 (@lolo31370).
        # Same tecnoLC2 layout as the GenSalt OE iQ pH 12 Evo (cc25052635), but this
        # variant also exposes an ORP setpoint on c20 (diagnostics show c20 = 750,
        # matching the app's 750 mV target). c172 = water temperature (×10, 21.3 °C —
        # the generic config wrongly read c172 as pH 2.13); c165 = pH (7.5); c170 = ORP
        # measured (663 mV, matches the app — c177 = 725 is the uncalibrated raw value);
        # c174 = salinity (3.7 g/L); c10 = chlorination level (100 %).
        # CC26009948 (Issue #195, @albo-yo) — GenSalt OE iQ pH Evo *with ORP kit*, same
        # tecnoLC2 layout and same live c20: diagnostics show c20 = 700 next to a measured
        # c170 = 710 mV, so the ORP setpoint is real on this unit. It is listed here rather
        # than on the ORP-less sibling (cc25052635) for that reason. Until now it fell back
        # to the generic chlorinator profile, which put the OFF/ON/AUTO mode select on c20 —
        # so the select read 700, fell through to "Off", and writing On/Auto wrote 1 or 2
        # into the ORP setpoint.
        # chlorination_actual on c154 (Issue #207, @albo-yo): the real cell-output %,
        # distinct from the c10 setpoint, as confirmed on every other tecnoLC2 profile
        # where it was checked. Exposed here following that same convention — the
        # reporter can validate it live against the app (production falls to 0 once the
        # ORP target is reached). c154 was previously absent from specific_components,
        # so it never appeared in any diagnostics capture from this unit; it is now
        # polled, so a mismatch against the app can be settled by a single export.
        identifier_patterns=["CC25051112*", "CC26009948*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "on_off_component": 0,
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # pH measured (÷100).
                "orp": 170,  # ORP measured (mV) — matches the app (c177 is uncalibrated).
                "temperature": 172,  # Water temperature (°C × 10).
                "salinity": 174,  # Salinity (g/L × 100).
                "chlorination_actual": 154,  # Real cell output % (Issue #207) — pending live confirmation vs the app.
            },
            "specific_components": [0, 10, 16, 20, 103, 154, 165, 170, 172, 174],
        },
        priority=90,
    ),
    "cc26009743_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Zodiac GenSalt OE iQ 20" (tecnoLC2) — Issue #145 (@Ibizagrove). Fell back to the
        # generic profile: c172 (water temperature, 293 → 29.3 °C) was misread as pH 2.93,
        # the real pH/ORP/salinity (c165/c170/c174) were never scanned so they read 0, and
        # chlorination writes went to c4 instead of c10 ("cannot set device value"). Same
        # standard tecnoLC2 layout as the GenSalt OE iQ pH 12 Evo (cc25052635); c20 (ORP
        # setpoint) read null on this unit so it is left unmapped like that sibling.
        identifier_patterns=["CC26009743*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "on_off_component": 0,
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # pH measured (÷100).
                "orp": 170,  # ORP measured (mV).
                "temperature": 172,  # Water temperature (°C × 10) — 293 → 29.3.
                "salinity": 174,  # Salinity (g/L × 100).
            },
            "specific_components": [0, 10, 16, 20, 103, 165, 170, 172, 174],
        },
        priority=90,
    ),
    "cc25016001_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Zodiac Ei2 iQ (tecnoLC2, salt-only — no pH/ORP probe) — Issue #84 (@Felix62-byte).
        # Pump-running diagnostics disproved the early legacy-layout guess: c185 stays 0
        # while the app shows 4.4 g/L, and c4 stays 70 while the app shows 60 % — so
        # neither is salinity/chlorination. As a tecnoLC2 unit it almost certainly uses
        # the standard layout (chlorination c10, salinity c174 ×100), which no profile had
        # ever fetched. c172 = water temperature is confirmed (290 → 29.0 °C). The scan is
        # widened this round so the next capture reveals the real components if c10/c174
        # turn out empty. No pH/ORP probes on this salt-only cell.
        identifier_patterns=["CC25016001.nn_*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["number", "sensor_info"],
        features={
            "chlorination_level": 10,  # Standard tecnoLC2 — to confirm (c4 was a stale 70 %).
            "skip_mode_select": True,  # The OFF/ON/AUTO mode select does not drive this unit.
            "sensors": {
                "temperature": 172,  # Water temperature (°C × 10) — confirmed (29.0 °C).
                "salinity": 174,  # Standard tecnoLC2 salinity (g/L × 100) — to confirm (c185 was 0).
            },
            # Widened for diagnosis: standard tecnoLC2 set + the legacy candidates, so the
            # next pump-running capture pinpoints salinity/chlorination if c10/c174 are empty.
            "specific_components": [4, 10, 16, 20, 103, 164, 165, 170, 172, 174, 177, 178, 183, 185],
        },
        priority=85,
    ),
    "cc24047102_chlorinator": _standard_tecnolc2(
        # AstralPool Energy Connect (tecnoLC2) — Issue #85 (@Goetz67, @pitch110).
        # Standard tecnoLC2 layout, validated against the Fluidra app with the pump
        # running: c172 = water temperature (×10, 24.6 °C — the generic config wrongly
        # read it as pH 2.46), c165 = pH, c170 = ORP, c174 = salinity. chlorination /
        # boost / salinity only report while the unit is running.
        # CC25010924 — same Energy Connect (pH + ORP), pending @pitch110's confirmation.
        # CC25008731 (Issue #117, @yannickuhrig1) — same standard tecnoLC2 layout: the
        # generic profile read c172 (28.8 °C) as pH 2.88 and left pH/ORP equal to their
        # setpoints. Confirmed against the app: c172 = water temperature, c165 = pH (7.1),
        # c170 = calibrated ORP (743 mV — c177 = 765 is the uncalibrated raw value).
        # CC25017029 (Issue #121, @luiscosta1979) — same generic fallback: diagnostics
        # show c172 = 254 read as pH 2.54, while the API status_data.waterTemperature
        # confirms 25.4 °C, and c183 (generic temperature slot) reads 0. Same layout.
        # CC25059122 (Issue #142, @LudovicOmarini) — AstralPool Clear Connect EVO 12,
        # a rebadged Energy Connect (the device's own status carries the
        # manual_energyconnect_* user manuals). Anchored against the app screenshot:
        # c172 = 239 matches the app's 23.9 °C pool temperature exactly (the catch-all
        # read it as pH 2.39), c20 = 700 matches the 700 mV ORP setpoint, c177 = 747
        # is the usual ~50 mV-off uncalibrated raw ORP (app shows 697 on c170), and
        # the legacy c183/c185 slots read 0 while the app shows 23.9 °C / 3.9 g/L.
        # CC26002143 (Issue #153, @Squallium) — Astra Pool Energy Connect, same layout;
        # app screenshot shows pH 7.3, ORP 706 mV (setpoint 700 on c20), water 28.8 °C
        # (c172 = 288, misread as pH 2.88 by the catch-all) and salinity 0.0 g/L.
        # CC26027341 — same family: app shows pH 7.3, ORP current 630 mV / setpoint 680
        # mV (c20 = 680, exact match), water 25.9-26.0 °C (c172 = 259-260, misread as pH
        # 2.59-2.60 by the catch-all). After switching to this profile, pH (c165), ORP
        # (c170) and salinity (c174) all report live values matching the app (in
        # diagnostics taken under the catch-all profile, c185 — its salinity slot —
        # read 0, though it may just have been stale at that moment rather than always
        # wrong). c8 was non-blank (720) on this unit, so the automatic
        # tecnoLC2-signature detection (which requires a blank c8) never routed it
        # to this profile on its own — pinning the serial directly instead.
        ["CC24047102*", "CC25010924*", "CC25008731*", "CC25017029*", "CC25059122*", "CC26002143.nn_*", "CC26027341*"],
        priority=88,
        boost_mode=103,
    ),
    "cc24033907_chlorinator": _standard_tecnolc2(
        ["CC24033907*"],
        priority=85,
        boost_mode=103,
    ),
    "lc24025216_chlorinator": _standard_tecnolc2(
        # AstralPool Advance Connect (tecnoLC2) — Issue #149 (@sergielez). Fell back to
        # the generic profile, which read c172 (water temperature, 282 → 28.2 °C — the
        # same value the pool status reports) as pH 2.82, and left ORP/temperature/
        # salinity at 0 because the real registers (c165 pH, c170 ORP, c172 temperature,
        # c174 salinity) are never scanned by the generic layout. Standard tecnoLC2 map.
        ["LC24025216*"],
        priority=86,
        boost_mode=103,
    ),
    # Ducere 21 (tecnoLC2) — Issue #125 (@onslope). The unit fell back to the
    # generic profile whose legacy layout read c172 (water temperature) as pH.
    # Mapping supplied and validated by the reporter: standard tecnoLC2 layout
    # + boost on c103, free chlorine on c178 (probe-dependent — may stay empty)
    # and the cell actual-production register on c154 (producing binary sensor).
    "lc24008202_chlorinator": _standard_tecnolc2(
        ["LC24008202*"],
        priority=90,
        boost_mode=103,
        free_chlorine=178,
        cell_production_state=154,
    ),
    "lc24008313_chlorinator": _standard_tecnolc2(
        ["LC24008313*"],  # Blauswim chlorinator (I.D. Electroquimica/Fluidra).
        priority=86,
        boost_mode=103,
    ),
    "lc24019518_chlorinator": _standard_tecnolc2(
        ["LC24019518*"],  # Issue #21 — jaf69.
        priority=86,
        boost_mode=103,
    ),
    "lc24013306_chlorinator": _standard_tecnolc2(
        # Irripool iSALT (tecnoLC2) — Issues #31, #73.
        # LC24009805 (@guilhem069) is the same Irripool iSalt; it fell back to the
        # generic profile, which read the water temperature (c172 = 32.2 °C) as pH and
        # the temperature from c183 (= 0 °C). Same standard tecnoLC2 layout below.
        # LC25029922 (Issue #156, @pierredf31-tech) — same Irripool iSalt, mapping
        # confirmed by the reporter: c165 = pH (7.41), c170 = ORP (687 mV), c172 =
        # water temperature (26.1 °C, misread as pH 2.61 by the generic profile),
        # c16 = pH setpoint (7.40), c20 = ORP setpoint (690 mV), c10 = chlorination.
        # (c164 was tried as a live-output register but reads 0 even while the cell
        # produces — Issue #156 — so it is not mapped; salinity going non-zero is
        # the real "cell active" signal on this family.)
        ["LC24013306*", "LC24009805*", "LC25029922*"],
        priority=86,
        boost_mode=103,
    ),
    "lc24004804_chlorinator": _standard_tecnolc2(
        # Irrijardin iSalt — Issue #87 (@Math43). Same iSalt OEM cell as the Irripool
        # iSALT (lc24013306), rebadged by a different retailer, so it uses the standard
        # tecnoLC2 layout. Mapping verified by the reporter against his own integration:
        # c10 chlorination, c16 pH setpoint, c165 pH, c172 water temperature, c174 salinity.
        # ORP (c170) is kept to match the sibling iSalt profiles; if this unit has no ORP
        # probe it will simply read 0 — drop "orp"/"orp_setpoint" if the reporter confirms.
        ["LC24004804*"],
        priority=86,
        boost_mode=103,
    ),
    "lc25024524_chlorinator": _standard_tecnolc2(
        # tecnoLC2 chlorinator — Issue #73 (@Ausstriken). LC25024524.nn_1 fell back to the
        # generic profile, which read c172 (water temperature) as pH (÷100 → 3.16). Standard
        # tecnoLC2 layout (same as the LC iSALT siblings), confirmed against the Fluidra app:
        # c165 = pH (7.3), c170 = ORP (659 mV — c177 is the uncalibrated raw value),
        # c172 = water temperature (×10, 31.6 °C), c174 = salinity (5.4 g/L).
        ["LC25024524*"],
        priority=86,
        boost_mode=103,
    ),
    "cc25024927_chlorinator": _standard_tecnolc2(
        # AstralPool Clear Connect Escalable (model 77020) — Issue #70 (@VICTOR28N).
        # Bridge CC25024927 with child device CC25024927.nn_1.
        # Mapping inferred from the tecnoLC2 family (same as LC25000122 / CC24009711);
        # pending diagnostic dump confirmation.
        ["CC25024927.nn_*"],
        priority=88,
    ),
    "cc25011632_chlorinator": _standard_tecnolc2(
        # AstralPool Clear Connect (tecnoLC2) — Issue #123 (@josgaming).
        # CC25011632.nn_1 fell back to the generic *.nn_* profile, whose legacy layout
        # both mis-reads the sensors (c172 = 263 read as pH 2.63 instead of 26.3 °C water
        # temperature) AND shares component IDs between setpoint read-back and measurement
        # (ph_setpoint.read = sensors.ph = 172, orp_setpoint.read = sensors.orp = 177), so
        # moving the "Consigne pH/ORP" slider overwrote the pH/ORP sensor values. This is
        # the standard tecnoLC2 layout (same as CC24009711 / LC25000122): setpoints live on
        # c16/c20 — distinct from the c165/c170 measurements — so the collision disappears.
        # pH/ORP/salinity components aren't in the generic scan, so they weren't in the
        # diagnostics; mapping inferred from the family, pending the reporter's confirmation.
        ["CC25011632.nn_*"],
        priority=88,
    ),
    "cc24009711_chlorinator": _standard_tecnolc2(
        # AstralPool Clear Connect Scalable 21 G/H (tecnoLC2) — Issue #55.
        # Bridge CC24009711 with child device CC24009711.nn_1.
        # Mapping confirmed by @smartincervera (same as LC25000122 / LC24026011).
        ["CC24009711.nn_*"],
        priority=88,
    ),
    "cc25064524_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Astralpool Clear Connect 12 (tecnoLC2 minimal model) — Issue #55.
        # Bridge CC25064524 with child device CC25064524.nn_1.
        # Confirmed by @eabin: salinity on component 174 (e.g. 634 → 6.34 g/L).
        # No pH/ORP probes on the base model — components 13-20 are null.
        identifier_patterns=["CC25064524.nn_*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "skip_mode_select": True,
            "sensors": {
                "temperature": 172,
                "salinity": 174,
            },
            # Keep 165/170 in scan in case the user adds pH/ORP probes later.
            "specific_components": [10, 16, 20, 165, 170, 172, 174],
        },
        priority=87,
    ),
    "cc26010842_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Zodiac Ei2 iQ 20 pH Evo (tecnoLC2, pH-only — no ORP probe) — Issue #104
        # (@terminator1992). Fell back to the legacy generic profile which read
        # c172 (water temperature, 289 → 28.9 °C, matches the app) as pH AND as
        # the pH-setpoint read-back, so pH mirrored the setpoint (2.89). v2.45.1
        # diagnostics confirmed: c20 = null (no ORP setpoint register on this
        # pH-only unit), c177/c178/c183/c185 all 0 (legacy slots empty),
        # disinfection saltLowLevel with pH-minus dosing only. Standard tecnoLC2
        # layout minus everything ORP: pH c165, temperature c172, salinity c174,
        # setpoint c16, chlorination c10.
        identifier_patterns=["CC26010842*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,
                "temperature": 172,  # 289 = 28.9 °C — confirmed against the app.
                "salinity": 174,
            },
            # c9/c13/c14/c103/c154 widen the scan like the sibling Evo profile
            # (cc25102423): same Ei2 iQ Evo mainboard family, so the CLE/COU
            # production registers (Issue #104) should surface in the next
            # diagnostics capture without creating any entity yet.
            "specific_components": [9, 10, 13, 14, 16, 103, 154, 165, 172, 174],
        },
        priority=90,
    ),
    "cc25001311_chlorinator": _standard_tecnolc2(
        # Zodiac Ei2 pH Evo (tecnoLC2) — Issue #157 (@Stephox68). The generic profile
        # read c172 (water temperature, 319 → 31.9 °C) as pH 3.19. First mapped on the
        # pH-only Ei2 profile, but the reporter then confirmed the Fluidra app *does*
        # show an ORP/Redox value for this unit — so it carries the ORP probe. Standard
        # tecnoLC2 layout WITH ORP: pH c165, ORP c170, water temperature c172, salinity
        # c174, pH setpoint c16, ORP setpoint c20, chlorination c10, boost c103.
        ["CC25001311*"],
        priority=90,
        boost_mode=103,
    ),
    "cc25102423_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # tecnoLC2 "Evo" profile, with ORP + ORP setpoint — Issues #63, #73, #104.
        # The same layout ships under several rebadged names; the API exposes no
        # model field, so add serials as users confirm them:
        #   CC25102423 / CC25106623 — Astralpool Clear Connect Evo21 (@DarkSuperT)
        #   CC25066724              — Astralpool Clear Connect Evo12 (@valentinval90)
        #   LC26033146              — IBASEL Evoflex 30 7g/H (@FoxP)
        #   CC25021136              — Zodiac Ei2 iQ Evo (@crdo78) — confirmed c165/170/172/174
        identifier_patterns=["CC25102423.nn_*", "CC25066724*", "CC25106623*", "LC26033146*", "CC25021136*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            # Boost on c103 (Issue #162, @FoxP — IBASEL Evoflex LC26033146). The
            # register was already scanned but not mapped, so no boost switch was
            # created even though the app exposes it; c103 reads a plain bool here
            # like every other tecnoLC2 boost.
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # Confirmed by user (7.5).
                "orp": 170,
                "temperature": 172,  # Confirmed (17.6°C).
                "salinity": 174,
            },
            # c9/c13/c14/c103/c154 widen the scan to locate the production-mode
            # registers on the Zodiac Ei2 iQ Evo (Issue #104, @crdo78): this layout
            # has no 0/1/2 Auto/Manual/Off selector (c20 is the ORP setpoint, 750 mV),
            # but two binary mainboard features — CLE (External Chlorine Control, a
            # remote on/off dry-contact) and COU/COV (Pool Cover, low-production mode).
            # They aren't polled yet, so they never reached the diagnostics. Keeping
            # them in the scan surfaces the real registers in the next capture pair
            # (toggled once with CLE/COU ON, once OFF) so they can be mapped reliably.
            "specific_components": [9, 10, 13, 14, 16, 20, 103, 154, 165, 170, 172, 174],
        },
        priority=88,
    ),
    "cc25019224_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Astralpool Clear Connect 12 (G/H) (tecnoLC2) — Issues #66, #81.
        # Full mapping confirmed by @alapedra's v2.35.1 diagnostics.
        # CC25009932 — same model with ORP + pH probes (@christian123125, #81).
        # CC25060723 — same Clear Connect layout, self-diagnosed by @ClaudeK83 (#152):
        # the existing mapping matched his unit exactly, only the serial was missing.
        identifier_patterns=["CC25019224.nn_*", "CC25009932*", "CC25060723.nn_*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # 721 = 7.21 pH.
                "orp": 170,  # 654 mV.
                "temperature": 172,  # 260 = 26.0°C.
                "salinity": 174,  # 627 = 6.27 g/L.
            },
            # c154 is the cell's actual-production register (Issue #109): a
            # resting/producing capture pair confirmed it flips 0 (idle) → 100
            # (producing) with the ORP hysteresis, while c10 stays at the
            # configured level (100 %) and c9/c103 don't move. Exposed as the
            # `binary_sensor.chlorinator_producing` running state.
            "cell_production_state": 154,
            "specific_components": [9, 10, 16, 20, 103, 154, 165, 170, 172, 174],
        },
        priority=87,
    ),
    "lc25012727_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # KLINWASS MARK SALT 12 GR/H (tecnoLC2) — Issue #55 (confirmed by @FernandoArnanz).
        # No ORP / free-chlorine probes on this model.
        identifier_patterns=["LC25012727.nn_*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # 719 = 7.19 pH.
                "temperature": 172,  # 206 = 20.6°C.
                "salinity": 174,  # 620 = 6.20 g/L.
            },
            "specific_components": [10, 16, 165, 172, 174],
        },
        priority=87,
    ),
    "lc24009904_chlorinator": _standard_tecnolc2(
        # KLINWASS (tecnoLC2 with pH + ORP probes) — Issue #82.
        # Was falling back to the generic config, which read c172 (water
        # temperature ×10) as pH ÷100 → wrong pH 4.27, and showed each sensor
        # equal to its setpoint. Diagnostics confirm the standard tecnoLC2
        # layout: c20 = ORP setpoint (600, matches the app), c172 = water
        # temperature ×10 (42.7 °C, matches status_data 41.7 °C). Same mapping
        # as cc25019007 / lc24026011 / lc25000122.
        ["LC24009904.nn_*"],
        priority=87,
    ),
    "cc25019007_chlorinator": _standard_tecnolc2(
        # Zodiac OE iQ 12 (tecnoLC2) — Issue #55 follow-up.
        # Mapping by analogy with the tecnoLC2 family.
        ["CC25019007.nn_*"],
        priority=87,
    ),
    "lc24026011_chlorinator": _standard_tecnolc2(
        # IrriPool iSalt tecnoLC2 bridge — Issue #58 (confirmed by @flyman1664 on Issue #53).
        ["LC24026011.nn_*"],
        priority=87,
    ),
    "lc25000122_chlorinator": _standard_tecnolc2(
        # IrriPool iSalt tecnoLC2 bridge — Issue #53.
        ["LC25000122.nn_*"],
        priority=87,
    ),
    "lc24015802_chlorinator": _standard_tecnolc2(
        ["LC24015802.nn_*"],  # Tecno LC2 bridge child.
        priority=87,
        boost_mode=103,
    ),
    "lc24056317_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["LC24056317*"],  # Gre chlorinator (I.D. Electroquimica/Fluidra) — Issue #28.
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,
                "temperature": 172,
                "salinity": 174,
            },
            "specific_components": [10, 16, 103, 165, 172, 174],
        },
        priority=86,
    ),
    "lc25007119_chlorinator": _standard_tecnolc2(
        ["LC25007119*"],
        priority=86,
        boost_mode=103,
    ),
    "cc24018506_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # AstralPool / Fluidra Energy Connect (tecnoLC2, firmware 40) — Issue #129
        # (@luistf76). Fell back to the generic *.nn_* profile, which read c172
        # (water temperature, 315 → 31.5 °C) as pH and c177 (raw, uncalibrated
        # ORP, 676) as ORP. The reporter cross-checked every register against the
        # Fluidra app on the live unit:
        #   c170 = 597 → calibrated ORP (matches the app; c177 is ~79 mV high)
        #   c172 = 315 → water temperature 31.5 °C
        #   c16  = 740 → pH setpoint 7.40   c20 = 710 → ORP setpoint 710 mV
        #   c4/c164     → chlorination level write/read (legacy slots; no c10)
        # Live pH (c165) and salinity (c174) confirmed 2026-08-04 by calling
        # get_component_state() directly for these ids and comparing against the
        # official app in real time: c165 tracked a deliberate setpoint change
        # (747→746 while correcting toward a new 7.2 target, distinct from the
        # setpoint registers c8/c16 themselves) and matched app readings within
        # normal drift (7.46-7.47 vs the app's 7.5); c174 matched exactly on a
        # second read (460 vs the app's 4.6) after an initial spurious spike (680)
        # that doesn't reflect a real salinity change — a transient glitch, not a
        # mapping error (same category as the c8==0 glitch the existing value==0
        # guard already handles for ph/orp).
        # The earlier "c165 absent / no live salinity" conclusion (2026-07-04) was
        # reached by comparing c165 against c8 — itself only a write echo, not a
        # real reading — and by c165/c174 sitting outside specific_components at
        # the time, so they never reached coordinator.data/diagnostics. Not a
        # per-account read restriction; that earlier comparison was circular.
        # c20 is the ORP setpoint, not a 0/1/2 mode register, so the mode select is
        # skipped (it would map 710 → "off" and clobber the setpoint on write).
        # Four additional write/read pairs in this profile were inherited from the
        # generic catch-all and never verified against the real hardware -- same
        # root cause as the pH/salinity sensor gap fixed above. Verified 2026-08-05
        # against v2.75.1 by writing directly to each candidate component and
        # confirming the change in the official app in real time:
        #   - chlorination_level: {write: 4, read: 164} -> single component 10
        #     (the declared pair was a dead write sink; the app never reflected it)
        #   - boost_mode: 245 (component doesn't exist on this device) -> 103
        #   - ph_setpoint: {write: 8, read: 16} -> single component 16
        #     (c8 was a dead write sink -- writes landed there and stayed, but the
        #     device and app never consumed it; c16 is both the live reading the
        #     app already showed and the component that actually accepts writes)
        #   - orp_setpoint: {write: 11, read: 20} -> single component 20 (same
        #     dead-sink pattern as ph_setpoint, confirmed with the same method)
        # All four match the pattern nearly every other tecnoLC2 profile already
        # uses (single component, not a write/read pair) -- this profile was the
        # outlier, not the norm. Tested locally against v2.75.1 with this exact
        # patch applied on production hardware: all four controls (chlorination
        # level, boost mode, pH setpoint, ORP setpoint) now write correctly and
        # the official app reflects each change within seconds, in both
        # directions (HA->app and app->HA).
        # chlorination_actual (real cell output %, distinct from the c10 setpoint
        # above) confirmed 2026-08-07. A same-value test first (consigna and real
        # output both at 60%) couldn't tell a live sensor from a setpoint echo,
        # since c10/c153/c154 all read 60 with no way to tell them apart. Forced
        # a genuine split instead: lowered the ORP setpoint (c20) below the live
        # ORP reading until the app confirmed real production had dropped to 0%,
        # while the chlorination_level setpoint (c10) was left untouched at 60%.
        # A component sweep at that moment showed c10 still at 60 with the exact
        # same timestamp as before the test (never re-written -- it only reflects
        # the configured target), while c153 and c154 had both dropped to 0 with
        # their own fresh timestamps, seconds apart from the live ORP/salinity
        # refresh -- a live reading, not an echo of c10. c154 is mapped here
        # rather than c153 (which gave the identical result in this test) to
        # match the register every other verified profile in this file already
        # uses for chlorination_actual (cc24068402_chlorinator,
        # cc_energy_connect_bridged_chlorinator, cc25005502_chlorinator,
        # cc24042711_chlorinator) -- one fewer outlier in the catalog rather than
        # a second convention for the same feature.
        identifier_patterns=["CC24018506*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "orp": 170,  # Calibrated ORP — matches the app (c177 is raw).
                "temperature": 172,  # 315 = 31.5 °C.
                "ph": 165,  # Confirmed live pH probe reading — see profile comment.
                "salinity": 174,  # Confirmed live salinity — see profile comment.
                "chlorination_actual": 154,  # Real cell output % — confirmed 2026-08-07, see profile comment.
            },
            # 103 must be listed: specific_components is the exhaustive scan set
            # ([0,1,2,3] + this list), so an unlisted boost register is written but
            # never read back, leaving the switch snapping to off after each poll.
            "specific_components": [4, 8, 10, 11, 16, 20, 103, 154, 164, 165, 170, 172, 174, 245],
        },
        priority=90,
    ),
    "cc24018202_chlorinator": _standard_tecnolc2(
        ["CC24018202*"],
        priority=87,
        boost_mode=103,
        free_chlorine=178,
    ),
    "cc25113623_chlorinator": _standard_tecnolc2(
        ["CC25113623*"],
        priority=87,
        boost_mode=103,
    ),
    "cc24021110_chlorinator": _standard_tecnolc2(
        ["CC24021110*"],
        priority=88,
        boost_mode=103,
    ),
    "cc24042517_chlorinator": _standard_tecnolc2(
        ["CC24042517*"],  # AstralPool Clear Connect Evo 21g — Issue #51.
        priority=88,
        boost_mode=103,
        free_chlorine=178,
    ),
    "cc25002928_chlorinator": _standard_tecnolc2(
        ["CC25002928*"],  # Energy Connect 21 Scalable.
        priority=89,
        boost_mode=103,
    ),
    "cc25013923_chlorinator": _standard_tecnolc2(
        ["CC25013923*"],  # joaopg — Issue #14.
        priority=90,
        boost_mode=103,
    ),
    "cc25005502_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["CC25005502*"],  # alextoro82 — Issue #15.
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "boost_mode": 103,
            "skip_mode_select": True,
            # No pH/ORP probes.
            "skip_firmware": True,  # Firmware value not meaningful for this model.
            "sensors": {
                "temperature": 172,  # 66 = 6.6°C.
                "salinity": 174,  # 340 = 3.40 g/L.
                "chlorination_actual": 154,  # 70 = 70%.
            },
            "specific_components": [10, 103, 154, 172, 174],
        },
        priority=91,
    ),
    "cc_energy_connect_bridged_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Energy Connect bridged tecnoLC2 devices — Issue #36.
        # Confirmed on: CC24054221 (cortalys), CC24041107 (StenGarny).
        identifier_patterns=["CC24054221*", "CC24041107*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "on_off_component": 0,
            "chlorination_level": 10,
            "ph_setpoint": 157,  # Component 157 (÷10, e.g., 72 → 7.2 pH).
            "ph_setpoint_divisor": 10,  # This device uses ÷10 (not ÷100).
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # 686 → 6.86 pH.
                "temperature": 172,  # 136 → 13.6°C.
                "salinity": 160,  # 3580 → 3.58 g/L.
                "chlorination_actual": 154,  # 60 = 60%.
            },
            "sensor_divisors": {
                "salinity": 1000,  # Reports salinity in mg/L (÷1000 for g/L).
            },
            "specific_components": [0, 10, 152, 154, 157, 160, 165, 172],
        },
        priority=93,
    ),
    "cc24058902_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["CC24058902*"],  # Issue #35 — Enkil13.
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,
                "orp": 177,  # c177 for this model.
                "free_chlorine": 178,
                "temperature": 172,
                "salinity": 174,
            },
            "specific_components": [10, 16, 20, 103, 165, 172, 174, 177, 178],
        },
        priority=93,
    ),
    "cc24068402_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["CC24068402*"],  # Energy Connect tecnoLC2 — Issue #33.
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "orp_setpoint": 20,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,  # 680 = 6.80 pH.
                "orp": 170,
                "temperature": 172,  # 144 = 14.4°C.
                "salinity": 174,
                "chlorination_actual": 154,
            },
            "specific_components": [10, 16, 20, 103, 154, 165, 170, 172, 174],
        },
        priority=92,
    ),
    "cc24017504_chlorinator": _standard_tecnolc2(
        ["CC24017504*"],  # Energy Connect tecnoLC2 (with pH/ORP) — nicolasp.
        priority=92,
        boost_mode=103,
    ),
    "cc24000304_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Energy Connect tecnoLC2 without pH/ORP probes — Issue #52, corrected in #72
        # by @Srekcah007 after testing: uses the standard tecnoLC2 layout, not the
        # 164/185 variant first assumed. Matches both the bridge and the bridged child.
        identifier_patterns=["CC24000304*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "temperature": 172,
                "salinity": 174,
            },
            # Keep 165/170 in scan in case the user adds pH/ORP probes later.
            "specific_components": [10, 16, 20, 165, 170, 172, 174],
        },
        priority=88,
    ),
    "cc24042711_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["CC24042711*"],  # tecnoLC2 (AstralPool Clear Connect non-scalable) — Issue #25.
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "chlorination_level": 10,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "temperature": 172,  # 144 = 14.4°C.
                "salinity": 174,  # 310 = 3.10 g/L.
                "chlorination_actual": 154,
            },
            "specific_components": [10, 103, 154, 172, 174],
        },
        priority=92,
    ),
    "dm24008702_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Neolysis Connect (thing type domoticS2, bridged) — Issue #141 (@overcraft47).
        # Surfaced by the unverified-profile repair issue: the unit matched the generic
        # catch-all, whose *legacy* layout is in fact the right one for this domoticS2
        # family (c172 = pH, c177 = ORP, c183 = temperature, c185 = salinity) — unlike
        # the tecnoLC2 units. Same family as the SheepPool (DM24049704) but a distinct
        # layout: chlorination has split write/read registers (c4 desired / c164
        # reported) and there is no schedule component.
        # Reporter's component dump: c8 = pH setpoint (720 → 7.20), c11 = ORP setpoint
        # (700 mV), c172 = pH measured (722 → 7.22), c177 = ORP measured (539 mV),
        # c183 = water temperature (298 → 29.8 °C), c185 = salinity (316 → 3.16 g/L),
        # c178 = free chlorine (null — no probe fitted), c245 = boost.
        # NB: setpoints are read on c8/c11 (the actual targets), not on the measured
        # c172/c177 the catch-all wrongly reused — so the number entities show 7.20 /
        # 700, not the live readings.
        identifier_patterns=["DM24008702*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "chlorination_level": {"write": 4, "read": 164},  # c4 desired / c164 reported.
            # Mode on component 20: 0=OFF, 1=ON, 2=AUTO.
            "ph_setpoint": 8,  # c8 = 720 → 7.20 pH (target, distinct from measured c172).
            "orp_setpoint": 11,  # c11 = 700 mV (target, distinct from measured c177).
            "boost_mode": 245,
            "sensors": {
                "ph": 172,  # pH measured (÷100) — 722 → 7.22.
                "orp": 177,  # ORP measured (mV) — 539.
                "free_chlorine": 178,  # mg/L — null until a probe is fitted.
                "temperature": 183,  # Water temperature (°C × 10) — 298 → 29.8.
                "salinity": 185,  # Salinity (g/L × 100) — 316 → 3.16.
            },
            "specific_components": [4, 8, 11, 20, 164, 172, 177, 178, 183, 185, 245],
        },
        priority=90,
    ),
    "dm24086706_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Elite Connect Cell Guard LS12 (domoticS2) — Issue #242.
        # Controlled app tests: pH target c8 = 730 -> 740 -> 730; chlorination
        # target c4/c263 = 90 -> 80 -> 90 while actual production c164 stayed 0.
        # The app's embedded D2R UI also reads the chlorination target on c263
        # and writes c4. Keep targets separate from measured pH/ORP/production.
        # Only this serial prefix was exercised; do not match the whole family.
        identifier_patterns=["DM24086706*"],
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "salinity_min_production": 30,  # CellGuard manual, section 4: actual production, not target.
            "chlorination_level": {"write": 4, "read": 263},
            "ph_setpoint": 8,
            "orp_setpoint": 11,
            "boost_mode": 245,
            "sensors": {
                "ph": 172,
                "orp": 177,
                "free_chlorine": 178,  # Retain the existing entity; no usable reading observed.
                "temperature": 183,
                "salinity": 185,
                "chlorination_actual": 164,
            },
            "specific_components": [4, 8, 11, 20, 164, 172, 177, 178, 183, 185, 245, 263],
        },
        priority=90,
        # Keep full diagnostic downloads while the remaining controls are untested.
        verified=False,
    ),
    "dm24086206_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Provisional local profile for a second Elite Connect Cell Guard LS12.
        # App/read-only diagnostics agree on the target/measurement split used
        # above. This unit has not undergone the controlled write/restore tests.
        # Retain the existing controls; do not infer VSP or schedule support.
        identifier_patterns=["DM24086206*"],
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "salinity_min_production": 30,  # CellGuard manual, section 4: actual production, not target.
            "chlorination_level": {"write": 4, "read": 263},
            "ph_setpoint": 8,
            "orp_setpoint": 11,
            "boost_mode": 245,
            "sensors": {
                "ph": 172,
                "orp": 177,
                "free_chlorine": 178,
                "temperature": 183,
                "salinity": 185,
                "chlorination_actual": 164,
            },
            "specific_components": [4, 8, 11, 20, 164, 172, 177, 178, 183, 185, 245, 263],
        },
        priority=90,
        verified=False,
    ),
    "dm25008408_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Elite Connect Cell Guard (domoticS2) — Issue #242; capacity unconfirmed.
        # Changing only the app pH target 7.30 -> 7.50 yielded c8=750 with
        # measured pH on c172=736 (7.36). The same diagnostic has c4=c263=100
        # while actual production c164=82, supporting the target/output split.
        # Validated on hardware by the reporter (standard model, pH + salinity, no ORP):
        # pH target/measurement, chlorination write/readback/production and salinity
        # (valid only while the cell produces >= 30%). Boost/mode/auxiliaries untested.
        # DM25018810 (Issue #267, @ZorG85) — same CellGuard map, checked against the
        # app while the pump ran: pH target c8 (730), measured pH c172, ORP target c11
        # (750), measured ORP c177, chlorination target c4 (100 %) vs production c164,
        # water c183, salinity c185. Unlike DM25008408 this unit does have an ORP
        # probe; the profile already maps c11/c177, so the serial simply joins it.
        # Its filtration block also reports live state on c205 (c254 as fallback),
        # which is why the filtration sensor below is declared here (Issues #262/#267).
        identifier_patterns=["DM25008408*", "DM25018810*"],
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "salinity_min_production": 30,  # CellGuard manual, section 4: actual production, not target.
            "chlorination_level": {"write": 4, "read": 263},
            "ph_setpoint": 8,  # Target and measured pH both use the default divisor 100.
            "orp_setpoint": 11,
            "boost_mode": 245,
            "sensors": {
                "ph": 172,
                "orp": 177,
                "free_chlorine": 178,
                "temperature": 183,
                "salinity": 185,
                "chlorination_actual": 164,
            },
            # Live filtration state. On DM25018810 (Issue #262) c205 tracked the
            # schedule exactly — 1 inside 10:00-17:30, 0 outside, and 0 when the
            # unit was switched off by hand — with c254 switching in step as a
            # fallback. c20 is the *mode* (0 OFF / 2 AUTO), not the live state:
            # it stays 2 while the schedule is outside its window.
            "filtration_state": {"state": 205, "fallback": 254},
            "specific_components": [4, 8, 11, 20, 164, 172, 177, 178, 183, 185, 205, 245, 254, 263],
        },
        priority=90,
        verified=True,
    ),
    "dm25028908_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # pH-only domoticS2 chlorinator (thing type domoticS2, bridged) — Issue #144
        # (@MiguelCosta, cloud serial DM25028908.nn_1). Same split-register layout as
        # the Neolysis Connect (DM24008702): chlorination writes to c4 / reads back on
        # c164, mode on c20 (0=OFF / 1=ON / 2=AUTO), boost on c245. Unlike that unit
        # this one has no ORP probe and no salt: c11/c177 (ORP setpoint/measured) and
        # c178 (free chlorine) are null and salinity (c185) reads 0.0 g/L — so ORP is
        # not mapped. Values confirmed against the official app: chlorination 50 %
        # setpoint (c4) / 0 % actual (c164), pH setpoint 7.4 (c8), pH measured 7.04
        # (c172 ÷100), water temperature 28.7 °C (c183 ÷10).
        identifier_patterns=["DM25028908*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info"],
        features={
            "chlorination_level": {"write": 4, "read": 164},  # c4 desired / c164 reported.
            # Mode on component 20: 0=OFF, 1=ON, 2=AUTO.
            "ph_setpoint": 8,  # c8 = 740 → 7.40 pH (target, distinct from measured c172).
            "boost_mode": 245,
            "sensors": {
                "ph": 172,  # pH measured (÷100) — 704 → 7.04.
                "temperature": 183,  # Water temperature (°C × 10) — 287 → 28.7.
                "salinity": 185,  # Salinity (g/L × 100) — 0 on this saltless unit.
            },
            "specific_components": [4, 8, 20, 164, 172, 183, 185, 245],
        },
        priority=90,
    ),
    "dm24049704_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["DM24049704*"],  # Domotic S2 chlorinator (SheepPool).
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info", "time"],
        features={
            "chlorination_level": 4,
            # Mode on component 20: 0=OFF, 1=ON, 2=AUTO.
            "ph_setpoint": 8,  # 740 = 7.40 pH.
            "orp_setpoint": 11,  # 690 mV.
            "boost_mode": 245,
            "skip_signal": True,  # Component 2 is not RSSI for this device.
            "skip_firmware": True,  # Component 3 is not firmware for this device.
            "schedules": True,
            "schedule_component": 258,
            "schedule_count": 3,
            "sensors": {
                "ph": 172,  # 738 = 7.38 pH.
                "orp": 177,  # 740 mV.
                "temperature": 183,  # 42 = 4.2°C.
                "salinity": 185,
            },
            "specific_components": [4, 8, 11, 20, 172, 177, 183, 185, 245, 258],
        },
        priority=92,
    ),
    "lc25050627_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Gre SWGA chlorinator (tecnoLC2, no ORP probe) — PR #71 + Issue #76.
        # The same model carries a different cloud serial per unit (LC25050627,
        # LC24076417 / SWGA40, ...); add new ones here as they are reported.
        # c0   = ON/OFF switch.
        # c10  = chlorination level (0-100%).
        # c16  = pH setpoint (÷100).
        # c165 = pH measured (÷100) — e.g. 720 = 7.20 pH.
        # c172 = temperature (°C × 10) — e.g. 284 = 28.4°C (SWGA40: 218 = 21.8°C).
        # c174 = salinity (g/L × 100) — e.g. 536 = 5.36 g/L.
        # No ORP probe on this model (c20/c170/c177 are None/0).
        identifier_patterns=["LC25050627*", "LC24076417*"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "number", "sensor_info"],
        features={
            "on_off_component": 0,
            "chlorination_level": 10,
            "ph_setpoint": 16,
            "boost_mode": 103,
            "skip_mode_select": True,
            "sensors": {
                "ph": 165,
                "temperature": 172,
                "salinity": 174,
            },
            "specific_components": [0, 10, 16, 103, 165, 172, 174],
        },
        priority=90,
    ),
    "ns25_exo_chlorinator": DeviceConfig(
        device_type="chlorinator",
        identifier_patterns=["NS*"],
        # Cloud family id for the eXO line — it also covers GenSalt OT iQ and
        # Hydroxinator, whose serials do not start with NS.
        thing_type_patterns=["exr"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["switch", "select", "number", "sensor_info", "time"],
        features={
            "chlorination_level": 38,  # Production percentage (0-100%).
            "chlorination_max": 100,  # EXO uses 0-100% range.
            "chlorination_step": 5,  # Step 5% for EXO.
            # Boost/Low/Freeze live on c46/c45/c48, not on the c14 the first
            # attempt used (c14 is unreadable here and 403s on write). Each was
            # pinned by a capture where that register was the ONLY one to move
            # while the feature was toggled in the app (Issue #175, @Inervo).
            "boost_mode": 46,
            "boost_remaining": 51,  # Minutes left, 1438 on a fresh 24 h boost.
            # Unlike the CC/tecnoLC2 units, the eXO takes boost while it is in
            # AUTO — forcing it to ON first would silently drop the user's mode.
            "boost_requires_on_mode": False,
            "low_mode": 45,
            "freeze_protection": 48,
            # Auxiliary outputs: 0=OFF, 1=ON, 2=AUTO on both. c90/c91 carry what
            # each one is wired to as a plain string ('Lighting', 'Other', ...),
            # surfaced as an attribute (Issue #175, @Inervo).
            "aux_outputs": {"1": 30, "2": 31},
            "aux_labels": {"1": 90, "2": 91},
            # Auxiliary-output schedules: fixed registers independent of the pump
            # type (Aux 1 = c22, Aux 2 = c24), up to 2 slots per aux (Issue #174).
            "aux_schedule_components": {"1": 22, "2": 24},
            # ... unless the output is wired to a colour LED, which moves its
            # schedules to c23/c25 and carries the colour as a componentAction.
            # That accounts for all seven schedulers the unit declares (c19-c25).
            # Which register of a pair is live is resolved at runtime, from the
            # one that holds slots (helpers.resolve_aux_schedule_component).
            "aux_colour_schedule_components": {"1": 23, "2": 25},
            "aux_schedule_count": 2,
            # Heating, available once an aux output is assigned to it (c88).
            # c43 is the setpoint in whole °C: an isolated capture moved it
            # 27 -> 23 with nothing else changing (Issue #175, @Inervo).
            "heating_setpoint": 43,
            "heating_configured": 88,
            "mode_component": 13,
            "mode_mapping": {0: "off", 1: "auto", 2: "on"},  # EXO: 1=AUTO (confirmed).
            "orp_setpoint": 39,  # mV — e.g. 770.
            "ph_setpoint": 40,  # ÷10 — pH setpoint (72 = 7.2 target).
            "ph_setpoint_divisor": 10,  # EXO uses ÷10 (not ÷100 like CC chlorinators).
            "schedules": True,
            # Six slots per output, confirmed in the app (Issue #174, @Inervo).
            "schedule_count": 6,
            "schedule_component": 20,  # Fallback; the map below decides at runtime.
            # The eXO moves its pump/chlorination schedules by pump type, and
            # honours only the register matching the current configuration.
            # Stale entries survive a configuration change, so "whichever
            # register has content" cannot identify the live one — the pump-type
            # flags can. Confirmed across six captures: no pump c82/c83 both
            # false, simple pump c82 true, VS pump c83 true (Issue #174, @Inervo).
            "schedule_component_map": {
                "none": 19,  # Chlorination-only schedules.
                "simple": 20,
                "vs": 21,  # Carries componentActions with the target RPM.
                "simple_flag": 82,
                "vs_flag": 83,
            },
            "schedule_output_type": "output",  # pump/aux1/aux2.
            "exo_mode": True,
            # on_off_component removed — mode select (AUTO/ON/OFF) replaces ON/OFF switch.
            # Salinity is intentionally NOT mapped: the eXO iQ exposes no live salinity
            # over the API (the official app shows only pH/ORP/temperature and merely
            # raises a low-salt alarm). A full 76-register dump from an NS25 contains no
            # salinity-shaped value at all, which settles it (Issue #175, @Inervo).
            # c36 — once read as a frozen 2750 (2.75 g/L) "low-salt threshold" — is in
            # fact the pump RPM setpoint: it tracked 2750 → 2748 → 2413 as the pump was
            # reconfigured in that same capture. 2750 is simply the default speed, which
            # is why it looked static on two units for 10+ days (Issue #143, @AminShAT).
            "sensor_divisors": {
                "ph": 10,  # EXO reports pH * 10 (69 = 6.9 pH).
                "temperature": 1,  # EXO c64 is direct °C (14 = 14°C).
            },
            "sensors": {
                "ph": 62,  # ÷10 — 69 = 6.9 pH.
                "orp": 63,  # mV — 738 = 738 mV.
                "temperature": 64,  # Direct °C — 14 = 14°C.
            },
            "specific_components": [
                9,
                13,
                14,
                15,
                17,
                19,
                20,
                21,
                22,
                23,
                24,
                25,
                30,
                31,
                35,
                38,
                39,
                40,
                43,
                45,
                46,
                48,
                51,
                62,
                63,
                64,
                82,
                83,
                88,
                90,
                91,
            ],
        },
        priority=85,
    ),
    "tecno2_expert_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # Fluidra eXPERT + pH + ORP — Issue #253, @jlkalagan. The cloud labels this
        # family ``thingType: "tecno2"``, and it is a layout of its own: the unit's
        # registers stop at c127, so the catch-all ``chlorinator`` profile read
        # c164-c185, which do not exist here, and every probe stayed "Unknown".
        #
        # Identification is the family id alone: the reporter's diagnostics mask the
        # serial (``QS2***n_1``), and a ``QS2*`` prefix would claim any other unit of
        # that serial batch. "tecno2" is not a substring of "tecnoLC2", so the LC2
        # family keeps its own route (see the non-regression test).
        #
        # Every register below was pinned against the official app on a pair of
        # captures of the same unit — pump stopped with a No Flow alarm, then running.
        # The register values are (diag1 / diag2), with the app values in brackets:
        #   c2   chlorination setpoint (0-100%)       80 / 80     [80%]
        #   c54  actual production, 0 when stopped     0 / 80     [80%]
        #   c69  water temperature (°C × 10)         252 / 214   [21.4 °C]
        #   c78  salinity (g/L × 100)                0 / 416    [4.2 g/L]
        #   c96  pH setpoint (÷100)                  720 / 720   [7.20]
        #   c99  pH measured (÷100)                  321 / 698   [7.0]
        #   c110 ORP measured (mV)                   762 / 642   [642 mV]
        #   c111 ORP setpoint (mV)                   718 / 718   [718 mV]
        # c54 (actual production) is what drives the ``chlorinator_producing`` sensor.
        # The defaults of ``sensor/chlorinator.py`` already fit this family (pH ÷100,
        # ORP ÷1, temperature ÷10, salinity ÷100), so no ``sensor_divisors`` is needed.
        #
        # Deliberately NOT mapped — the captures do not isolate them:
        #   c108/c109 (600/855) and c53 (30) look like thresholds, c52 (80) is a
        #   second candidate for the chlorination setpoint, and the
        #   c45-c50/c75/c102/c103/c116 flags only ever tracked the No Flow alarm.
        #   Neither the OFF/ON/AUTO mode register nor a boost register is identified:
        #   writing a guess on a mode register silently overwrites the setpoints
        #   (Issue #195). Hence no ``switch``, no ``select`` and no ``boost_mode``,
        #   and ``entities`` carries only the controls that are mapped.
        #
        # ``verified`` stays False until the writes and those registers are confirmed
        # on hardware. To be confirmed too: the family also covers the Smart Next
        # (± pH/Rx); the mapping above was measured on an eXPERT + pH + ORP, and a
        # capture from a Smart Next would say whether it is shared. Keeping the
        # profile unverified also keeps this unit's full register dump in the
        # diagnostics, which is how the mapping was found in the first place.
        thing_type_patterns=["tecno2"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["number", "sensor_info"],
        features={
            "chlorination_level": 2,  # c2, read and written (the app's 80%).
            "cell_production_state": 54,  # Real production → `chlorinator_producing`.
            "ph_setpoint": 96,  # ÷100 — target, distinct from the c99 measurement.
            "orp_setpoint": 111,  # mV — target, distinct from the c110 measurement.
            "sensors": {
                "ph": 99,
                "orp": 110,
                "temperature": 69,
                "salinity": 78,
            },
            "specific_components": [2, 54, 69, 78, 96, 99, 110, 111],
        },
        priority=90,
        verified=False,
    ),
    "solo_chlorinator": DeviceConfig(
        device_type="chlorinator",
        # AstralPool Solo 25 (part 10881M, Australia) — Issue #297, @toddc1976.
        # The cloud labels it ``thingType: "heswc"`` (SKU ANZHESWC, device id
        # "SC26…fld_wc"). Its registers are c500-c582, so the catch-all profile read
        # c164-c185, which do not exist here, and every reading stayed unknown.
        #
        # The unit describes its own registers. Values from the reporter's dump, taken
        # with the pump running:
        #   c525  pump state                1
        #   c532  current chlorine output   60   (%)
        #   c533  estimated salinity        5508 (ppm; a shop test measured 5691)
        #   c534  water temperature         27   (whole °C)
        #
        # Read-only on purpose. c504 is the chlorine setpoint (60 %) and c501/c503 are
        # the pump and chlorinator modes, but no write was ever tried and the values
        # of both modes are unknown: writing a guess on a mode register silently
        # overwrites the setpoints (Issue #195). The pH and ORP registers exist but
        # this unit has neither probe (c517 = c554 = 0), so they are not mapped.
        #
        # Confirmed on hardware by the reporter over a full pump cycle: temperature,
        # chlorine output and both states match the unit and the app, and c525 and
        # c532 read 0 with the pump stopped. Neither shows a salinity figure, so that
        # one is only known to be plausible.
        thing_type_patterns=["heswc"],
        # No family_patterns — see the module note (Issue #216).
        components_range=25,
        required_components=[0, 1, 2, 3],
        entities=["sensor_info"],
        features={
            "read_only": True,  # Makes the schedule services refuse the unit too.
            "skip_mode_select": True,
            "skip_signal": True,  # c2 is a version string, not the RSSI.
            "skip_firmware": True,  # c3 is the SKU, not the firmware.
            "cell_production_state": 532,
            "filtration_state": {"state": 525},
            "sensors": {
                "temperature": 534,
                "salinity": 533,
                "chlorination_actual": 532,
            },
            "sensor_divisors": {
                "temperature": 1,  # Whole °C.
                "salinity": 1000,  # ppm → g/L.
            },
            "specific_components": [525, 532, 533, 534],
        },
        priority=90,
    ),
    # Standard tecnoLC2 layout applied by the component-signature fallback in
    # identifier.py: an unknown-serial chlorinator whose c8 (the domoticS2 pH setpoint)
    # is blank and whose c172 sits in the water-temperature band is really a tecnoLC2
    # unit, not a domoticS2 one, so it gets the correct pH/ORP/temperature/salinity
    # registers instead of the misreading catch-all. This profile is NEVER matched by
    # pattern (see the family_patterns reset below) — it is returned only by that
    # signature check, so it does not disturb normal serial/priority scoring.
    "tecnolc2_signature": _standard_tecnolc2([], priority=0, boost_mode=103),
}

# No family/serial pattern: identifier.py hands this profile out via the tecnoLC2
# component signature. Fluidra's own family id is the one pattern it carries: a
# unit the cloud labels thingType "tecnoLC2" scores it directly instead of the
# catch-all, so every view of the identification — the cached match included,
# which the diagnostics dump — names the profile actually applied (Issue #272).
# Serial-specific profiles still win on their 50-point identifier signal.
CHLORINATOR_CONFIGS["tecnolc2_signature"].family_patterns = []
CHLORINATOR_CONFIGS["tecnolc2_signature"].thing_type_patterns = ["tecnoLC2"]


# --- Registers read from the app's own UI config (plan 013, Pass 1) -----------
#
# The Fluidra app builds its tecnoLC2 screens from a `configFile` JSON that
# declares more registers than the integration ever scanned. Three blocks of it
# are read-only and decodable, so they are declared here for the whole lineup:
#
#   c252/c253 — UV lamp: c252 is the app's own display mask for the UV block
#               (0 hides it), c253 the lamp's running hours (factor 1).
#   c111/c118 — the two halves of the boost countdown the app joins into its
#               "Will set prod to max for 24h" label (minutes and hours).
#   c135/c244 — live state of the filtration block, 0 = stopped. The app hides
#               the block when c135 reads 0 and falls back to c244.
#
# None of them is verified on hardware yet: the operator's own pool carries no
# chlorinator (only an E30iQ pump), and the registers are absent from every
# diagnostics dump collected so far. Declaring them costs nothing on the wire —
# the bulk component fetch returns the whole register set anyway and only the
# scan list decides what is kept — and the entities are built to stay quiet when
# the register never answers: the UV counter reports unavailable, the UV mask and
# the filtration state report unknown rather than a made-up zero.
#
# The lineup is identified by its water-temperature register: c172 is the
# tecnoLC2 signature (the catch-all, the DM units and the eXO all read the
# temperature elsewhere), the same signal identifier.py uses to rescue an
# unknown-serial unit.
UV_LAMP_REGISTERS: dict[str, int] = {"present": 252, "running_hours": 253}
BOOST_COUNTDOWN_REGISTERS: dict[str, int] = {"hours": 118, "minutes": 111}
FILTRATION_STATE_REGISTERS: dict[str, int] = {"state": 135, "fallback": 244}


def _declare_tecnolc2_ui_registers() -> None:
    """Add the UI-config registers above to every tecnoLC2 chlorinator profile."""
    for config in CHLORINATOR_CONFIGS.values():
        features = config.features
        if features.get("sensors", {}).get("temperature") != 172:
            continue

        features["uv_lamp"] = dict(UV_LAMP_REGISTERS)
        features["filtration_state"] = dict(FILTRATION_STATE_REGISTERS)
        scan_ids = [*UV_LAMP_REGISTERS.values(), *FILTRATION_STATE_REGISTERS.values()]

        # The countdown only means something on a unit that has a boost at all.
        if features.get("boost_mode") is not None:
            features["boost_remaining_hours"] = dict(BOOST_COUNTDOWN_REGISTERS)
            scan_ids += list(BOOST_COUNTDOWN_REGISTERS.values())

        # specific_components is the exhaustive scan set: a register missing from
        # it is never read, whatever the entity asks for.
        specific = features.setdefault("specific_components", [])
        specific.extend(component for component in scan_ids if component not in specific)


_declare_tecnolc2_ui_registers()
