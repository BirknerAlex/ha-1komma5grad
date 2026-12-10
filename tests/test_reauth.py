"""Reauthentication, migration from the password login and storing refreshed tokens."""

import json
import re
import threading
from pathlib import Path
from typing import Any, cast
from unittest.mock import AsyncMock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
from homeassistant.config_entries import SOURCE_USER, ConfigEntryState
from homeassistant.const import (
    CONF_PASSWORD,
    CONF_SCAN_INTERVAL,
    CONF_TOKEN,
    CONF_USERNAME,
)
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.einskomma5grad.api.client import Client
from custom_components.einskomma5grad.api.error import InvalidCredentialsError
from custom_components.einskomma5grad.const import CONF_CALLBACK_URL, DOMAIN
from tests.conftest import ACCOUNT_ID, _make_response, fake_jwt, token_set
from tests.test_client_login import _ContendedLock
from tests.test_config_flow import PROFILE, FakeAuth0, callback_for

RELOAD = "homeassistant.config_entries.ConfigEntries.async_reload"


@pytest.fixture
def auth0():
    fake = FakeAuth0()
    with (
        patch("requests.post", side_effect=fake.post),
        patch("requests.get", side_effect=fake.get),
    ):
        yield fake


def _reauth_flows(hass: HomeAssistant) -> list:
    return [
        f
        for f in hass.config_entries.flow.async_progress_by_handler(DOMAIN)
        if f.get("context", {}).get("source") == "reauth"
    ]


async def _submit(hass: HomeAssistant, result: dict, data: dict) -> dict:
    return cast(dict, await hass.config_entries.flow.async_configure(result["flow_id"], data))


async def test_rejected_refresh_token_starts_reauth(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations
):
    """A rejected sign-in ends in a reauth flow instead of endless retries."""
    mock_config_entry.add_to_hass(hass)
    with patch(
        "custom_components.einskomma5grad.api.systems.Systems.get_systems",
        side_effect=InvalidCredentialsError,
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    assert len(_reauth_flows(hass)) == 1


async def test_reauth_form_shows_a_login_link_with_hint(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations
):
    mock_config_entry.add_to_hass(hass)
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))

    assert result["step_id"] == "reauth_confirm"
    assert list(result["data_schema"].schema) == [CONF_CALLBACK_URL]
    url = result["description_placeholders"]["auth_url"]
    params = {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}
    assert params["login_hint"] == "test@example.com"
    assert result["description_placeholders"]["username"] == "test@example.com"


async def test_reauth_with_pasted_callback_updates_the_token(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    mock_config_entry.add_to_hass(hass)
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))

    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert mock_config_entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"
    assert mock_config_entry.data[CONF_USERNAME] == "test@example.com"
    assert mock_config_entry.unique_id == ACCOUNT_ID
    reload.assert_called_once()


async def test_reauth_with_another_account_is_refused(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    mock_config_entry.add_to_hass(hass)
    old_token = dict(mock_config_entry.data[CONF_TOKEN])
    auth0.sub = "auth0|someone-else"
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))

    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "wrong_account"
    assert mock_config_entry.data[CONF_TOKEN] == old_token
    reload.assert_not_called()


