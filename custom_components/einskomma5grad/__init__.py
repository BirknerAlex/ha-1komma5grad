"""The 1KOMMA5GRAD integration."""

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_PASSWORD, CONF_TOKEN, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from .const import CONF_ERROR_REPORTING, DEFAULT_ERROR_REPORTING, DOMAIN
from .coordinator import Coordinator, forget_entry_client
from .device_info import asset_devices, gateway_device_info, has_several_systems
from .error_reporting import ErrorReporter

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.CALENDAR,
    Platform.SENSOR,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
    Platform.TIME,
]


@dataclass
class RuntimeData:
    """Class to hold your data."""

    coordinator: Coordinator
    cancel_update_listener: Callable
    error_reporter: ErrorReporter | None = None
    # Options the entry was set up with; only a change of them reloads it.
    options: dict[str, Any] = field(default_factory=dict)


def _adopt_gateway_devices(
    hass: HomeAssistant, config_entry: ConfigEntry, coordinator: Coordinator
) -> None:
    """Add the system id to the Heartbeat devices of earlier versions.

    Those are identified by the serial number only. If it cannot be fetched on the first
    start after the update, a second Heartbeat device would be created.
    """
    device_registry = dr.async_get(hass)
    system_ids = {(DOMAIN, system.id()) for system in coordinator.data.systems}
    for system_id, device_data in (coordinator.data.device_data or {}).items():
        if device_data.gateway is None:
            continue
        devices = dr.async_entries_for_config_entry(
            device_registry, config_entry.entry_id
        )
        if any((DOMAIN, system_id) in device.identifiers for device in devices):
            continue
        # The name earlier versions gave the device, which a rename by the user keeps
        system_name = device_data.gateway.system_name
        old_name = f"Heartbeat {system_name}" if system_name else "Heartbeat"
        for device in devices:
            if (
                device.model == "Heartbeat"
                and device.name == old_name
                and not device.identifiers & system_ids
            ):
                device_registry.async_update_device(
                    device.id,
                    new_identifiers=device.identifiers | {(DOMAIN, system_id)},
                )
                break


def _create_devices(
    hass: HomeAssistant, config_entry: ConfigEntry, coordinator: Coordinator
) -> None:
    """Create the Heartbeat device and the devices of all assets with a serial number.

    The API also lists assets without one, mostly duplicates. Those only get a device
    when an entity uses it, which the entity platforms then create.
    """
    device_registry = dr.async_get(hass)
    several = has_several_systems(coordinator)
    for device_data in (coordinator.data.device_data or {}).values():
        infos = [gateway_device_info(device_data, several)] + [
            device.info for device in asset_devices(device_data) if device.has_serial
        ]
        for info in infos:
            if info is not None:
                # Unpacking a DeviceInfo is deprecated since Home Assistant 2026.
                as_dict = getattr(info, "as_dict", None)
                fields: dict[str, Any] = as_dict() if as_dict else dict(info)
                device_registry.async_get_or_create(
                    config_entry_id=config_entry.entry_id, **fields
                )


def _link_devices_to_gateway(
    hass: HomeAssistant, config_entry: ConfigEntry, coordinator: Coordinator
) -> None:
    """Link the battery to its inverter and all other assets to the gateway.

    Done by device id because `via_device` is deprecated.
    """
    device_registry = dr.async_get(hass)
    # Looked up here because `async_get_device` is deprecated since Home Assistant 2026.
    device_ids = {
        identifier: device.id
        for device in dr.async_entries_for_config_entry(
            device_registry, config_entry.entry_id
        )
        for identifier in device.identifiers
    }
    for system_id, device_data in (coordinator.data.device_data or {}).items():
        gateway_id = device_ids.get((DOMAIN, system_id))
        if gateway_id is None:
            continue
        for device in asset_devices(device_data):
            device_id = device_ids.get((DOMAIN, device.identifier))
            parent_id = gateway_id
            if device.parent is not None:
                parent_id = device_ids.get((DOMAIN, device.parent), gateway_id)
            # An asset sharing the gateway's serial resolves to the gateway
            if device_id is not None and device_id not in (gateway_id, parent_id):
                device_registry.async_update_device(device_id, via_device_id=parent_id)


def _remove_empty_devices(
    hass: HomeAssistant, config_entry: ConfigEntry, coordinator: Coordinator
) -> None:
    """Remove devices without serial number and entities, left by earlier versions."""
    # Without the assets the entities are not on their devices, which then only
    # look empty. Removing them would lose the area and name the user gave them.
    if any(
        device_data.assets_by_type is None
        for device_data in (coordinator.data.device_data or {}).values()
    ):
        return
    device_registry = dr.async_get(hass)
    entity_registry = er.async_get(hass)
    system_ids = {(DOMAIN, system.id()) for system in coordinator.data.systems}
    for device in dr.async_entries_for_config_entry(device_registry, config_entry.entry_id):
        if device.serial_number or device.identifiers & system_ids:
            continue
        if er.async_entries_for_device(
            entity_registry, device.id, include_disabled_entities=True
        ):
            continue
        device_registry.async_remove_device(device.id)


