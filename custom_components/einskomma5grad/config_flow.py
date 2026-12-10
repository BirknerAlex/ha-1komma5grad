"""Config flow for 1KOMMA5GRAD integration.

The Auth0 login page of 1KOMMA5° shows a captcha, so the integration cannot sign in
with a password. The user signs in in their own browser instead: the flow shows a link
to the login page, the browser is redirected to the app's callback URL (which it cannot
open), and the user pastes that URL into the form. Its code is exchanged for a refresh
token, which the integration keeps using from then on.
"""

from __future__ import annotations

import logging
import secrets
from collections.abc import Mapping
from typing import Any

import requests
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.config_entries import ConfigFlowResult
from homeassistant.const import CONF_SCAN_INTERVAL, CONF_TOKEN, CONF_USERNAME

from .api.client import (
    Client,
    build_authorize_url,
    generate_code_verifier,
    parse_callback,
)
from .api.error import (
    ApiError,
    AuthorizationFailedError,
    CodeExpiredError,
    InvalidCallbackError,
)
from .const import (
    CONF_CALLBACK_URL,
    CONF_ERROR_REPORTING,
    DEFAULT_ERROR_REPORTING,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    LOGIN_HELPER_URL,
    MAX_SCAN_INTERVAL,
    MIN_SCAN_INTERVAL,
)

_LOGGER = logging.getLogger(__name__)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_CALLBACK_URL): str,
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): vol.All(
            vol.Coerce(int), vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL)
        ),
    }
)
STEP_REAUTH_DATA_SCHEMA = vol.Schema({vol.Required(CONF_CALLBACK_URL): str})


# Errors after which the pasted code cannot be used again (profile_failed: the code
# was already exchanged). After cannot_connect the
# link is kept: the code may still be valid, and if it is not, the retry ends in
# code_expired, which then shows a new link.
_NEW_LINK_ERRORS = ("code_expired", "auth_failed", "profile_failed")


class _LoginError(Exception):
    """The browser login could not be completed; `error` is the form error key."""

    def __init__(self, error: str) -> None:
        super().__init__(error)
        self.error = error


def _user_title(user: Mapping[str, Any] | None) -> str:
    """Entry title: the account holder's name, else the e-mail address."""
    user = user or {}
    name = " ".join(
        part for part in (user.get("firstName"), user.get("lastName"))
        if isinstance(part, str) and part
    )
    email = user.get("email")
    return name or (email if isinstance(email, str) and email else "1KOMMA5°")


class HeartbeatConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for 1KOMMA5GRAD."""

    # 1: username and password. 2: token set of a browser login.
    VERSION = 2

    def __init__(self) -> None:
        self._verifier: str | None = None
        self._state: str | None = None
        self._auth_url: str | None = None

    def _new_login(self, login_hint: str | None = None) -> None:
        """Start a new browser login: new PKCE verifier, state and link."""
        self._verifier = generate_code_verifier()
        self._state = secrets.token_urlsafe(32)
        self._auth_url = build_authorize_url(self._verifier, self._state, login_hint)

    async def _async_login(
        self, callback: str, *, fetch_user: bool
    ) -> tuple[dict, str, dict | None]:
        """Turn the pasted callback URL into (token set, account id, user).

        Raises _LoginError with the error key to show in the form.
        """
        assert self._verifier is not None
        try:
            code, state = parse_callback(callback)
        except AuthorizationFailedError as err:
            if err.state is not None and err.state != self._state:
                # An error of an older login: the current link is still good.
                raise _LoginError("invalid_callback") from err
            _LOGGER.warning("1KOMMA5° sign-in failed: %s", err)
            raise _LoginError("auth_failed") from err
        except InvalidCallbackError as err:
            raise _LoginError("invalid_callback") from err
        # Only the code may be pasted; then there is no state to compare.
        if state is not None and state != self._state:
            raise _LoginError("invalid_callback")

        client = Client()
        try:
            token_set = await self.hass.async_add_executor_job(
                client.exchange_code, code, self._verifier
            )
        except CodeExpiredError as err:
            _LOGGER.debug("Authorization code rejected: %s", err)
            raise _LoginError("code_expired") from err
        except (ApiError, requests.RequestException) as err:
            _LOGGER.warning("Could not complete the 1KOMMA5° sign-in: %s", err)
            raise _LoginError("cannot_connect") from err

        account_id = client.user_id()
        if not account_id:
            _LOGGER.error("The 1KOMMA5° access token contains no account id")
            raise _LoginError("unknown")

        user = None
        if fetch_user:
            try:
                user = await self.hass.async_add_executor_job(client.get_user)
            except (ApiError, requests.RequestException) as err:
                _LOGGER.warning("Could not load the 1KOMMA5° account: %s", err)
                raise _LoginError("profile_failed") from err
            if not isinstance(user, dict):
                _LOGGER.warning("Unexpected 1KOMMA5° account response: %s", type(user).__name__)
                raise _LoginError("profile_failed")
            # get_user may have refreshed the token; keep the current one.
            token_set = dict(client.token_set or token_set)
        return token_set, account_id, user

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the login link and take the pasted callback URL."""
        if self._auth_url is None:
            self._new_login()
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                token_set, account_id, user = await self._async_login(
                    user_input[CONF_CALLBACK_URL], fetch_user=True
                )
            except _LoginError as err:
                errors["base"] = err.error
                if err.error in _NEW_LINK_ERRORS:
                    # The code is spent or useless, the next try needs a new link.
                    self._new_login()
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
                self._new_login()
            else:
                email = (user or {}).get("email")
                email = email if isinstance(email, str) and email else None
                # A pending reauth of the same account must not block this flow.
                existing = await self.async_set_unique_id(account_id, raise_on_progress=False)
                if existing is None and email is not None:
                    existing = self._legacy_entry_of(email)
                    if existing is not None:
                        self.hass.config_entries.async_update_entry(
                            existing, unique_id=account_id
                        )
                if existing is not None:
                    # Signing in again with a configured account renews its sign-in, and
                    # the reload also gets an entry going that waits for a reauth.
                    return self.async_update_reload_and_abort(
                        existing,
                        data_updates={CONF_TOKEN: token_set},
                        reason="already_configured",
                    )
                data: dict[str, Any] = {CONF_TOKEN: token_set}
                if email is not None:
                    data[CONF_USERNAME] = email
                return self.async_create_entry(
                    title=_user_title(user),
                    data=data,
                    options={
                        CONF_SCAN_INTERVAL: int(
                            user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
                        ),
                        CONF_ERROR_REPORTING: DEFAULT_ERROR_REPORTING,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(
                STEP_USER_DATA_SCHEMA,
                # Keep the interval, but not the spent callback URL.
                {k: v for k, v in (user_input or {}).items() if k != CONF_CALLBACK_URL},
            ),
            description_placeholders={
                "auth_url": self._auth_url or "",
                "helper_url": LOGIN_HELPER_URL,
            },
            errors=errors,
        )

    def _legacy_entry_of(self, email: str) -> config_entries.ConfigEntry | None:
        """Entry of the password login (no unique id yet) for this e-mail address."""
        for entry in self._async_current_entries(include_ignore=False):
            username = entry.data.get(CONF_USERNAME)
            if (
                entry.unique_id is None
                and isinstance(username, str)
                and username.casefold() == email.casefold()
            ):
                return entry
        return None

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Start a reauthentication after the stored sign-in was rejected or is missing."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the login link again and take the pasted callback URL."""
        reauth_entry = self._get_reauth_entry()
        login_hint = reauth_entry.data.get(CONF_USERNAME)
        if self._auth_url is None:
            self._new_login(login_hint)
        errors: dict[str, str] = {}
        # Entries of the password login have no unique id yet; for them the e-mail
        # address is compared instead.
        legacy_entry = reauth_entry.unique_id is None
        if user_input is not None:
            try:
                token_set, account_id, user = await self._async_login(
                    user_input[CONF_CALLBACK_URL],
                    fetch_user=legacy_entry,
                )
            except _LoginError as err:
                errors["base"] = err.error
                if err.error in _NEW_LINK_ERRORS:
                    self._new_login(login_hint)
            except Exception:
                _LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
                self._new_login(login_hint)
            else:
                # Do not silently switch the entry to another 1KOMMA5° account.
                if not legacy_entry:
                    await self.async_set_unique_id(account_id)
                    self._abort_if_unique_id_mismatch(reason="wrong_account")
                else:
                    # Without a matching e-mail address on both sides it could be any
                    # account; then the entry is left unchanged.
                    email = (user or {}).get("email")
                    if not (
                        isinstance(login_hint, str)
                        and isinstance(email, str)
                        and login_hint.strip()
                        and email.strip().casefold() == login_hint.strip().casefold()
                    ):
                        return self.async_abort(reason="wrong_account")
                    other = self.hass.config_entries.async_entry_for_domain_unique_id(
                        DOMAIN, account_id
                    )
                    if other is not None and other.entry_id != reauth_entry.entry_id:
                        # Two entries must not share an account (and a unique id).
                        return self.async_abort(reason="account_already_configured")
                    self.hass.config_entries.async_update_entry(
                        reauth_entry, unique_id=account_id
                    )
                return self.async_update_reload_and_abort(
                    reauth_entry, data_updates={CONF_TOKEN: token_set}
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_DATA_SCHEMA,
            description_placeholders={
                "auth_url": self._auth_url or "",
                "helper_url": LOGIN_HELPER_URL,
                "username": login_hint or reauth_entry.title,
            },
            errors=errors,
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        """Return the options flow handler for this config entry."""
        _LOGGER.debug(
            "ConfigFlow.async_get_options_flow called for %s",
            getattr(config_entry, "entry_id", config_entry),
        )
        return OptionsFlowHandler(config_entry)


# Also provide a module-level factory for older/newer HA compatibility
def async_get_options_flow(config_entry):
    """Module-level factory for options flow (compatibility layer)."""
    _LOGGER.debug(
        "module-level async_get_options_flow called for %s",
        getattr(config_entry, "entry_id", config_entry),
    )
    return OptionsFlowHandler(config_entry)


class OptionsFlowHandler(config_entries.OptionsFlow):
    """Handle options for the integration."""

    def __init__(self, config_entry):
        _LOGGER.debug(
            "OptionsFlowHandler init for config_entry %s",
            getattr(config_entry, "entry_id", config_entry),
        )
        # Use a private attribute because the base class exposes config_entry as a
        # read-only property in some HA versions.
        self._config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        """Manage the options for the integration."""
        errors: dict[str, str] = {}

        current_interval = self._config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )

        data_schema = vol.Schema(
            {
                vol.Optional(CONF_SCAN_INTERVAL, default=current_interval): vol.All(
                    vol.Coerce(int),
                    vol.Range(min=MIN_SCAN_INTERVAL, max=MAX_SCAN_INTERVAL),
                ),
                vol.Optional(
                    CONF_ERROR_REPORTING,
                    default=self._config_entry.options.get(
                        CONF_ERROR_REPORTING, DEFAULT_ERROR_REPORTING
                    ),
                ): bool,
            }
        )

        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        return self.async_show_form(
            step_id="init", data_schema=data_schema, errors=errors
        )