async def test_reauth_with_wrong_state(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    mock_config_entry.add_to_hass(hass)
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))
    result = await _submit(
        hass, result, {CONF_CALLBACK_URL: f"{Client.REDIRECT_URL}?code=c&state=other"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_callback"}
    assert auth0.token_requests == []


async def test_reauth_with_expired_code(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    auth0.token_status, auth0.token_error = 400, "invalid_grant"
    mock_config_entry.add_to_hass(hass)
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))
    link = result["description_placeholders"]["auth_url"]
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["errors"] == {"base": "code_expired"}
    assert result["description_placeholders"]["auth_url"] != link


async def test_reauth_server_error(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    """A server failure is not reported as a wrong login."""
    auth0.token_status = 502
    mock_config_entry.add_to_hass(hass)
    result = cast(dict, await mock_config_entry.start_reauth_flow(hass))
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["errors"] == {"base": "cannot_connect"}


# --- Migration from the password login -------------------------------------------


def _legacy_entry(**kwargs: Any) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Max Mustermann",
        version=1,
        data={CONF_USERNAME: PROFILE["email"], CONF_PASSWORD: "secret"},
        options={CONF_SCAN_INTERVAL: 60},
        **kwargs,
    )


async def test_password_entry_is_migrated_and_asks_for_login(
    hass: HomeAssistant, enable_custom_integrations
):
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    with patch("requests.post") as post, patch("requests.get") as get:
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()

    assert entry.version == 2
    assert entry.data == {CONF_USERNAME: PROFILE["email"]}  # password deleted
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert len(_reauth_flows(hass)) == 1
    # Nothing was sent anywhere, least of all the password to the login page.
    post.assert_not_called()
    get.assert_not_called()


async def test_migrated_entry_gets_its_unique_id_on_reauth(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    (flow,) = _reauth_flows(hass)

    # The flow was started before; continue it like the user would.
    result = cast(dict, await hass.config_entries.flow.async_configure(flow["flow_id"]))
    assert result["step_id"] == "reauth_confirm"
    with patch(RELOAD):
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["reason"] == "reauth_successful"
    assert entry.unique_id == ACCOUNT_ID
    assert entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"
    assert CONF_PASSWORD not in entry.data


async def test_migrated_entry_refuses_another_account(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    """Without a unique id the e-mail address of the old entry is compared."""
    auth0.user = {**auth0.user, "email": "someone.else@example.com"}
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    result = cast(dict, await entry.start_reauth_flow(hass))

    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["reason"] == "wrong_account"
    assert entry.unique_id is None
    assert CONF_TOKEN not in entry.data
    reload.assert_not_called()


async def test_future_entry_version_is_not_loaded(hass: HomeAssistant, enable_custom_integrations):
    entry = MockConfigEntry(domain=DOMAIN, version=3, data={CONF_TOKEN: token_set()})
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.MIGRATION_ERROR


# --- Refreshed tokens are stored without reloading ----------------------------------


async def test_refreshed_token_is_stored_without_reload(hass: HomeAssistant, setup_integration, mock_api):
    entry = setup_integration
    client_kwargs = mock_api["client_cls"].call_args.kwargs
    assert client_kwargs["token_set"] == entry.data[CONF_TOKEN]
    store = client_kwargs["on_token_update"]

    new_tokens = token_set(refresh_token="rotated")
    with patch(RELOAD, new_callable=AsyncMock) as reload:
        # Called from an executor thread, like a refresh during a poll.
        await hass.async_add_executor_job(store, new_tokens, "refresh-1")
        await hass.async_block_till_done()

    assert entry.data[CONF_TOKEN] == new_tokens
    assert entry.data[CONF_USERNAME] == "test@example.com"
    reload.assert_not_called()


async def test_changed_option_still_reloads(hass: HomeAssistant, setup_integration):
    entry = setup_integration
    with patch(RELOAD, new_callable=AsyncMock) as reload:
        hass.config_entries.async_update_entry(entry, options={CONF_SCAN_INTERVAL: 300})
        await hass.async_block_till_done()
    reload.assert_called_once_with(entry.entry_id)


async def test_rotated_refresh_token_survives_a_restart(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_api, enable_custom_integrations
):
    """End to end with the real client: an expired token is refreshed and stored."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        data={**mock_config_entry.data, CONF_TOKEN: token_set(refresh_token="r1", expires_in=-60)},
    )
    refreshes: list[dict] = []

    def post(url, **kwargs):
        if url == Client.TOKEN_URL:
            refreshes.append(kwargs["json"])
            return _make_response(
                {"access_token": fake_jwt(), "refresh_token": "r2", "expires_in": 600}
            )
        raise ValueError(f"Unexpected POST URL: {url}")

    with (
        patch("custom_components.einskomma5grad.coordinator.Client", Client),
        patch("requests.post", side_effect=post),
        patch(RELOAD, new_callable=AsyncMock) as reload,
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert refreshes[0]["refresh_token"] == "r1"
    assert len(refreshes) == 1  # all requests of the first poll use the new token
    assert mock_config_entry.data[CONF_TOKEN]["refresh_token"] == "r2"
    reload.assert_not_called()


async def test_removing_the_entry_does_not_revoke(hass: HomeAssistant, setup_integration):
    """Revoking might also sign the user out of the 1KOMMA5° app, which uses the same client id."""
    entry = setup_integration
    with patch("requests.post") as post:
        await hass.config_entries.async_remove(entry.entry_id)
        await hass.async_block_till_done()
    post.assert_not_called()
    assert hass.config_entries.async_get_entry(entry.entry_id) is None
    assert entry.entry_id not in hass.data.get(f"{DOMAIN}_clients", {})


async def test_client_is_kept_across_reloads(hass: HomeAssistant, setup_integration, mock_api):
    """A refresh running during a reload and the next setup share one client and lock."""
    entry = setup_integration
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert mock_api["client_cls"].call_count == 1
    client = mock_api["client"]
    # The stored token set is offered to the kept client before the first request.
    client.adopt.assert_called_with(entry.data[CONF_TOKEN])


async def test_reload_during_a_refresh_uses_the_rotated_token(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, mock_api, enable_custom_integrations
):
    """The refresh token must not be used twice when the entry reloads mid-refresh."""
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        data={**mock_config_entry.data, CONF_TOKEN: token_set(refresh_token="r1")},
    )
    started = threading.Event()
    release = threading.Event()
    refreshes: list[str] = []

    def post(url, **kwargs):
        assert url == Client.TOKEN_URL
        refreshes.append(kwargs["json"]["refresh_token"])
        started.set()
        assert release.wait(5)
        return _make_response(
            {"access_token": fake_jwt(), "refresh_token": f"r{len(refreshes) + 1}", "expires_in": 600}
        )

    try:
        with (
            patch("custom_components.einskomma5grad.coordinator.Client", Client),
            patch("requests.post", side_effect=post),
        ):
            await hass.config_entries.async_setup(mock_config_entry.entry_id)
            await hass.async_block_till_done()
            client = hass.data[DOMAIN][mock_config_entry.entry_id].coordinator.api
            lock = _ContendedLock(waiters_expected=1)
            client._refresh_lock = lock  # type: ignore[assignment]
            assert client.token_set is not None
            client.token_set["expires_at"] = 0  # expired: the next request refreshes

            # A poll starts the refresh (r1 -> r2) and blocks inside the token request ...
            refresh = hass.async_add_executor_job(client.get_token)
            assert await hass.async_add_executor_job(started.wait, 5)
            # ... while the entry reloads, with r1 still stored.
            reload = hass.async_create_task(
                hass.config_entries.async_reload(mock_config_entry.entry_id)
            )
            # The new setup waits for the running refresh instead of starting its own.
            assert await hass.async_add_executor_job(lock.all_waiting.wait, 5)
            release.set()
            assert await refresh == client.token_set["access_token"]
            await reload
            await hass.async_block_till_done()
    finally:
        release.set()

    assert mock_config_entry.state is ConfigEntryState.LOADED
    assert hass.data[DOMAIN][mock_config_entry.entry_id].coordinator.api is client
    assert refreshes == ["r1"]  # r1 was used once and not revived by the reload
    assert client.token_set["refresh_token"] == "r2"
    assert mock_config_entry.data[CONF_TOKEN]["refresh_token"] == "r2"


async def test_late_refresh_does_not_overwrite_a_new_sign_in(
    hass: HomeAssistant, setup_integration, mock_api
):
    """A refresh that started before a reauth must not replace the reauth's token."""
    entry = setup_integration
    store = mock_api["client_cls"].call_args.kwargs["on_token_update"]
    reauth_tokens = token_set(refresh_token="from-reauth")
    hass.config_entries.async_update_entry(entry, data={**entry.data, CONF_TOKEN: reauth_tokens})

    # Refreshed from the token of the previous sign-in.
    await hass.async_add_executor_job(store, token_set(refresh_token="late"), "refresh-1")
    await hass.async_block_till_done()
    assert entry.data[CONF_TOKEN] == reauth_tokens

    # A refresh of the current sign-in is stored as usual.
    current = token_set(refresh_token="rotated")
    await hass.async_add_executor_job(store, current, "from-reauth")
    await hass.async_block_till_done()
    assert entry.data[CONF_TOKEN] == current


async def test_readding_an_account_gets_a_waiting_entry_going(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    """Adding the account again instead of the reauth renews the sign-in and reloads."""
    mock_config_entry.add_to_hass(hass)
    with patch(
        "custom_components.einskomma5grad.api.systems.Systems.get_systems",
        side_effect=InvalidCredentialsError,
    ):
        await hass.config_entries.async_setup(mock_config_entry.entry_id)
        await hass.async_block_till_done()
    assert mock_config_entry.state is ConfigEntryState.SETUP_ERROR
    assert len(_reauth_flows(hass)) == 1  # must not block the user flow

    result = cast(dict, await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"}))
    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert mock_config_entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"
    reload.assert_called_once_with(mock_config_entry.entry_id)
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1


async def test_readding_a_migrated_account_adopts_the_old_entry(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    """No duplicate: the migrated entry (no unique id yet) is matched by its e-mail."""
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    result = cast(dict, await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"}))
    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert entry.unique_id == ACCOUNT_ID
    assert entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"
    reload.assert_called_once()


async def test_migrated_entry_reauth_with_an_account_of_another_entry(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations, auth0
):
    """Two entries must never end up with the same account."""
    mock_config_entry.add_to_hass(hass)  # already has ACCOUNT_ID
    legacy = _legacy_entry()
    legacy.add_to_hass(hass)
    result = cast(dict, await legacy.start_reauth_flow(hass))

    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["reason"] == "account_already_configured"
    assert legacy.unique_id is None
    reload.assert_not_called()


@pytest.mark.parametrize("email", [None, "", 42])
async def test_migrated_entry_needs_a_matching_email(
    hass: HomeAssistant, enable_custom_integrations, auth0, email
):
    """Without an e-mail address to compare, the account cannot be confirmed."""
    auth0.user = {**PROFILE, "email": email}
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    result = cast(dict, await entry.start_reauth_flow(hass))
    with patch(RELOAD) as reload:
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["reason"] == "wrong_account"
    assert entry.unique_id is None
    assert CONF_TOKEN not in entry.data
    reload.assert_not_called()


async def test_migrated_entry_email_matches_case_insensitively(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    auth0.user = {**PROFILE, "email": PROFILE["email"].upper()}
    entry = _legacy_entry()
    entry.add_to_hass(hass)
    result = cast(dict, await entry.start_reauth_flow(hass))
    with patch(RELOAD):
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["reason"] == "reauth_successful"
    assert entry.unique_id == ACCOUNT_ID


async def test_every_placeholder_of_the_forms_is_filled(
    hass: HomeAssistant, mock_config_entry: MockConfigEntry, enable_custom_integrations
):
    """A placeholder without a value shows up as raw `{name}` text in the dialog."""
    strings = json.loads(
        (Path(__file__).parent.parent / "custom_components/einskomma5grad/strings.json").read_text()
    )["config"]["step"]

    mock_config_entry.add_to_hass(hass)
    reauth = cast(dict, await mock_config_entry.start_reauth_flow(hass))
    user = cast(dict, await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER}))

    for result in (user, reauth):
        used = set(re.findall(r"\{(\w+)\}", strings[result["step_id"]]["description"]))
        assert used <= set(result["description_placeholders"]), result["step_id"]
        assert result["description_placeholders"]["helper_url"].startswith("https://chromewebstore.google.com/")
