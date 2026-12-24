"""Number platform for Fluidra Pool integration."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

import aiohttp
from homeassistant.components.number import NumberDeviceClass, NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, UnitOfElectricPotential, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .api_resilience import FluidraError
from .const import DEVICE_TYPE_CHLORINATOR, DEVICE_TYPE_LIGHT, DOMAIN, FluidraPoolConfigEntry
from .coordinator import FluidraDataUpdateCoordinator
from .device_registry import DeviceIdentifier
from .entity import FluidraPoolControlEntity
from .helpers import resolve_component_rw
from .platform_setup import async_setup_dynamic_platform

if TYPE_CHECKING:
    from .fluidra_api import FluidraPoolAPI

_LOGGER = logging.getLogger(__name__)

PARALLEL_UPDATES = 0  # Coordinator handles all updates


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: FluidraPoolConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up Fluidra Pool number entities, including devices added later."""
    coordinator = config_entry.runtime_data.coordinator

    def _build(pool_id: str, device: dict[str, Any]) -> list[NumberEntity]:
        """Create number entities for one device."""
        entities: list[NumberEntity] = []
        device_id = device["device_id"]

        config = DeviceIdentifier.identify_device(device)
        device_type = config.device_type if config else device.get("type", "")

        # Chlorinator chlorination level — skip read-only probes (e.g. Blue
        # Connect) that declare no "number" entity and do not dose.
        if device_type == DEVICE_TYPE_CHLORINATOR and DeviceIdentifier.should_create_entity(device, "number"):
            entities.append(FluidraChlorinatorLevelNumber(coordinator, coordinator.api, pool_id, device_id))
            # Only add pH/ORP setpoints if the device has these features
            if DeviceIdentifier.get_feature(device, "ph_setpoint"):
                entities.append(FluidraChlorinatorPhSetpoint(coordinator, coordinator.api, pool_id, device_id))
            if DeviceIdentifier.get_feature(device, "orp_setpoint"):
                entities.append(FluidraChlorinatorOrpSetpoint(coordinator, coordinator.api, pool_id, device_id))
            if DeviceIdentifier.get_feature(device, "heating_setpoint"):
                entities.append(FluidraHeatingSetpoint(coordinator, coordinator.api, pool_id, device_id))

        # LumiPlus Connect effect speed control
        if device_type == DEVICE_TYPE_LIGHT:
            entities.append(FluidraLightEffectSpeed(coordinator, coordinator.api, pool_id, device_id))

        return entities

    await async_setup_dynamic_platform(config_entry, async_add_entities, _build)


