"""Per-family behavior objects for FluidraHeatPumpClimate.

One heat-pump family = one command set = one behavior class. The entity keeps
the family-agnostic scaffolding (optimistic state, error handling, HA
plumbing) and delegates every family-specific decision here. Behaviors are
stateless singletons: they receive the entity's ``device_data`` (and, for
writes, the api/device ids) on every call — statelessness is what allows
re-resolving the family on each access when identification firms up after
the first poll.
"""

from __future__ import annotations

from collections.abc import Callable
from math import isfinite
from typing import TYPE_CHECKING, Any

from homeassistant.components.climate.const import HVACAction, HVACMode

from .const import (
    LG_MODE_TO_VALUE,
    LG_PRESET_SMART_COOLING,
    LG_PRESET_SMART_HEAT_COOL,
    LG_PRESET_SMART_HEATING,
    Z260_MAX_TEMP,
    Z260_MIN_TEMP,
    Z260_TEMP_STEP,
    Z550_MAX_TEMP,
    Z550_MIN_TEMP,
    Z550_MODE_AUTO,
    Z550_MODE_COOLING,
    Z550_MODE_HEATING,
    Z550_STATE_COOLING,
    Z550_STATE_HEATING,
    Z550_STATE_IDLE,
    Z550_STATE_NO_FLOW,
    Z550_TEMP_STEP,
    Z650_MODE_TO_VALUE,
    Z650_PRESET_SMART,
    Z650_PRESET_SMART_PLUS,
)
from .device_registry import DeviceIdentifier

if TYPE_CHECKING:
    from .fluidra_api import FluidraPoolAPI

# Supplied by the entity: reads current_temperature/target_temperature
# (which include optimistic state), so the heuristic itself must stay on the
# entity — behaviors only get to call it.
InferHeatCoolAction = Callable[[], HVACAction]

# Component-14 preset values shared by LG Eco Elyo and Z260iQ, grouped by the
# HVAC mode they belong to (see LG_MODE_TO_VALUE).
LG_HEAT_VALUES = (0, 3, 4)  # Smart/Boost/Silence Heating
LG_COOL_VALUES = (1, 5, 6)  # Smart/Boost/Silence Cooling
LG_HEAT_COOL_VALUE = 2  # Smart Heat/Cool
LG_DEFAULT_PRESET = {
    HVACMode.HEAT: LG_PRESET_SMART_HEATING,
    HVACMode.COOL: LG_PRESET_SMART_COOLING,
    HVACMode.HEAT_COOL: LG_PRESET_SMART_HEAT_COOL,
}


def lg_preset_hvac_mode(value: object) -> HVACMode | None:
    """Return the HVAC mode a component-14 preset value belongs to."""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    if value in LG_HEAT_VALUES:
        return HVACMode.HEAT
    if value in LG_COOL_VALUES:
        return HVACMode.COOL
    if value == LG_HEAT_COOL_VALUE:
        return HVACMode.HEAT_COOL
    return None


def lg_preset_value_for_hvac_mode(hvac_mode: HVACMode, current_preset: str | None) -> int | None:
    """Return the component-14 value to write for an HVAC mode.

    Keeps the current preset when it already belongs to that mode (a Boost or
    Silence the user picked), else falls back to the Smart variant.
    """
    default = LG_DEFAULT_PRESET.get(hvac_mode)
    if default is None:
        return None
    current = LG_MODE_TO_VALUE.get(current_preset or "")
    if current is not None and lg_preset_hvac_mode(current) == hvac_mode:
        return current
    return LG_MODE_TO_VALUE[default]


