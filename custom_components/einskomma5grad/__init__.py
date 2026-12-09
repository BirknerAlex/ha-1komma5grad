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

from .const import CONF_ERROR_REPORTING, DEFAULT_ERROR_REPORTING, DOMAIN
from .coordinator import Coordinator, forget_entry_client
from .device_info import all_device_infos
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

        device_registry = dr.async_get(hass)
        for device_data in (coordinator.data.device_data or {}).values():
            devices = [
                device_registry.async_get_or_create(
                    config_entry_id=config_entry.entry_id, **info
                )
                for info in all_device_infos(device_data)
            ]
            # The gateway comes first; link the assets to it by device id
            # (the `via_device` identifier is deprecated).
            if device_data.gateway:
                for device in devices[1:]:
                    # An asset sharing the gateway's serial resolves to the gateway
                    if device.id != devices[0].id:
                        device_registry.async_update_device(
                            device.id, via_device_id=devices[0].id
                        )

        # Setup platforms (based on the list of entity types in PLATFORMS defined above)
        # This calls the async_setup method in each of your entity type files.
        await hass.config_entries.async_forward_entry_setups(config_entry, PLATFORMS)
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
