"""Tests for the devices of systems that do not report a gateway serial or a HYBRID asset."""

import json
from unittest.mock import patch

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .conftest import SYSTEM_ID

DOMAIN = "einskomma5grad"


def _asset(number: int, asset_type: str, model: str, serial: str | None) -> dict:
    return {
        "id": f"00000000-0000-0000-0000-0000000001{number:02}",
        "type": asset_type,
        "manufacturer": "Test",
        "model": model,
        "serialnumber": serial,
    }


# Battery and inverter share a serial number, there is no HYBRID asset
ASSETS = [
    _asset(1, "HEAT_PUMP", "HP", "SN-HP"),
    _asset(2, "BATTERY", "INV", "SN-INV"),
    _asset(3, "EV_CHARGER", "WB", "SN-WB"),
    _asset(4, "PV_SYSTEM", "INV", "SN-INV"),
    _asset(5, "METER", "MT", None),
]


async def _setup(hass: HomeAssistant, entry, mock_api, assets: list[dict] | None) -> None:
    """Set up without a gateway. `assets=None` simulates a failed asset request."""
    data = json.loads(json.dumps(mock_api["data"]["status_and_assets"]))
    data["assets"] = assets
    response = None if assets is None else data
    mock_api["data"]["systems"]["data"][0]["deviceGateways"] = []
    if entry not in hass.config_entries.async_entries(DOMAIN):
        entry.add_to_hass(hass)
    with patch(
        "custom_components.einskomma5grad.api.system.System.get_status_and_assets",
        return_value=response,
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()


def _devices(hass: HomeAssistant, entry) -> dict[str, dr.DeviceEntry]:
    """Return the devices of the entry by identifier."""
    return {
        identifier: device
        for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        for _, identifier in device.identifiers
    }


def _device_of(hass: HomeAssistant, entry, key: str) -> str | None:
    """Return the device id of the entity with the unique id key."""
    return next(
        e.device_id
        for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        if e.unique_id == f"{DOMAIN}_{key}_{SYSTEM_ID}"
    )


async def test_every_entity_has_its_device(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    await _setup(hass, mock_config_entry, mock_api, ASSETS)

    devices = _devices(hass, mock_config_entry)
    assert set(devices) == {SYSTEM_ID, "SN-HP", "SN-INV", "SN-INV_battery", "SN-WB"}
    for key, identifier in (
        ("production", "SN-INV"),
        ("solar_energy_production", "SN-INV"),
        ("battery_soc", "SN-INV_battery"),
        ("battery_energy_in", "SN-INV_battery"),
        ("battery_plan", "SN-INV_battery"),
        ("evChargersAggregated", "SN-WB"),
        ("heatPumpsAggregated", "SN-HP"),
        ("grid", SYSTEM_ID),
        ("consumption", SYSTEM_ID),
        ("electricity_price", SYSTEM_ID),
    ):
        assert _device_of(hass, mock_config_entry, key) == devices[identifier].id, key
    assert all(
        e.device_id
        for e in er.async_entries_for_config_entry(
            er.async_get(hass), mock_config_entry.entry_id
        )
    )
    assert {identifier: device.name for identifier, device in devices.items()} == {
        SYSTEM_ID: "Heartbeat",
        "SN-HP": "HP",
        "SN-INV": "INV",
        "SN-INV_battery": "INV",
        "SN-WB": "WB",
    }
    assert devices["SN-INV_battery"].via_device_id == devices["SN-INV"].id
    for identifier in ("SN-INV", "SN-WB", "SN-HP"):
        assert devices[identifier].via_device_id == devices[SYSTEM_ID].id


async def test_battery_and_solar_fall_back_to_heartbeat(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    """Two possible inverters would be a guess."""
    assets = [_asset(1, "PV_SYSTEM", "A", "SN-A"), _asset(2, "INVERTER", "B", "SN-B")]
    await _setup(hass, mock_config_entry, mock_api, assets)

    heartbeat = _devices(hass, mock_config_entry)[SYSTEM_ID]
    assert _device_of(hass, mock_config_entry, "production") == heartbeat.id
    assert _device_of(hass, mock_config_entry, "battery_soc") == heartbeat.id


async def test_empty_devices_of_earlier_versions_are_removed(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    mock_config_entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    empty = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id, identifiers={(DOMAIN, "old-asset-id")}
    )
    with_serial = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "SN-OLD")},
        serial_number="SN-OLD",
    )
    await _setup(hass, mock_config_entry, mock_api, ASSETS)

    assert registry.async_get(empty.id) is None
    assert registry.async_get(with_serial.id) is not None


