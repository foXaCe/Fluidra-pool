"""Issue #271 — a switched-off chlorinator must not report pH 9.99.

A Zodiac GenSalt (tecnoLC2) that is off — or winterised, with no flow — reports
999 in the pH register while ORP correctly reports 0. Divided by 100, 999 is a
plausible-looking 9.99, so the pH sensor stayed available and kept feeding pH
alerts. 999 is the register's "probe not measuring" sentinel, not a reading.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import pytest

from custom_components.fluidra_pool.sensor.chlorinator import FluidraChlorinatorSensor

POOL_ID = "pool_271"
DEVICE_ID = "CC271.nn_1"


def _coord(devices: list[dict]) -> Any:
    coordinator = MagicMock()
    coordinator.data = {POOL_ID: {"id": POOL_ID, "name": "Pool", "devices": devices}}
    coordinator.last_update_success = True
    coordinator.pool_device_ids = {POOL_ID: {DEVICE_ID}}
    return coordinator


def _device(components: dict) -> dict:
    """A tecnoLC2 chlorinator pinned to pH on c165 (the standard layout)."""
    return {
        "device_id": DEVICE_ID,
        "name": "Chlorinator",
        "family": "",
        "type": "",
        "model": "",
        "online": True,
        "components": components,
        "_identify_cache": {
            "key": (DEVICE_ID, "", "", "", ""),
            "config": SimpleNamespace(
                device_type="chlorinator",
                features={"sensors": {"ph": 165, "orp": 170}},
                components_range=25,
                required_components=[0, 1, 2, 3],
                entities=["sensor"],
            ),
        },
    }


def _sensor(components: dict, sensor_type: str = "ph") -> FluidraChlorinatorSensor:
    return FluidraChlorinatorSensor(
        _coord([_device(components)]), SimpleNamespace(), POOL_ID, DEVICE_ID, sensor_type, 165
    )


def test_switched_off_sentinel_reports_unknown() -> None:
    sensor = _sensor({"165": {"reportedValue": 999}})
    assert sensor.native_value is None


def test_sentinel_is_not_storeable_as_a_last_known_reading() -> None:
    sensor = _sensor({"165": {"reportedValue": 999}})
    sensor._update_last_known_value()
    assert sensor._last_known_value is None
    assert sensor._last_known_at is None


def test_real_ph_still_reports() -> None:
    sensor = _sensor({"165": {"reportedValue": 715}})
    assert sensor.native_value == pytest.approx(7.15)


def test_zero_still_reports_unknown() -> None:
    # The pre-existing 0 guard is untouched by the sentinel check.
    sensor = _sensor({"165": {"reportedValue": 0}})
    assert sensor.native_value is None


def test_other_sensors_are_not_affected_by_the_ph_sentinel() -> None:
    sensor = _sensor({"170": {"reportedValue": 999}}, sensor_type="orp")
    assert sensor.native_value == pytest.approx(999)
