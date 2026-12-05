"""Pro Elyo Touch heat pump profile (Issue #284).

The unit reports the model "Pro Elyo Touch" and its name contains "elyo", so
it used to land on the LG register map: c13 was read as ON/OFF although it is
the setpoint, c19 as the water temperature although it is not, and the real
on/off (c29) and compressor (c68) registers were never scanned.
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

from homeassistant.components.climate.const import HVACAction, HVACMode
from homeassistant.core import HomeAssistant

from custom_components.fluidra_pool.climate_behaviors import (
    PRO_ELYO_TOUCH_BEHAVIOR,
    resolve_behavior,
)
from custom_components.fluidra_pool.coordinator import FluidraDataUpdateCoordinator
from custom_components.fluidra_pool.device_registry import DEVICE_CONFIGS, DeviceIdentifier


def _device() -> dict[str, Any]:
    """A Pro Elyo Touch as the cloud describes it."""
    return {
        "device_id": "TEST-ELYO",
        "name": "Pro Elyo Touch",
        "family": "Heat Pumps",
        "type": "heat_pump",
        "model": "Pro Elyo Touch",
        "online": True,
        "components": {},
    }


def test_profile_wins_over_the_lg_one() -> None:
    device = _device()
    assert DeviceIdentifier.identify_device(device) is DEVICE_CONFIGS["pro_elyo_touch"]


def test_profile_declares_the_validated_register_map() -> None:
    config = DEVICE_CONFIGS["pro_elyo_touch"]
    assert config.features["on_off_component"] == 29
    assert config.features["setpoint_component"] == 13
    assert config.features["water_temp_component"] == 20
    assert config.features["state_component"] == 68
    assert 20 in config.features["specific_components"]
    assert 29 in config.features["specific_components"]
    assert 68 in config.features["specific_components"]


async def test_component_13_is_the_setpoint(hass: HomeAssistant, mock_api: AsyncMock) -> None:
    coordinator = FluidraDataUpdateCoordinator(hass, mock_api)
    device = _device()
    coordinator._process_component_state(device, "pool_001", 13, {"reportedValue": 200})
    assert device["target_temperature"] == 20.0
    # c13 must not be read as the on/off flag on this model.
    assert "heat_pump_reported" not in device


async def test_component_20_is_the_water_temperature(hass: HomeAssistant, mock_api: AsyncMock) -> None:
    coordinator = FluidraDataUpdateCoordinator(hass, mock_api)
    device = _device()
    coordinator._process_component_state(device, "pool_001", 20, {"reportedValue": 82})
    assert device["water_temperature"] == 8.2
    assert "schedule_data" not in device


async def test_component_19_is_not_the_water_temperature(hass: HomeAssistant, mock_api: AsyncMock) -> None:
    coordinator = FluidraDataUpdateCoordinator(hass, mock_api)
    device = _device()
    coordinator._process_component_state(device, "pool_001", 20, {"reportedValue": 82})
    coordinator._process_component_state(device, "pool_001", 19, {"reportedValue": 250})
    assert device["water_temperature"] == 8.2


async def test_component_29_is_on_off_and_68_the_compressor(hass: HomeAssistant, mock_api: AsyncMock) -> None:
    coordinator = FluidraDataUpdateCoordinator(hass, mock_api)
    device = _device()
    coordinator._process_component_state(device, "pool_001", 29, {"reportedValue": 1})
    assert device["heat_pump_reported"] == 1
    assert device["heat_pump_enabled"] is True

    coordinator._process_component_state(device, "pool_001", 68, {"reportedValue": 2})
    assert device["compressor_state"] == 2
    assert device["is_heating"] is True

    # Enabled but idle is not heating, and must not read as off either.
    coordinator._process_component_state(device, "pool_001", 68, {"reportedValue": 0})
    assert device["is_heating"] is False
    assert device["heat_pump_reported"] == 1

    coordinator._process_component_state(device, "pool_001", 29, {"reportedValue": 0})
    assert device["heat_pump_reported"] == 0
    assert device["heat_pump_enabled"] is False


def test_behavior_follows_c29_and_c68() -> None:
    device = _device()
    behavior = resolve_behavior(device)
    assert behavior is PRO_ELYO_TOUCH_BEHAVIOR
    assert behavior.hvac_modes == [HVACMode.OFF, HVACMode.HEAT]

    device.update(heat_pump_enabled=True, heat_pump_reported=1, compressor_state=2)
    assert behavior.hvac_mode(device) == HVACMode.HEAT
    assert behavior.hvac_action(device, lambda: HVACAction.HEATING) == HVACAction.HEATING

    device["compressor_state"] = 0
    assert behavior.hvac_action(device, lambda: HVACAction.HEATING) == HVACAction.IDLE

    device.update(heat_pump_enabled=False, heat_pump_reported=0)
    assert behavior.hvac_mode(device) == HVACMode.OFF
    assert behavior.hvac_action(device, lambda: HVACAction.HEATING) == HVACAction.OFF


async def test_mode_writes_go_to_c29(mock_api: AsyncMock) -> None:
    device = _device()
    behavior = resolve_behavior(device)
    await behavior.async_set_hvac_mode(mock_api, "pool_001", "TEST-ELYO", HVACMode.HEAT, None)
    mock_api.start_pump.assert_awaited_once_with("TEST-ELYO")
    await behavior.async_set_hvac_mode(mock_api, "pool_001", "TEST-ELYO", HVACMode.OFF, None)
    mock_api.stop_pump.assert_awaited_once_with("TEST-ELYO")