class FluidraChlorinatorLevelNumber(FluidraPoolControlEntity, NumberEntity):
    """Number entity for chlorinator chlorination level (0-100%)."""

    def __init__(
        self,
        coordinator: FluidraDataUpdateCoordinator,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
    ) -> None:
        """Initialize the chlorinator level control."""
        super().__init__(coordinator, api, pool_id, device_id)

        self._attr_unique_id = f"fluidra_{self._device_id}_chlorination_level"
        self._attr_translation_key = "chlorination_level"
        self._attr_mode = NumberMode.SLIDER
        self._attr_native_min_value = 0
        self._attr_native_max_value = DeviceIdentifier.get_feature(self.device_data, "chlorination_max", 100)
        # The advertised UI step must equal the rounding step applied on write,
        # otherwise the user can pick a value the device silently quantizes
        # (devices only accept multiples of the configured step, default 10).
        self._chlorination_step = DeviceIdentifier.get_feature(self.device_data, "chlorination_step", 10)
        self._attr_native_step = self._chlorination_step
        self._attr_native_unit_of_measurement = PERCENTAGE
        # Chlorination level is a dimensionless dosage percentage — no standard
        # device_class fits (POWER_FACTOR is electrical and misleads the frontend).
        self._attr_device_class = None

    def _level_components(self) -> tuple[int, int]:
        """Resolve (read, write) components, supporting int or dict feature shapes."""
        cfg = DeviceIdentifier.get_feature(self.device_data, "chlorination_level", 10)
        return resolve_component_rw(cfg)

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.async_write_ha_state()

    @property
    def native_value(self) -> float | None:
        """Return the current chlorination level."""
        # Read component from device config (int or {"read","write"} dict; default 10).
        read_component, _ = self._level_components()

        components = self.device_data.get("components", {})
        component_data = components.get(str(read_component), {})
        value = component_data.get("desiredValue", component_data.get("reportedValue", 0))

        return float(value)

    async def async_set_native_value(self, value: float) -> None:
        """Set chlorination level."""
        self._ensure_pool_writable()
        # Write component from device config (int or {"read","write"} dict; default 10).
        _, write_component = self._level_components()

        # Round to nearest step value (UI step matches this rounding).
        step = self._chlorination_step
        int_value = round(value / step) * step
        # Re-clamp after rounding: round-to-step can push a value above the
        # advertised max when the max is not an exact multiple of the step.
        int_value = int(max(self._attr_native_min_value, min(int_value, self._attr_native_max_value)))

        try:
            success = await self._api.control_device_component(self._device_id, write_component, int_value)
        except (aiohttp.ClientError, TimeoutError, FluidraError) as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed") from err
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.debug("Failed to set chlorination level for %s", self._device_id)
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

    @property
    def icon(self) -> str:
        """Return the icon."""
        return "mdi:water-percent"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return state attributes."""
        read_component, write_component = self._level_components()
        return {
            "read_component": read_component,
            "write_component": write_component,
            "device_id": self._device_id,
        }


class FluidraChlorinatorPhSetpoint(FluidraPoolControlEntity, NumberEntity):
    """Number entity for chlorinator pH setpoint control."""

    def __init__(
        self,
        coordinator: FluidraDataUpdateCoordinator,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
    ) -> None:
        """Initialize the pH setpoint control."""
        super().__init__(coordinator, api, pool_id, device_id)

        self._attr_unique_id = f"fluidra_{self._device_id}_ph_setpoint"
        self._attr_translation_key = "ph_setpoint"
        self._attr_mode = NumberMode.SLIDER

        # pH range: 7.0-7.8 (typical pool values)
        self._attr_native_min_value = 7.0
        self._attr_native_max_value = 7.8
        self._attr_native_step = 0.1
        self._attr_native_unit_of_measurement = None
        self._attr_device_class = None

    @property
    def native_value(self) -> float | None:
        """Return the current pH setpoint."""
        # Get component config dynamically
        ph_config = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint", {"write": 8, "read": 172})
        read_component, _ = resolve_component_rw(ph_config)

        components = self.device_data.get("components", {})
        component_data = components.get(str(read_component), {})
        # Use desiredValue preferentially to show immediate UI feedback
        raw_value = component_data.get("desiredValue", component_data.get("reportedValue"))

        if raw_value is None:
            return None

        # Divisor: 100 by default (e.g., 720 = 7.20), 10 for EXO (e.g., 72 = 7.2)
        divisor = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint_divisor", 100)

        try:
            value: float = float(raw_value) / divisor
        except (ValueError, TypeError):
            _LOGGER.debug("Failed to parse pH setpoint value %s for %s", raw_value, self._device_id)
            return None
        return value

    async def async_set_native_value(self, value: float) -> None:
        """Set the pH setpoint."""
        self._ensure_pool_writable()
        # Convert pH value to API format
        divisor = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint_divisor", 100)
        int_value = int(value * divisor)

        # Get component config dynamically
        ph_config = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint", {"write": 8, "read": 172})
        _, write_component = resolve_component_rw(ph_config)

        try:
            success = await self._api.control_device_component(self._device_id, write_component, int_value)
        except (aiohttp.ClientError, TimeoutError, FluidraError) as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed") from err
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.debug("Failed to set pH setpoint for %s", self._device_id)
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

    @property
    def icon(self) -> str:
        """Return the icon for the entity."""
        return "mdi:ph"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        # Get component config dynamically
        ph_config = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint", {"write": 8, "read": 172})
        read_component, write_component = resolve_component_rw(ph_config)

        # The current measurement can live on a different register and scale
        # from the target. Preserve the legacy fallback for profiles without a
        # measurement mapping.
        sensors = DeviceIdentifier.get_feature(self.device_data, "sensors", {})
        measurement_component = sensors.get("ph", read_component)
        components = self.device_data.get("components", {})
        component_data = components.get(str(measurement_component), {})
        raw_reading = component_data.get("reportedValue")

        current_ph = None
        if raw_reading is not None:
            if "ph" in sensors:
                divisors = DeviceIdentifier.get_feature(self.device_data, "sensor_divisors", {})
                divisor = divisors.get("ph", 100)
            else:
                divisor = DeviceIdentifier.get_feature(self.device_data, "ph_setpoint_divisor", 100)
            try:
                current_ph = float(raw_reading) / divisor
            except (ValueError, TypeError):
                _LOGGER.debug("Failed to parse pH reading: %s", raw_reading)

        return {
            "ph_range": "6.8-7.6",
            "read_component": read_component,
            "write_component": write_component,
            "current_ph_reading": current_ph,
            "device_id": self._device_id,
        }


class FluidraHeatingSetpoint(FluidraPoolControlEntity, NumberEntity):
    """Heating setpoint for a chlorinator driving a heater through an aux output.

    The eXO iQ carries this on c43 in whole degrees Celsius. Proven by an
    isolated capture: changing only the setpoint in the app moved c43 from 27 to
    23 and nothing else but the RSSI and the clock (Issue #175, @Inervo).
    """

    _attr_translation_key = "heating_setpoint"
    _attr_icon = "mdi:thermometer-water"
    _attr_mode = NumberMode.SLIDER
    _attr_device_class = NumberDeviceClass.TEMPERATURE
    _attr_native_unit_of_measurement = UnitOfTemperature.CELSIUS
    _attr_native_step = 1

    def __init__(
        self,
        coordinator: FluidraDataUpdateCoordinator,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
    ) -> None:
        """Initialize the heating setpoint control."""
        super().__init__(coordinator, api, pool_id, device_id)
        self._attr_unique_id = f"fluidra_{self._device_id}_heating_setpoint"
        self._attr_native_min_value = DeviceIdentifier.get_feature(self.device_data, "heating_min_temp", 15)
        self._attr_native_max_value = DeviceIdentifier.get_feature(self.device_data, "heating_max_temp", 32)

    def _component(self) -> int | None:
        """Return the setpoint register, if the profile declares one."""
        component = DeviceIdentifier.get_feature(self.device_data, "heating_setpoint", None)
        return int(component) if component is not None else None

    @property
    def available(self) -> bool:
        """Only available once the unit reports heating as configured.

        An aux output has to be assigned to heating on the device itself before
        this setpoint means anything; c88 flips to True when it is. The register
        stays readable either way, so this reflects a real state rather than
        hiding a broken entity.
        """
        if not super().available:
            return False
        flag = DeviceIdentifier.get_feature(self.device_data, "heating_configured", None)
        if flag is None:
            return True
        components = self.device_data.get("components", {})
        return bool(components.get(str(flag), {}).get("reportedValue"))

    @property
    def native_value(self) -> float | None:
        """Return the current heating setpoint."""
        component = self._component()
        if component is None:
            return None
        components = self.device_data.get("components", {})
        data = components.get(str(component), {})
        raw = data.get("desiredValue", data.get("reportedValue"))
        if raw is None:
            return None
        try:
            return float(raw)
        except (ValueError, TypeError):
            _LOGGER.debug("Failed to parse heating setpoint %s for %s", raw, self._device_id)
            return None

    async def async_set_native_value(self, value: float) -> None:
        """Set the heating setpoint."""
        self._ensure_pool_writable()
        component = self._component()
        if component is None:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

        try:
            success = await self._api.control_device_component(self._device_id, component, int(value))
        except (aiohttp.ClientError, TimeoutError, FluidraError) as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed") from err
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.debug("Failed to set heating setpoint for %s", self._device_id)
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        return {"component": self._component(), "device_id": self._device_id}


class FluidraChlorinatorOrpSetpoint(FluidraPoolControlEntity, NumberEntity):
    """Number entity for chlorinator ORP/Redox setpoint control."""

    def __init__(
        self,
        coordinator: FluidraDataUpdateCoordinator,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
    ) -> None:
        """Initialize the ORP setpoint control."""
        super().__init__(coordinator, api, pool_id, device_id)

        self._attr_unique_id = f"fluidra_{self._device_id}_orp_setpoint"
        self._attr_translation_key = "orp_setpoint"
        self._attr_mode = NumberMode.SLIDER

        # ORP range: 600-850 mV (typical pool values)
        self._attr_native_min_value = 600
        self._attr_native_max_value = 850
        self._attr_native_step = 10
        self._attr_native_unit_of_measurement = UnitOfElectricPotential.MILLIVOLT
        self._attr_device_class = NumberDeviceClass.VOLTAGE

    @property
    def native_value(self) -> float | None:
        """Return the current ORP setpoint."""
        # Get component config dynamically
        orp_config = DeviceIdentifier.get_feature(self.device_data, "orp_setpoint", {"write": 11, "read": 177})
        read_component, _ = resolve_component_rw(orp_config)

        components = self.device_data.get("components", {})
        component_data = components.get(str(read_component), {})
        # Use desiredValue preferentially to show immediate UI feedback
        raw_value = component_data.get("desiredValue", component_data.get("reportedValue"))

        if raw_value is None:
            return None
        try:
            return float(raw_value)
        except (ValueError, TypeError):
            _LOGGER.debug("Failed to parse ORP setpoint value %s for %s", raw_value, self._device_id)
            return None

    async def async_set_native_value(self, value: float) -> None:
        """Set the ORP setpoint."""
        self._ensure_pool_writable()
        int_value = int(value)

        # Get component config dynamically
        orp_config = DeviceIdentifier.get_feature(self.device_data, "orp_setpoint", {"write": 11, "read": 177})
        _, write_component = resolve_component_rw(orp_config)

        try:
            success = await self._api.control_device_component(self._device_id, write_component, int_value)
        except (aiohttp.ClientError, TimeoutError, FluidraError) as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed") from err
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.debug("Failed to set ORP setpoint for %s", self._device_id)
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

    @property
    def icon(self) -> str:
        """Return the icon for the entity."""
        return "mdi:lightning-bolt"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        # Get component config dynamically
        orp_config = DeviceIdentifier.get_feature(self.device_data, "orp_setpoint", {"write": 11, "read": 177})
        read_component, write_component = resolve_component_rw(orp_config)

        # Read the measurement register, not the target register, when the
        # profile declares separate components.
        sensors = DeviceIdentifier.get_feature(self.device_data, "sensors", {})
        measurement_component = sensors.get("orp", read_component)
        components = self.device_data.get("components", {})
        component_data = components.get(str(measurement_component), {})
        current_orp = component_data.get("reportedValue")

        return {
            "orp_range": "650-750 mV",
            "read_component": read_component,
            "write_component": write_component,
            "current_orp_reading": current_orp,
            "device_id": self._device_id,
        }


class FluidraLightEffectSpeed(FluidraPoolControlEntity, NumberEntity):
    """Number entity for LumiPlus Connect effect speed (1-8)."""

    def __init__(
        self,
        coordinator: FluidraDataUpdateCoordinator,
        api: FluidraPoolAPI,
        pool_id: str,
        device_id: str,
    ) -> None:
        """Initialize the effect speed control."""
        super().__init__(coordinator, api, pool_id, device_id)

        self._attr_unique_id = f"fluidra_{self._device_id}_effect_speed"
        self._attr_translation_key = "effect_speed"
        self._attr_mode = NumberMode.SLIDER
        self._attr_native_min_value = 1
        self._attr_native_max_value = 8
        self._attr_native_step = 1
        self._attr_native_unit_of_measurement = None

    @property
    def native_value(self) -> float | None:
        """Return the current effect speed from component 20."""
        components = self.device_data.get("components", {})
        component_20 = components.get("20", {})
        value = component_20.get("desiredValue", component_20.get("reportedValue", 1))
        return float(value) if value else 1.0

    async def async_set_native_value(self, value: float) -> None:
        """Set effect speed to component 20."""
        self._ensure_pool_writable()
        int_value = int(value)

        try:
            success = await self._api.set_component_value(self._device_id, 20, int_value)
        except (aiohttp.ClientError, TimeoutError, FluidraError) as err:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed") from err
        if success:
            await self.coordinator.async_request_refresh()
        else:
            _LOGGER.debug("Failed to set effect speed for %s", self._device_id)
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="number_set_failed")

    @property
    def icon(self) -> str:
        """Return the icon."""
        return "mdi:speedometer"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return state attributes."""
        return {
            "component": 20,
            "device_id": self._device_id,
            "speed_range": "1-8",
        }
