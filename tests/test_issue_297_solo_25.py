"""Issue #297 — AstralPool Solo 25 chlorinator (thingType "heswc", Australia).

Its registers are c500-c582, so the generic chlorinator profile read nothing. The
values below come from the reporter's dump, taken with the pump running.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.fluidra_pool import _ensure_device_pool_writable, binary_sensor, number, select, sensor, switch
from custom_components.fluidra_pool.device_registry import DEVICE_CONFIGS, DeviceIdentifier

POOL_ID = "pool_297"
DEVICE_ID = "SC26000000.fld_wc"

DUMP: dict[int, Any] = {
    0: "1",
    1: None,
    2: "1.0.0",
    3: None,
    501: 1,
    503: 1,
    504: 60,
    508: 0,
    517: 0,
    522: 0,
    525: 1,
    531: 1,
    532: 60,
    533: 5508,
    534: 27,
    535: 1,
    554: 0,
}


def _device(**registers: Any) -> dict[str, Any]:
    values = {str(k): v for k, v in DUMP.items()} | {k.lstrip("c"): v for k, v in registers.items()}
    return {
        "device_id": DEVICE_ID,
        "name": "Water Care",
        "family": "Chlorinators",
        "type": "chlorinator",
        "model": "",
        "online": True,
        "thing_type": "heswc",
        "components": {k: {"reportedValue": v, "ts": 1797995515} for k, v in values.items()},
    }


def _coordinator(device: dict[str, Any]) -> Any:
    coordinator = MagicMock()
    coordinator.data = {POOL_ID: {"id": POOL_ID, "name": "Pool", "devices": [device]}}
    coordinator.last_update_success = True
    coordinator.pool_device_ids = {POOL_ID: {DEVICE_ID}}
    coordinator.api = SimpleNamespace(cached_pools=list(coordinator.data.values()))
    return coordinator


async def _entities(platform: Any, device: dict[str, Any]) -> dict[str, Any]:
    """Run the platform setup and return this device's entities by unique id."""
    coordinator = _coordinator(device)
    entry = MagicMock()
    entry.runtime_data = SimpleNamespace(coordinator=coordinator)
    added: list[Any] = []
    await platform.async_setup_entry(MagicMock(), entry, lambda new, *_: added.extend(new))
    return {e.unique_id: e for e in added if DEVICE_ID in (e.unique_id or "")}


def test_solo_is_routed_by_its_family_id() -> None:
    config = DeviceIdentifier.identify_device(_device())
    assert config is DEVICE_CONFIGS["solo_chlorinator"]
    assert config.verified is True  # Confirmed on hardware: no "profile not verified" repair.


def test_other_chlorinators_keep_the_generic_profile() -> None:
    device = _device() | {"thing_type": "", "device_id": "XX26000000.nn_1"}
    assert DeviceIdentifier.identify_device(device) is DEVICE_CONFIGS["chlorinator"]


def test_every_mapped_register_is_polled() -> None:
    features = DEVICE_CONFIGS["solo_chlorinator"].features
    mapped = {*features["sensors"].values(), features["cell_production_state"], features["filtration_state"]["state"]}
    assert mapped == set(features["specific_components"])


async def test_readings_match_the_dump() -> None:
    entities = await _entities(sensor, _device())
    assert entities[f"fluidra_{DEVICE_ID}_temperature"].native_value == 27
    assert entities[f"fluidra_{DEVICE_ID}_salinity"].native_value == pytest.approx(5.508)
    assert entities[f"fluidra_{DEVICE_ID}_chlorination_actual"].native_value == 60
    # The unit has no pH or ORP probe.
    assert f"fluidra_{DEVICE_ID}_ph" not in entities
    assert f"fluidra_{DEVICE_ID}_orp" not in entities


@pytest.mark.parametrize(("pump", "output", "running"), [(1, 60, True), (0, 0, False)])
async def test_pump_and_cell_state(pump: int, output: int, running: bool) -> None:
    entities = await _entities(binary_sensor, _device(c525=pump, c532=output))
    states = {e.translation_key: e.is_on for e in entities.values()}
    assert states["filtration_state"] is running
    assert states["chlorinator_producing"] is running


@pytest.mark.parametrize("platform", [number, select, switch])
async def test_no_control_is_created(platform: Any) -> None:
    assert await _entities(platform, _device()) == {}


def test_schedule_services_refuse_the_unit() -> None:
    """They would write c20, whose meaning is unknown on this unit."""
    with pytest.raises(ServiceValidationError) as err:
        _ensure_device_pool_writable(_coordinator(_device()), DEVICE_ID)
    assert err.value.translation_key == "device_read_only"

    generic = _device() | {"thing_type": ""}
    _ensure_device_pool_writable(_coordinator(generic), DEVICE_ID)  # must not raise
