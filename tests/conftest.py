"""Fixtures for 1KOMMA5GRAD integration tests."""

import json
import re
import time
from pathlib import Path
from typing import cast
from unittest.mock import MagicMock, patch

import jwt
import pytest
from homeassistant.const import CONF_SCAN_INTERVAL, CONF_TOKEN, CONF_USERNAME
from homeassistant.core import HomeAssistant
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.einskomma5grad.const import DOMAIN

MOCK_DIR = (
    Path(__file__).parent.parent
    / "custom_components"
    / "einskomma5grad"
    / "test"
    / "mocks"
)

SYSTEM_ID = "a1b2c3d4-0000-0000-0000-000000000001"
EV_ID = "00000000-0000-0000-0000-000000000000"

# HA slugifies entity names: dashes become underscores
SYSTEM_SLUG = SYSTEM_ID.replace("-", "_")
EV_SLUG = EV_ID.replace("-", "_")


def load_mock(filename: str) -> dict | list:
    """Load a mock JSON file."""
    with open(MOCK_DIR / filename) as f:
        return json.load(f)


ACCOUNT_ID = "auth0|test-account"


def fake_jwt(sub: str = ACCOUNT_ID, expires_in: int = 3600) -> str:
    """An unsigned stand-in for an Auth0 access token with `sub` and `exp`."""
    return jwt.encode({"sub": sub, "exp": int(time.time()) + expires_in}, "secret", algorithm="HS256")


def token_set(
    sub: str = ACCOUNT_ID, refresh_token: str = "refresh-1", expires_in: int = 3600
) -> dict:
    """A token set like the one the config flow stores."""
    return {
        "access_token": fake_jwt(sub, expires_in),
        "refresh_token": refresh_token,
        "expires_in": expires_in,
        "expires_at": int(time.time()) + expires_in,
        "token_type": "Bearer",
    }


@pytest.fixture
def mock_config_entry() -> MockConfigEntry:
    """Create a mock config entry."""
    return MockConfigEntry(
        domain="einskomma5grad",
        title="Test System",
        version=2,
        data={
            CONF_TOKEN: token_set(),
            CONF_USERNAME: "test@example.com",
        },
        options={CONF_SCAN_INTERVAL: 60},
        unique_id=ACCOUNT_ID,
    )


def _make_response(data, status=200):
    resp = MagicMock()
    resp.status_code = status
    resp.json.return_value = data
    resp.text = json.dumps(data)
    return resp



_INSIGHT_MOCKS = (
    # Order matters: the savings URL also contains "energy-trader".
    ("energy-trader-savings", "GET_energy-trader-savings_id_month.json"),
    ("energy-trader", "GET_energy-trader.json"),
    ("heartbeat-prices", "GET_heartbeat-prices.json"),
    ("heartbeat-ai/optimizations", "GET_heartbeat-ai_optimizations.json"),
    ("comparison-price", "GET_comparison-price.json"),
    ("energy-savings", "GET_systems_id_energy-savings.json"),
)


def insight_response(url):
    """Return the mock response for the price and savings endpoints, or None."""
    for marker, mock in _INSIGHT_MOCKS:
        if marker in url:
            return _make_response(load_mock(mock))
    return None

@pytest.fixture
def mock_api():
    """Mock all API calls made by the integration."""
    mock_data = {
        "systems": load_mock("GET_systems.json"),
        "live_overview": load_mock("GET_systems_id_live-overview.json"),
        "prices": load_mock("GET_systems_id_charts_market-prices.json"),
        "ems_settings": load_mock("GET_systems_id_ems_actions_get-settings.json"),
        "ev_chargers": load_mock("GET_sites_id_assets_evs.json"),
        "ev_modes": load_mock(
            "GET_sites_id_assets_evs_displayed-ev-charging-modes.json"
        ),
        "status_and_assets": load_mock("GET_sites_id_status-and-assets.json"),
        "energy_today": load_mock("GET_systems_id_energy-historical.json"),
        "optimizations": load_mock("GET_heartbeat-ai_optimizations.json"),
    }

    def get_router(url, **kwargs):
        if "heartbeat-ai/optimizations" in url:
            return _make_response(mock_data["optimizations"])
        if "/api/v1/systems/" in url and url.endswith("/details"):
            return _make_response(cast(dict, mock_data["systems"])["data"][0])
        if re.search(r"/api/v4/systems/[^/]+$", url):
            return _make_response(cast(dict, mock_data["systems"])["data"][0])
        if (insight := insight_response(url)) is not None:
            return insight
        if "status-and-assets" in url:
            return _make_response(mock_data["status_and_assets"])
        if "energy-historical" in url:
            return _make_response(mock_data["energy_today"])
        if "/api/v2/systems" in url:
            # Distinguish list vs single system: /api/v2/systems vs /api/v2/systems/{id}
            path = url.split("/api/v2/systems")[1]
            if path and path != "/":
                # Single system request — return the first system object directly
                return _make_response(cast(dict, mock_data["systems"])["data"][0])
            return _make_response(mock_data["systems"])
        if "live-overview" in url:
            return _make_response(mock_data["live_overview"])
        if "market-prices" in url:
            return _make_response(mock_data["prices"])
        if "get-settings" in url:
            return _make_response(mock_data["ems_settings"])
        if "displayed-ev-charging-modes" in url:
            return _make_response(mock_data["ev_modes"])
        if "/assets/evs" in url:
            return _make_response(mock_data["ev_chargers"])
        raise ValueError(f"Unexpected GET URL: {url}")

    def post_router(url, **kwargs):
        if "set-manual-override" in url:
            return _make_response({}, status=201)
        raise ValueError(f"Unexpected POST URL: {url}")

    def patch_router(url, **kwargs):
        if "/assets/evs/" in url:
            return _make_response({})
        raise ValueError(f"Unexpected PATCH URL: {url}")

    # Patch Client to avoid OAuth/JWKS network calls
    # Patch requests at the module level in each API file
    with (
        patch(
            "custom_components.einskomma5grad.coordinator.Client"
        ) as mock_client_cls,
        patch(
            "custom_components.einskomma5grad.api.systems.requests.get",
            side_effect=get_router,
        ),
        patch(
            "custom_components.einskomma5grad.api.system.requests.get",
            side_effect=get_router,
        ),
        patch(
            "custom_components.einskomma5grad.api.system.requests.post",
            side_effect=post_router,
        ),
        patch(
            "custom_components.einskomma5grad.api.ev_charger.requests.patch",
            side_effect=patch_router,
        ),
    ):
        client = MagicMock()
        client.get_token.return_value = "mock_token"
        client.HEARTBEAT_API = "https://heartbeat.1komma5grad.com"
        client.get.side_effect = get_router
        client.post.side_effect = post_router
        client.patch.side_effect = patch_router
        mock_client_cls.return_value = client

        yield {"client": client, "client_cls": mock_client_cls, "data": mock_data}


@pytest.fixture
async def setup_integration(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    mock_api,
    enable_custom_integrations,
) -> MockConfigEntry:
    """Set up the integration with mocked API."""
    mock_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()

    # Trigger a coordinator refresh so entities receive their first update
    coordinator = hass.data[DOMAIN][mock_config_entry.entry_id].coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()

    return mock_config_entry