class HeatPumpBehavior:
    """Command set for one heat-pump family.

    Also serves as the "standard" fallback implementation (heat_pump_reported
    -> is_heating -> is_running reads, start_pump/stop_pump writes): a family
    that behaves exactly like the fallback simply doesn't override anything.
    Plain base class (not ABC) — every method already has a concrete default
    body, so there is nothing to declare abstract (ruff B024).
    """

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT]
    min_temp: float = 10.0
    max_temp: float = 40.0
    temp_step: float = 1.0

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode | None:
        """Return current hvac operation mode (standard heat pump logic).

        1. Priority: heat_pump_reported (specific heat pump state)
        2. Fallback: is_heating (compatibility)
        3. Fallback: is_running (état général)
        """
        heat_pump_reported = device_data.get("heat_pump_reported")
        if heat_pump_reported is not None:
            if heat_pump_reported:
                return HVACMode.HEAT
            return HVACMode.OFF

        if device_data.get("is_heating", False):
            return HVACMode.HEAT

        if device_data.get("is_running", False):
            return HVACMode.HEAT

        return HVACMode.OFF

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction | None:
        """Return the current hvac action (standard heat pump logic)."""
        if device_data.get("is_heating", False):
            return HVACAction.HEATING
        return HVACAction.OFF

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Write the new hvac mode (standard heat pump: start/stop pump).

        Returns ``None`` for a mode this family doesn't support: the caller
        clears the optimistic state silently, without raising or refreshing —
        mirroring the pre-refactor early ``return`` in that branch.
        """
        if hvac_mode == HVACMode.HEAT:
            return await api.start_pump(device_id)
        if hvac_mode == HVACMode.OFF:
            return await api.stop_pump(device_id)
        return None


class StandardBehavior(HeatPumpBehavior):
    """Standard heat pump (LG detected as a generic pump, unknown families).

    No overrides: this is exactly the fallback implementation carried by
    ``HeatPumpBehavior``. Kept as an explicit class (instead of using the
    base directly) so ``resolve_behavior`` and callers have a name for it.
    """


class Z550Behavior(HeatPumpBehavior):
    """Z550iQ+ command set: components 21 (on/off), 16 (mode), 61 (state)."""

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.HEAT_COOL]
    min_temp: float = Z550_MIN_TEMP
    max_temp: float = Z550_MAX_TEMP
    temp_step: float = Z550_TEMP_STEP

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """Z550iQ+ specific mode handling."""
        # Check if heat pump is ON (component 21)
        heat_pump_reported = device_data.get("heat_pump_reported")
        if not heat_pump_reported:
            return HVACMode.OFF

        # Get mode from component 16: 0=heating, 1=cooling, 2=auto
        z550_mode = device_data.get("z550_mode_reported")
        if z550_mode == Z550_MODE_HEATING:
            return HVACMode.HEAT
        if z550_mode == Z550_MODE_COOLING:
            return HVACMode.COOL
        if z550_mode == Z550_MODE_AUTO:
            return HVACMode.HEAT_COOL
        # Default to HEAT if mode unknown but pump is ON
        return HVACMode.HEAT

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction:
        """Z550iQ+ uses component 61 for detailed state."""
        z550_state = device_data.get("z550_state_reported")
        if z550_state == Z550_STATE_HEATING:
            return HVACAction.HEATING
        if z550_state == Z550_STATE_COOLING:
            return HVACAction.COOLING
        # No flow: the unit is powered but circulation is blocked (typically an
        # external pump is off). Report IDLE — like the Z260 no-flow alarm — so
        # it doesn't read as switched off (Issue #88).
        if z550_state == Z550_STATE_NO_FLOW:
            return HVACAction.IDLE
        if z550_state == Z550_STATE_IDLE:
            return HVACAction.IDLE
        return HVACAction.OFF

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Z550iQ+ specific mode handling."""
        if hvac_mode == HVACMode.OFF:
            # Turn OFF: component 21 = 0
            return await api.control_device_component(device_id, 21, 0)

        # Turn ON first: component 21 = 1
        success = await api.control_device_component(device_id, 21, 1)
        if success:
            # Set mode: component 16 (0=heating, 1=cooling, 2=auto)
            mode_value: int | None = None
            if hvac_mode == HVACMode.HEAT:
                mode_value = Z550_MODE_HEATING
            elif hvac_mode == HVACMode.COOL:
                mode_value = Z550_MODE_COOLING
            elif hvac_mode == HVACMode.HEAT_COOL:
                mode_value = Z550_MODE_AUTO
            if mode_value is not None:
                success = await api.control_device_component(device_id, 16, mode_value)
                if not success:
                    # Power was just turned on but the mode write failed:
                    # roll power back off so the physical device matches the
                    # reverted optimistic UI instead of running in a stale mode.
                    await api.control_device_component(device_id, 21, 0)
        return success


