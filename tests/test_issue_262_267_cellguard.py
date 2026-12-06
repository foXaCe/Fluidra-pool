"""Issues #262/#267 — Elite Connect CellGuard filtration state and DM25018810.

DM25018810 reports the CellGuard register map from #242, so it now resolves to
the same profile as DM25008408 instead of the generic domoticS2 catch-all. Its
filtration block also exposes its live state on c205 (c254 as fallback), which
the profile declares so the existing filtration binary sensor is created.
"""

from __future__ import annotations

from typing import Any

from custom_components.fluidra_pool.binary_sensor import FluidraFiltrationStateBinarySensor
from custom_components.fluidra_pool.device_registry import DEVICE_CONFIGS, DeviceIdentifier

POOL_ID = "pool_267"
DEVICE_ID = "DM25018810.nn_1"


def _device() -> dict[str, Any]:
    return {
        "device_id": DEVICE_ID,
        "name": "Chlorinator",
        "family": "Chlorinators",
        "type": "chlorinator",
        "model": "",
        "online": True,
        "thing_type": "domoticS2",
        "components": {},
    }


def _coordinator(components: dict[str, Any]) -> Any:
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    coordinator = MagicMock()
    device = _device()
    device["components"] = components
    coordinator.data = {POOL_ID: {"id": POOL_ID, "name": "Pool", "devices": [device]}}
    coordinator.last_update_success = True
    coordinator.pool_device_ids = {POOL_ID: {DEVICE_ID}}
    coordinator.api = SimpleNamespace()
    return coordinator


def test_dm25018810_joins_the_cellguard_profile() -> None:
    assert DeviceIdentifier.identify_device(_device()) is DEVICE_CONFIGS["dm25008408_chlorinator"]


def test_cellguard_profile_declares_the_filtration_registers() -> None:
    features = DEVICE_CONFIGS["dm25008408_chlorinator"].features
    assert features["filtration_state"] == {"state": 205, "fallback": 254}
    assert 205 in features["specific_components"]
    assert 254 in features["specific_components"]


def test_filtration_sensor_follows_c205() -> None:
    coordinator = _coordinator({"205": {"reportedValue": 1}, "254": {"reportedValue": 1}})
    sensor = FluidraFiltrationStateBinarySensor(coordinator, coordinator.api, POOL_ID, DEVICE_ID, 205, 254)
    assert sensor.is_on is True

    # Outside the schedule, both registers read 0.
    coordinator = _coordinator({"205": {"reportedValue": 0}, "254": {"reportedValue": 0}})
    sensor = FluidraFiltrationStateBinarySensor(coordinator, coordinator.api, POOL_ID, DEVICE_ID, 205, 254)
    assert sensor.is_on is False


def test_filtration_sensor_falls_back_to_c254() -> None:
    coordinator = _coordinator({"254": {"reportedValue": 1}})
    sensor = FluidraFiltrationStateBinarySensor(coordinator, coordinator.api, POOL_ID, DEVICE_ID, 205, 254)
    assert sensor.is_on is True


def test_filtration_sensor_reports_unknown_without_data() -> None:
    coordinator = _coordinator({})
    sensor = FluidraFiltrationStateBinarySensor(coordinator, coordinator.api, POOL_ID, DEVICE_ID, 205, 254)
    assert sensor.is_on is None