async def test_every_battery_record_is_linked_to_the_inverter(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    assets = [
        *ASSETS,
        _asset(6, "BATTERY", "INV", "SN-INV"),
        _asset(7, "BATTERY", "BAT", "SN-BAT-2"),
    ]
    await _setup(hass, mock_config_entry, mock_api, assets)

    devices = _devices(hass, mock_config_entry)
    for identifier in ("SN-INV_battery", "SN-BAT-2"):
        assert devices[identifier].via_device_id == devices["SN-INV"].id, identifier


async def test_failed_asset_request_keeps_devices(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    """A device without serial number only looks empty while the assets are unknown."""
    mock_config_entry.add_to_hass(hass)
    registry = dr.async_get(hass)
    heat_pump = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id, identifiers={(DOMAIN, "asset-id")}
    )
    registry.async_update_device(heat_pump.id, name_by_user="Cellar")

    await _setup(hass, mock_config_entry, mock_api, None)

    kept = registry.async_get(heat_pump.id)
    assert kept is not None
    assert kept.name_by_user == "Cellar"


async def test_existing_entity_moves_to_the_battery_device(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations
):
    """Upgrading keeps the entity id."""
    mock_config_entry.add_to_hass(hass)
    old_device = dr.async_get(hass).async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "SN-INV")},
        serial_number="SN-INV",
    )
    entities = er.async_get(hass)
    old_entity = entities.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{DOMAIN}_battery_soc_{SYSTEM_ID}",
        config_entry=mock_config_entry,
        device_id=old_device.id,
        suggested_object_id="my_battery_soc",
    )

    await _setup(hass, mock_config_entry, mock_api, ASSETS)

    entity = entities.async_get(old_entity.entity_id)
    assert entity is not None
    assert entity.unique_id == old_entity.unique_id
    assert entity.device_id == _devices(hass, mock_config_entry)["SN-INV_battery"].id


@pytest.mark.parametrize("system_name", ["Home", ""])
async def test_failed_gateway_request_keeps_one_heartbeat(
    hass: HomeAssistant, mock_config_entry, mock_api, enable_custom_integrations, system_name
):
    """The device of an earlier version is only identified by the gateway serial number."""
    mock_config_entry.add_to_hass(hass)
    system = mock_api["data"]["systems"]["data"][0]
    system["systemName"] = system_name
    registry = dr.async_get(hass)
    old = registry.async_get_or_create(
        config_entry_id=mock_config_entry.entry_id,
        identifiers={(DOMAIN, "SN-GW")},
        serial_number="SN-GW",
        model="Heartbeat",
        name=f"Heartbeat {system_name}" if system_name else "Heartbeat",
    )
    registry.async_update_device(old.id, name_by_user="Cellar")

    def heartbeats() -> list[dr.DeviceEntry]:
        devices = dr.async_entries_for_config_entry(registry, mock_config_entry.entry_id)
        return [d for d in devices if d.model == "Heartbeat"]

    get_details = "custom_components.einskomma5grad.api.system.System.get_details"
    working = {"deviceGateways": [{"id": "gw", "serialNumber": "SN-GW"}]}
    # Failing on the first start after the update, working, failing again
    for number, details in enumerate((None, working, None)):
        with patch(get_details, return_value=details):
            if number == 0:
                await _setup(hass, mock_config_entry, mock_api, ASSETS)
            else:
                assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
                await hass.async_block_till_done()

        [device] = heartbeats()
        assert device.id == old.id
        assert device.name_by_user == "Cellar"
        assert device.serial_number == "SN-GW"
        assert _device_of(hass, mock_config_entry, "grid") == old.id
