"""Setup through the browser login: link, pasted callback URL, code exchange."""

from typing import Any, cast
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

import pytest
from homeassistant.const import CONF_SCAN_INTERVAL, CONF_TOKEN, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.einskomma5grad.api.client import Client, generate_code_challenge
from custom_components.einskomma5grad.config_flow import HeartbeatConfigFlow
from custom_components.einskomma5grad.const import (
    CONF_CALLBACK_URL,
    CONF_ERROR_REPORTING,
    DOMAIN,
)
from tests.conftest import ACCOUNT_ID, fake_jwt, load_mock

CALLBACK_BASE = f"{Client.REDIRECT_URL}?code="

# Synthetic profile, so the tests do not depend on the content of the captured mock.
PROFILE = {
    "email": "jane.doe@example.com",
    "firstName": "Jane",
    "lastName": "Doe",
    "id": "00000000-0000-0000-0000-000000000000",
}


def auth_params(result: dict) -> dict[str, str]:
    """Query parameters of the login link shown in the form."""
    url = result["description_placeholders"]["auth_url"]
    assert url.startswith("https://auth.1komma5grad.com/authorize?")
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def callback_for(result: dict, code: str = "the-code") -> str:
    """The callback URL the browser would be redirected to for this form's link."""
    return f"{CALLBACK_BASE}{code}&state={auth_params(result)['state']}"


def _response(status: int, data: Any) -> MagicMock:
    res = MagicMock(status_code=status, text=str(data), content=b"x")
    res.json.return_value = data
    return res


class FakeAuth0:
    """Answers the token endpoint and the user endpoint like the real services."""

    def __init__(self, sub: str = ACCOUNT_ID, token_status: int = 200, token_error: str = ""):
        self.sub = sub
        self.token_status = token_status
        self.token_error = token_error
        self.token_requests: list[dict] = []
        self.user: Any = dict(PROFILE)
        self.user_status = 200
        self.token_expires_in = 86400
        self.refresh_requests: list[dict] = []

    def post(self, url: str, **kwargs):
        assert url == Client.TOKEN_URL
        if kwargs["json"]["grant_type"] == "refresh_token":
            self.refresh_requests.append(kwargs["json"])
            return _response(
                200,
                {"access_token": fake_jwt(self.sub), "refresh_token": "refresh-rotated", "expires_in": 86400},
            )
        self.token_requests.append(kwargs["json"])
        if self.token_status != 200:
            return _response(self.token_status, {"error": self.token_error})
        return _response(
            200,
            {
                "access_token": fake_jwt(self.sub),
                "refresh_token": "refresh-from-login",
                "id_token": "id",
                "expires_in": self.token_expires_in,
                "token_type": "Bearer",
            },
        )

    def get(self, url: str, **kwargs):
        assert url.endswith("/api/v1/users/me")
        return _response(self.user_status, self.user)


@pytest.fixture
def auth0():
    fake = FakeAuth0()
    with (
        patch("requests.post", side_effect=fake.post),
        patch("requests.get", side_effect=fake.get),
        patch("custom_components.einskomma5grad.async_setup_entry", return_value=True),
    ):
        yield fake


async def _start(hass: HomeAssistant) -> dict:
    return cast(
        dict, await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    )


async def _submit(hass: HomeAssistant, result: dict, data: dict) -> dict:
    return cast(dict, await hass.config_entries.flow.async_configure(result["flow_id"], data))


async def test_form_shows_the_login_link(hass: HomeAssistant, enable_custom_integrations):
    result = await _start(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"
    params = auth_params(result)
    assert params["client_id"] == Client.CLIENT_ID
    assert params["redirect_uri"] == Client.REDIRECT_URL
    assert len(params["state"]) >= 32
    assert "login_hint" not in params
    assert list(result["data_schema"].schema) == [CONF_CALLBACK_URL, CONF_SCAN_INTERVAL]


async def test_setup_with_pasted_callback(hass: HomeAssistant, enable_custom_integrations, auth0):
    result = await _start(hass)
    params = auth_params(result)
    result = await _submit(
        hass, result, {CONF_CALLBACK_URL: f'  "{callback_for(result)}" ', CONF_SCAN_INTERVAL: 120}
    )

    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Jane Doe"
    entry = result["result"]
    assert entry.unique_id == ACCOUNT_ID
    assert entry.version == 2
    assert set(entry.data) == {CONF_TOKEN, CONF_USERNAME}  # no password anywhere
    assert entry.data[CONF_USERNAME] == PROFILE["email"]
    assert entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"
    assert "expires_at" in entry.data[CONF_TOKEN]
    assert entry.options == {CONF_SCAN_INTERVAL: 120, CONF_ERROR_REPORTING: False}

    # The code was exchanged with the verifier whose challenge was in the link.
    (request,) = auth0.token_requests
    assert request["code"] == "the-code"
    assert request["grant_type"] == "authorization_code"
    assert generate_code_challenge(request["code_verifier"]) == params["code_challenge"]


async def test_only_the_code_can_be_pasted(hass: HomeAssistant, enable_custom_integrations, auth0):
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: "just-the-code"})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert auth0.token_requests[0]["code"] == "just-the-code"


async def test_title_falls_back_to_the_email(hass: HomeAssistant, enable_custom_integrations, auth0):
    auth0.user = {"email": "max@example.com", "firstName": None}
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["title"] == "max@example.com"