class Z350Behavior(Z550Behavior):
    """Z350iQ: the Z550iQ registers, but a heat-only unit.

    It shares c21 (on/off), c37/c40 (water/air) and c61 (running state) with the
    Z550iQ, so everything else is inherited. What it does NOT share is the
    meaning of c16: on the Z550iQ that register selects heating/cooling/auto,
    while on the Z350iQ it selects Boost/Silence/Smart — how hard the unit
    works, not what it does. This line has no cooling at all.

    Reading c16 as an HVAC mode would therefore report a Z350iQ running in
    Silence as "cool" and one in Smart as "heat_cool". So the mode is taken from
    the power register alone, and c16 is surfaced as a plain attribute instead
    (see climate.py). It is not written either: the reporter confirmed the three
    values by reading them, and nothing establishes that the register accepts a
    write — the Z550iQ's own c17 answers 403 (Issues #56, #88).

    Measured on a live unit for Issue #221.
    """

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT]

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """ON/OFF only — c21 is the whole story on a heat-only unit."""
        return HVACMode.HEAT if device_data.get("heat_pump_reported") else HVACMode.OFF

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Write the power register and nothing else.

        The Z550iQ path would follow up with a mode write on c16, which here
        would change how hard the unit runs as a side effect of turning it on.
        """
        return await api.control_device_component(device_id, 21, 0 if hvac_mode == HVACMode.OFF else 1)


# Live compressor state on c75, confirmed on a Z250iQ across Boost/Silent and
# Heating/Cooling (Issue #139, @Kal42). Only these three values are mapped: a
# transient 8 was observed right after a mode change and never explained, so
# anything else falls through to the mode-derived action.
COMPRESSOR_STATE_ACTIONS = {
    0: HVACAction.IDLE,
    16: HVACAction.HEATING,
    24: HVACAction.COOLING,
}


class Z260iqBehavior(HeatPumpBehavior):
    """Z260iQ/Z250iQ command set: components 13 (on/off), 14 (mode/preset), 28 (no-flow), 67 (air temp)."""

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.HEAT_COOL]
    min_temp: float = Z260_MIN_TEMP
    max_temp: float = Z260_MAX_TEMP
    temp_step: float = Z260_TEMP_STEP

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """Z260iQ: ON/OFF from component 13, mode from component 14."""
        heat_pump_reported = device_data.get("heat_pump_reported")
        if heat_pump_reported is not None and not bool(heat_pump_reported):
            return HVACMode.OFF
        mode_value = device_data.get("z260iq_mode_value")
        if mode_value is not None:
            # 0=Smart Heat, 3=Boost Heat, 4=Silence Heat → HEAT
            # 1=Smart Cool, 5=Boost Cool, 6=Silence Cool → COOL
            # 2=Smart H+C → HEAT_COOL
            if mode_value in (0, 3, 4):
                return HVACMode.HEAT
            if mode_value in (1, 5, 6):
                return HVACMode.COOL
            if mode_value == 2:
                return HVACMode.HEAT_COOL
        # Fallback: if ON, assume HEAT
        return HVACMode.HEAT if bool(heat_pump_reported) else HVACMode.OFF

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction:
        """Report the live compressor state (c75), falling back to the mode.

        c14 only says which mode the unit was set to, so deriving the action
        from it reports HEATING while the unit sits idle at its setpoint —
        the original complaint on Issue #139. c75 reports what the compressor
        is actually doing, so it wins whenever it holds a value confirmed on
        hardware. Not is_heating either — that reports HEATING on a unit that
        is actively cooling.
        """
        heat_pump_reported = device_data.get("heat_pump_reported")
        if heat_pump_reported is not None and not bool(heat_pump_reported):
            return HVACAction.OFF
        if device_data.get("no_flow_alarm"):
            return HVACAction.IDLE
        compressor_state = device_data.get("compressor_state")
        if compressor_state in COMPRESSOR_STATE_ACTIONS:
            return COMPRESSOR_STATE_ACTIONS[compressor_state]
        mode_value = device_data.get("z260iq_mode_value")
        if mode_value in (1, 5, 6):  # Smart/Boost/Silence Cool
            return HVACAction.COOLING
        if mode_value in (0, 3, 4):  # Smart/Boost/Silence Heat
            return HVACAction.HEATING
        if mode_value == 2:  # Smart Heat+Cool: infer direction from temps
            return infer_heat_cool()
        return HVACAction.HEATING if bool(heat_pump_reported) else HVACAction.OFF

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Z260iQ: ON/OFF via component 13, mode via component 14."""
        if hvac_mode == HVACMode.OFF:
            return await api.control_device_component(device_id, 13, 0)

        mode_value = lg_preset_value_for_hvac_mode(hvac_mode, current_preset)
        if mode_value is None:
            return None

        success = await api.control_device_component(device_id, 14, mode_value)
        if success:
            success = await api.control_device_component(device_id, 13, 1)
        return success