async def async_setup_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Set up 1KOMMA5GRAD from a config entry."""

    hass.data.setdefault(DOMAIN, {})

    if not config_entry.data.get(CONF_TOKEN):
        # Migrated from the password login (or never signed in): sign in in the browser.
        raise ConfigEntryAuthFailed("Sign in to 1KOMMA5° again to continue")

    # Initialise the coordinator that manages data updates from your api.
    # This is defined in coordinator.py
    coordinator = Coordinator(hass, config_entry)

    # Perform an initial data load from api.
    # async_config_entry_first_refresh() is special in that it does not log errors if it fails
    await coordinator.async_config_entry_first_refresh()

    error_reporter = None
    if config_entry.options.get(CONF_ERROR_REPORTING, DEFAULT_ERROR_REPORTING):
        error_reporter = await ErrorReporter.async_create(hass)
        coordinator.set_error_reporter(error_reporter)
        error_reporter.set_system_ids(
            [system.id() for system in coordinator.data.systems]
        )

    try:
        # Initialise a listener for config flow options changes.
        # See config_flow for defining an options setting that shows up as configure on the integration.
        cancel_update_listener = config_entry.add_update_listener(_async_update_listener)

        # Add the coordinator and update listener to hass data to make
        # accessible throughout your integration
        # Note: this will change on HA2024.6 to save on the config entry.
        hass.data[DOMAIN][config_entry.entry_id] = RuntimeData(
            coordinator, cancel_update_listener, error_reporter, dict(config_entry.options)
        )

        _adopt_gateway_devices(hass, config_entry, coordinator)
        _create_devices(hass, config_entry, coordinator)

        # Setup platforms (based on the list of entity types in PLATFORMS defined above)
        # This calls the async_setup method in each of your entity type files.
        await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)
        _link_devices_to_gateway(hass, config_entry, coordinator)
        _remove_empty_devices(hass, config_entry, coordinator)
    except BaseException:
        # Home Assistant does not call async_unload_entry for a failed setup, and
        # the reporter's logging handlers would stay attached.
        if error_reporter:
            await error_reporter.async_close(hass)
        raise

    # Return true to denote a successful setup.
    return True


async def _async_update_listener(hass: HomeAssistant, config_entry: ConfigEntry):
    """Reload the integration when its options change.

    The coordinator stores every refreshed token in the entry data, which also calls
    this listener; that must not reload the integration.
    """
    runtime_data: RuntimeData | None = hass.data.get(DOMAIN, {}).get(config_entry.entry_id)
    if runtime_data is None or runtime_data.options == dict(config_entry.options):
        return
    await hass.config_entries.async_reload(config_entry.entry_id)


async def async_migrate_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Migrate old entries.

    1 -> 2: the password login is gone (Auth0 shows a captcha). The password is deleted,
    the e-mail address stays as login hint. Without a token the setup starts a reauth,
    in which the user signs in in the browser once.
    """
    if config_entry.version > 2:
        # Downgrade from a future version
        return False

    if config_entry.version == 1:
        data = {k: v for k, v in config_entry.data.items() if k != CONF_PASSWORD}
        hass.config_entries.async_update_entry(config_entry, data=data, version=2)
        _LOGGER.info(
            "Migrated 1KOMMA5GRAD entry %s to the browser login, it has to be signed in again",
            config_entry.entry_id,
        )

    return True


async def async_remove_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> None:
    """Forget the API client of a deleted entry.

    The refresh token is not revoked: the integration signs in with the client id of
    the 1KOMMA5° app, and revoking might also sign the user out of the app.
    """
    forget_entry_client(hass, config_entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, config_entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    # This is called when you remove your integration or shutdown HA.
    # If you have created any custom services, they need to be removed here too.

    # Remove the config options update listener
    hass.data[DOMAIN][config_entry.entry_id].cancel_update_listener()

    # Unload platforms
    unload_ok = await hass.config_entries.async_unload_platforms(
        config_entry, PLATFORMS
    )

    # Remove the config entry from the hass data object.
    if unload_ok:
        runtime_data = hass.data[DOMAIN].pop(config_entry.entry_id)
        if runtime_data.error_reporter:
            await runtime_data.error_reporter.async_close(hass)

    # Return that unloading was successful.
    return unload_ok
