"""Helpers for building DeviceInfo from coordinator device data."""

from dataclasses import dataclass

from homeassistant.helpers.device_registry import DeviceInfo

from .const import DOMAIN, DeviceType
from .coordinator import AssetInfo, Coordinator, DeviceData

# Maps our DeviceType enum to the API's asset type strings
_DEVICE_TYPE_TO_ASSET: dict[DeviceType, tuple[str, str]] = {
    DeviceType.HYBRID: ("HYBRID", "Inverter / Battery"),
    DeviceType.BATTERY: ("BATTERY", "Battery"),
    DeviceType.EV_CHARGER: ("EV_CHARGER", "EV Charger"),
    DeviceType.HEAT_PUMP: ("HEAT_PUMP", "Heat Pump"),
}

# Asset types that are certainly not the inverter
_NON_INVERTER_TYPES = {"BATTERY", "EV_CHARGER", "HEAT_PUMP", "METER"}


@dataclass(frozen=True)
class AssetDevice:
    """An asset with its device registry identifier."""

    identifier: str
    # Identifier of the device it is connected to, None for the gateway
    parent: str | None
    has_serial: bool
    info: DeviceInfo


def has_several_systems(coordinator: Coordinator) -> bool:
    """Return whether the account has more than one system."""
    return len(coordinator.data.device_data or {}) > 1


def gateway_device_info(
    device_data: DeviceData | None, with_system_name: bool = False
) -> DeviceInfo | None:
    """Build DeviceInfo for the Heartbeat gateway.

    The system name often is the owner's name, so it is only used to tell several
    systems apart.
    """
    if device_data is None or device_data.gateway is None:
        return None
    gw = device_data.gateway
    # The system id keeps it the same device when the serial number is missing.
    identifiers = {(DOMAIN, gw.system_id)}
    if gw.serial_number:
        identifiers.add((DOMAIN, gw.serial_number))
    info = DeviceInfo(
        identifiers=identifiers,
        name=(
            f"Heartbeat {gw.system_name}"
            if with_system_name and gw.system_name
            else "Heartbeat"
        ),
        manufacturer="1KOMMA5\u00b0",
        model="Heartbeat",
    )
    # Passing None would delete the serial number known from an earlier request.
    if gw.serial_number:
        info["serial_number"] = gw.serial_number
    return info


def _inverter_asset(assets_by_type: dict[str, list[AssetInfo]]) -> AssetInfo | None:
    """Return the inverter asset.

    Some systems do not report their inverter as HYBRID but e.g. as PV_SYSTEM. The only
    serial number that is not of a known other type is taken then; several would be a
    guess.
    """
    if hybrids := assets_by_type.get("HYBRID"):
        return next((a for a in hybrids if a.serial_number), hybrids[0])
    candidates = {
        asset.serial_number: asset
        for asset_type, assets in assets_by_type.items()
        if asset_type not in _NON_INVERTER_TYPES
        for asset in assets
        if asset.serial_number
    }
    return next(iter(candidates.values())) if len(candidates) == 1 else None


def _battery_asset(assets_by_type: dict[str, list[AssetInfo]]) -> AssetInfo | None:
    """Return the battery asset, if the API lists it with a serial number."""
    return next((a for a in assets_by_type.get("BATTERY", []) if a.serial_number), None)


def _identifier(
    assets_by_type: dict[str, list[AssetInfo]], asset: AssetInfo
) -> str | None:
    """Return the device registry identifier of an asset."""
    serial = asset.serial_number
    if (
        serial
        and asset.asset_type == "BATTERY"
        and any(
            other.serial_number == serial
            for asset_type, assets in assets_by_type.items()
            if asset_type != "BATTERY"
            for other in assets
        )
    ):
        # The API reports the battery with the serial number of its inverter
        return f"{serial}_battery"
    return serial or asset.asset_id or None


def _asset_device(
    assets_by_type: dict[str, list[AssetInfo]], asset: AssetInfo
) -> AssetDevice | None:
    """Build the device of a single asset."""
    identifier = _identifier(assets_by_type, asset)
    if identifier is None:
        return None
    inverter = _inverter_asset(assets_by_type)
    parent = None
    if asset.asset_type == "BATTERY" and inverter is not None:
        parent = _identifier(assets_by_type, inverter)
    fallback_name = next(
        (name for t, name in _DEVICE_TYPE_TO_ASSET.values() if t == asset.asset_type),
        asset.asset_type,
    )
    # The link to the parent is set in async_setup_entry.
    info = DeviceInfo(
        identifiers={(DOMAIN, identifier)},
        name=asset.model or asset.name or fallback_name,
        manufacturer=asset.manufacturer,
        model=asset.model,
        serial_number=asset.serial_number,
    )
    return AssetDevice(identifier, parent, bool(asset.serial_number), info)


def asset_devices(device_data: DeviceData) -> list[AssetDevice]:
    """Return the devices of every known asset."""
    assets_by_type = device_data.assets_by_type or {}
    devices = (
        _asset_device(assets_by_type, asset)
        for assets in assets_by_type.values()
        for asset in assets
    )
    return [device for device in devices if device is not None]


def _find_asset(
    assets_by_type: dict[str, list[AssetInfo]],
    device_type: DeviceType,
    asset_id: str | None,
) -> AssetInfo | None:
    """Return the asset for a device type.

    Picks the asset matching asset_id, falling back to the first of that type,
    preferably one with a serial number (the API also lists duplicates without one).
    """
    if device_type == DeviceType.BATTERY:
        # Hybrid systems without a separate battery asset keep it at the inverter
        return _battery_asset(assets_by_type) or _inverter_asset(assets_by_type)
    if device_type == DeviceType.HYBRID:
        return _inverter_asset(assets_by_type)
    assets = assets_by_type.get(_DEVICE_TYPE_TO_ASSET[device_type][0])
    if not assets:
        return None
    default = next((a for a in assets if a.serial_number), assets[0])
    return next((a for a in assets if asset_id and a.asset_id == asset_id), default)


def get_device_info(
    coordinator: Coordinator,
    system_id: str,
    device_type: DeviceType | None,
    asset_id: str | None = None,
) -> DeviceInfo | None:
    """Return DeviceInfo for the given device_type, or None if unavailable."""
    if device_type is None:
        return None
    device_data = coordinator.get_device_data_by_id(system_id)
    if device_data is None:
        return None
    if device_type != DeviceType.GATEWAY:
        assets_by_type = device_data.assets_by_type or {}
        asset = _find_asset(assets_by_type, device_type, asset_id)
        device = _asset_device(assets_by_type, asset) if asset else None
        if device is not None:
            return device.info
        if device_type not in (DeviceType.HYBRID, DeviceType.BATTERY):
            return None
        # Without a known inverter, solar and battery stay with the system.
    return gateway_device_info(device_data, has_several_systems(coordinator))