class LgBehavior(HeatPumpBehavior):
    """LG-style heat pumps with a controllable preset (component 14).

    Bounds/hvac_modes/write path are identical to the standard fallback (the
    on/off write is the same start_pump/stop_pump as any other pump; preset
    writes go through the entity's separate async_set_preset_mode). Only the
    reads differ, since they can also derive state from pump_reported and the
    component-14 direction value.
    """

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """Use multiple sources like the switch, for heat pumps with preset modes."""
        # 1. heat_pump_reported from real-time polling
        heat_pump_reported = device_data.get("heat_pump_reported")
        if heat_pump_reported is not None:
            return HVACMode.HEAT if bool(heat_pump_reported) else HVACMode.OFF

        # 2. pump_reported (fallback for LG detected as pump)
        pump_reported = device_data.get("pump_reported")
        if pump_reported is not None:
            return HVACMode.HEAT if bool(pump_reported) else HVACMode.OFF

        # 3. is_running (base state for pumps)
        if device_data.get("is_running", False):
            return HVACMode.HEAT

        # 4. Fallback on is_heating
        return HVACMode.HEAT if device_data.get("is_heating", False) else HVACMode.OFF

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction:
        """Decode the same component-14 direction values as Z260iQ."""
        on = device_data.get("heat_pump_reported")
        if on is None:
            on = device_data.get("pump_reported")
        if on is None:
            on = device_data.get("is_running")
        if not on:
            return HVACAction.OFF
        components = device_data.get("components", {})
        reported = components.get("14", {}).get("reportedValue") if isinstance(components, dict) else None
        if reported in (1, 5, 6):  # cooling presets
            return HVACAction.COOLING
        if reported == 2:  # heat_cool: infer direction from temps
            return infer_heat_cool()
        return HVACAction.HEATING