async def test_wrong_state_is_rejected(hass: HomeAssistant, enable_custom_integrations, auth0):
    """A callback from another (older) login is not accepted."""
    result = await _start(hass)
    link = result["description_placeholders"]["auth_url"]
    result = await _submit(
        hass, result, {CONF_CALLBACK_URL: f"{CALLBACK_BASE}c&state=someone-elses-state"}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_callback"}
    assert auth0.token_requests == []
    # The link is still valid, the user can still paste the right URL.
    assert result["description_placeholders"]["auth_url"] == link


@pytest.mark.parametrize(
    "pasted",
    ["https://auth.1komma5grad.com/u/login?state=abc", "hello world", "   "],
)
async def test_nonsense_is_rejected(
    hass: HomeAssistant, enable_custom_integrations, auth0, pasted: str
):
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: pasted})
    assert result["errors"] == {"base": "invalid_callback"}
    assert auth0.token_requests == []


async def test_expired_code_creates_a_new_link(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    auth0.token_status, auth0.token_error = 403, "invalid_grant"
    result = await _start(hass)
    first_link = result["description_placeholders"]["auth_url"]
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["errors"] == {"base": "code_expired"}
    assert result["description_placeholders"]["auth_url"] != first_link

    # The new link works.
    auth0.token_status = 200
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result, "new-code")})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert auth0.token_requests[-1]["code"] == "new-code"


async def test_auth0_error_in_callback(hass: HomeAssistant, enable_custom_integrations, auth0):
    result = await _start(hass)
    state = auth_params(result)["state"]
    result = await _submit(
        hass,
        result,
        {CONF_CALLBACK_URL: f"{Client.REDIRECT_URL}?error=access_denied&state={state}"},
    )
    assert result["errors"] == {"base": "auth_failed"}
    assert auth0.token_requests == []


async def test_server_error_keeps_the_link_for_a_retry(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    """Not a wrong login, and the same URL can be pasted again: the code may still work."""
    auth0.token_status = 500
    result = await _start(hass)
    link = result["description_placeholders"]["auth_url"]
    callback = callback_for(result)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback})
    assert result["errors"] == {"base": "cannot_connect"}
    assert result["description_placeholders"]["auth_url"] == link

    auth0.token_status = 200
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_unexpected_error(hass: HomeAssistant, enable_custom_integrations, auth0):
    result = await _start(hass)
    with patch.object(Client, "exchange_code", side_effect=RuntimeError("boom")):
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["errors"] == {"base": "unknown"}


async def test_same_account_twice_is_rejected_and_renews_the_token(
    hass: HomeAssistant, enable_custom_integrations, auth0, mock_config_entry: MockConfigEntry
):
    mock_config_entry.add_to_hass(hass)
    with patch("homeassistant.config_entries.ConfigEntries.async_reload"):
        result = await _start(hass)
        result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})

    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"
    assert len(hass.config_entries.async_entries(DOMAIN)) == 1
    assert mock_config_entry.data[CONF_TOKEN]["refresh_token"] == "refresh-from-login"


async def test_other_account_can_be_added(
    hass: HomeAssistant, enable_custom_integrations, auth0, mock_config_entry: MockConfigEntry
):
    mock_config_entry.add_to_hass(hass)
    auth0.sub = "auth0|other-account"
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(hass.config_entries.async_entries(DOMAIN)) == 2


def test_config_flow_version() -> None:
    assert HeartbeatConfigFlow.VERSION == 2


async def test_captured_profile_works(hass: HomeAssistant, enable_custom_integrations, auth0):
    """The real (anonymized) /users/me response is understood, whatever its values."""
    auth0.user = cast(dict, load_mock("GET_users-me.json"))
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"]
    assert result["result"].data[CONF_USERNAME] == auth0.user["email"]


@pytest.mark.parametrize(("status", "profile"), [(503, {"error": "x"}), (200, [PROFILE]), (200, "x")])
async def test_failing_profile_shows_a_new_link(
    hass: HomeAssistant, enable_custom_integrations, auth0, status: int, profile: Any
):
    """The code is already exchanged then, so pasting it again cannot work."""
    auth0.user_status, auth0.user = status, profile
    result = await _start(hass)
    link = result["description_placeholders"]["auth_url"]
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "profile_failed"}
    assert result["description_placeholders"]["auth_url"] != link


async def test_error_callback_of_an_old_login_keeps_the_link(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    result = await _start(hass)
    link = result["description_placeholders"]["auth_url"]
    result = await _submit(
        hass, result, {CONF_CALLBACK_URL: f"{Client.REDIRECT_URL}?error=access_denied&state=older"}
    )
    assert result["errors"] == {"base": "invalid_callback"}
    assert result["description_placeholders"]["auth_url"] == link
    # The callback of the current link still works.
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_token_refreshed_while_loading_the_profile_is_saved(
    hass: HomeAssistant, enable_custom_integrations, auth0
):
    """If the new access token is about to expire, the stored set is the refreshed one."""
    auth0.token_expires_in = 30  # below the 60 s refresh margin
    result = await _start(hass)
    result = await _submit(hass, result, {CONF_CALLBACK_URL: callback_for(result)})
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert len(auth0.refresh_requests) == 1
    assert result["result"].data[CONF_TOKEN]["refresh_token"] == "refresh-rotated"