class LgCoolingBehavior(LgBehavior):
    """LG Eco Elyo: the component-14 presets also select cooling.

    The presets carry the direction (Smart/Boost/Silence Heating or Cooling,
    Smart Heat/Cool), so the HVAC mode follows the preset and setting a mode
    writes the matching preset before switching the unit on (Issue #266).
    """

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT, HVACMode.COOL, HVACMode.HEAT_COOL]

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """ON/OFF like other LG units, direction from the component-14 preset."""
        mode = super().hvac_mode(device_data)
        if mode == HVACMode.OFF:
            return mode
        components = device_data.get("components", {})
        reported = components.get("14", {}).get("reportedValue") if isinstance(components, dict) else None
        return lg_preset_hvac_mode(reported) or HVACMode.HEAT

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Write the preset for the mode on component 14, then switch the unit on."""
        if hvac_mode == HVACMode.OFF:
            return await api.stop_pump(device_id)
        mode_value = lg_preset_value_for_hvac_mode(hvac_mode, current_preset)
        if mode_value is None:
            return None
        success = await api.control_device_component(device_id, 14, mode_value)
        if success:
            success = await api.start_pump(device_id)
        return success


class ProElyoTouchBehavior(HeatPumpBehavior):
    """Pro Elyo Touch command set: c29 (on/off), c68 (compressor) — Issue #284.

    c29 says whether the unit is enabled; c68 says whether the compressor is
    actually running. An enabled unit with a stopped compressor is IDLE, not
    OFF, and an unknown c68 must not be reported as heating.
    """

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT]
    min_temp: float = 10.0
    max_temp: float = 40.0

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode:
        """Follow c29, with heat_pump_reported as the decoded equivalent."""
        enabled = device_data.get("heat_pump_enabled")
        if enabled is None:
            enabled = device_data.get("heat_pump_reported")
        return HVACMode.HEAT if enabled else HVACMode.OFF

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction:
        """Follow c68 for the live compressor state (2=running, 0=stopped)."""
        if not device_data.get("heat_pump_reported"):
            return HVACAction.OFF
        if device_data.get("compressor_state") == 2:
            return HVACAction.HEATING
        return HVACAction.IDLE


class Z650iqBehavior(HeatPumpBehavior):
    """Z650iQ command set: component 10 (on/off), 14 (mode/preset).

    The manual (H0872300, section 2.4.4) and app distinguish automatic
    heating/cooling in Smart+ from the three heating-only presets. c14 is
    still a preset, not the current thermal direction: in particular,
    Boost must never be interpreted as cooling (Issue #233).
    c32 reports compressor modulation; c10 alone only means enabled.
    """

    hvac_modes: list[HVACMode] = [HVACMode.OFF, HVACMode.HEAT, HVACMode.HEAT_COOL]
    min_temp: float = 15.0
    max_temp: float = 35.0
    temp_step: float = 0.5

    def hvac_mode(self, device_data: dict[str, Any]) -> HVACMode | None:
        """Report the selected operating mode, without inventing missing data."""
        enabled = device_data.get("heat_pump_reported")
        if enabled == 0:
            return HVACMode.OFF
        if enabled != 1:
            return None
        preset = device_data.get("z260iq_mode_value")
        if isinstance(preset, bool) or not isinstance(preset, int):
            return None
        if preset == 0:
            return HVACMode.HEAT_COOL
        if preset in (1, 2, 3):
            return HVACMode.HEAT
        return None

    def compressor_running(self, device_data: dict[str, Any]) -> bool | None:
        """Use valid modulation to distinguish an enabled unit from activity."""
        enabled = device_data.get("heat_pump_reported")
        if enabled == 0:
            return False
        if enabled != 1:
            return None
        if device_data.get("no_flow_alarm"):
            return False
        # Prefer the raw register when present: a null/invalid update must
        # not fall back to a previous decoded value retained by the coordinator.
        component = device_data.get("components", {}).get("32")
        modulation = (
            component.get("reportedValue") if isinstance(component, dict) else device_data.get("compressor_modulation")
        )
        if (
            isinstance(modulation, bool)
            or not isinstance(modulation, (int, float))
            or not isfinite(modulation)
            or not 0 <= modulation <= 100
        ):
            return None
        return modulation > 0

    def hvac_action(self, device_data: dict[str, Any], infer_heat_cool: InferHeatCoolAction) -> HVACAction | None:
        """Report idle/activity; Smart+ direction needs a confirmed register."""
        if device_data.get("heat_pump_reported") == 0:
            return HVACAction.OFF
        running = self.compressor_running(device_data)
        if running is False:
            return HVACAction.IDLE
        if running and self.hvac_mode(device_data) == HVACMode.HEAT:
            return HVACAction.HEATING
        # A temperature delta describes demand, not actual thermal direction.
        # Do not infer cooling (or heating) in Smart+, even with an active compressor.
        return None

    async def async_set_hvac_mode(
        self,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
        hvac_mode: HVACMode,
        current_preset: str | None,
    ) -> bool | None:
        """Select heating or automatic heating/cooling, then enable the unit.

        start_pump/stop_pump resolve the on/off register from the profile's
        "on_off_component" (c10 here), so this stays family-agnostic.
        """
        if hvac_mode == HVACMode.OFF:
            return await api.stop_pump(device_id)
        if hvac_mode == HVACMode.HEAT_COOL:
            mode_value = Z650_MODE_TO_VALUE[Z650_PRESET_SMART_PLUS]
        elif hvac_mode == HVACMode.HEAT:
            # Preserve a heating-only preset, but leave Smart+ when HEAT is
            # explicitly requested. A simple turn_on does not change presets.
            mode_value = Z650_MODE_TO_VALUE.get(current_preset or "", Z650_MODE_TO_VALUE[Z650_PRESET_SMART])
            if mode_value == Z650_MODE_TO_VALUE[Z650_PRESET_SMART_PLUS]:
                mode_value = Z650_MODE_TO_VALUE[Z650_PRESET_SMART]
        else:
            # No independent cooling-only command has been established.
            return None

        success = await api.control_device_component(device_id, 14, mode_value)
        if success:
            success = await api.start_pump(device_id)
        return success


# Behaviors are stateless: one singleton per family is enough.
Z550_BEHAVIOR = Z550Behavior()
Z350_BEHAVIOR = Z350Behavior()
Z260IQ_BEHAVIOR = Z260iqBehavior()
Z650IQ_BEHAVIOR = Z650iqBehavior()
PRO_ELYO_TOUCH_BEHAVIOR = ProElyoTouchBehavior()
LG_BEHAVIOR = LgBehavior()
LG_COOLING_BEHAVIOR = LgCoolingBehavior()
STANDARD_BEHAVIOR = StandardBehavior()


def resolve_behavior(device_data: dict[str, Any]) -> HeatPumpBehavior:
    """Resolve the behavior for a device, re-checked on every access.

    Identification can change between the first poll (empty components, no
    comp-7 signature yet) and later ones; DeviceIdentifier.identify_device is
    cached, so re-resolving on every property/action access is cheap and
    mirrors the pre-refactor per-property has_feature() checks. Precedence
    order matches the original dispatch: z350_mode, then z550_mode, then
    z650iq_mode (before
    z260iq_mode since it also sets z260iq_mode=True), then z260iq_mode, then
    lg_cooling (before preset_modes, which it also sets), then preset_modes,
    else standard.
    """
    # Dedicated register maps first: these features are only set by one profile.
    if DeviceIdentifier.has_feature(device_data, "pro_elyo_touch"):
        return PRO_ELYO_TOUCH_BEHAVIOR
    # z350_mode before z550_mode: a Z350iQ sets both (it borrows the Z550iQ
    # register decoding) but must not inherit its c16 mode semantics.
    if DeviceIdentifier.has_feature(device_data, "z350_mode"):
        return Z350_BEHAVIOR
    if DeviceIdentifier.has_feature(device_data, "z550_mode"):
        return Z550_BEHAVIOR
    if DeviceIdentifier.has_feature(device_data, "z650iq_mode"):
        return Z650IQ_BEHAVIOR
    if DeviceIdentifier.has_feature(device_data, "z260iq_mode"):
        return Z260IQ_BEHAVIOR
    if DeviceIdentifier.has_feature(device_data, "lg_cooling"):
        return LG_COOLING_BEHAVIOR
    if DeviceIdentifier.has_feature(device_data, "preset_modes"):
        return LG_BEHAVIOR
    return STANDARD_BEHAVIOR
