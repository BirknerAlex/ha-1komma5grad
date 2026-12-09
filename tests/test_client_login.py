"""Browser login, code exchange and refresh token handling of the API client.

The Auth0 login page shows a captcha, so the client never signs in with a password.
It builds the login link, exchanges the code of the pasted callback URL and then
lives on the (possibly rotating) refresh token.
"""

import threading
import time
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qsl, urlsplit

import jwt
import pytest
import requests

from custom_components.einskomma5grad.api.client import (
    AUTH0_CLIENT,
    AUTH0_SDK_HEADERS,
    Client,
    build_authorize_url,
    generate_code_challenge,
    parse_callback,
)
from custom_components.einskomma5grad.api.error import (
    AuthenticationError,
    AuthorizationFailedError,
    CodeExpiredError,
    InvalidCallbackError,
    InvalidCredentialsError,
)
from tests.conftest import token_set

CALLBACK = (
    "io.onecommafive.my.production.app://auth.1komma5grad.com/ios/"
    "io.onecommafive.my.production.app/callback?code=the-code_1.x~y&state=the-state"
)


def _token(sub: str = "auth0|test") -> str:
    return jwt.encode({"sub": sub}, "secret", algorithm="HS256")


def _response(status: int, json_data=None, text: str = ""):
    res = MagicMock(status_code=status)
    if json_data is not None:
        res.json.return_value = json_data
        text = text or str(json_data)
    else:
        res.json.side_effect = ValueError("no json")
    res.text = text
    res.content = text.encode()
    res.headers = {}
    return res


def test_auth0_client_matches_the_app() -> None:
    """auth0-flutter 1.14.0 on iOS 27.0, exactly as captured from the app."""
    assert AUTH0_CLIENT == (
        "eyJ2ZXJzaW9uIjoiMS4xNC4wIiwibmFtZSI6ImF1dGgwLWZsdXR0ZXIiLCJlbnYiOnsic3dpZnQiOiI1Ln"
        "giLCJpT1MiOiIyNy4wIiwiY29yZSI6IjIuMTAuMCJ9fQ"
    )


def test_api_requests_carry_app_headers() -> None:
    client = Client()
    client.token_set = {"access_token": _token()}

    with patch("requests.get", return_value=_response(200)) as get:
        client.get(
            "https://heartbeat.1komma5grad.com/api/v2/systems",
            headers={"Authorization": "Bearer t", "accept-language": "en"},
        )
    headers = get.call_args.kwargs["headers"]
    assert headers["x-app-version"] == "1.83.0"
    assert headers["x-app-build-number"] == "3320"
    assert headers["x-platform"] == "ios"
    assert headers["user-agent"].startswith("1KOMMA5%C2%B0/3320 ")
    assert headers["x-user-id"] == "auth0|test"
    assert headers["Authorization"] == "Bearer t"
    assert headers["accept-language"] == "en"  # the caller's headers win


def test_auth_and_foreign_hosts_get_no_app_headers() -> None:
    client = Client()
    with patch("requests.get", return_value=_response(200)) as get:
        client.get("https://auth.1komma5grad.com/.well-known/jwks.json")
        client.get("https://example.com/x")
    assert all("headers" not in call.kwargs for call in get.call_args_list)


def test_password_login_is_gone() -> None:
    """The captcha protected login page must never be called by the integration."""
    assert not hasattr(Client, "login")
    with pytest.raises(TypeError):
        Client("user", "pw", "extra")  # type: ignore[call-arg]


# --- Login link ---------------------------------------------------------------


def test_authorize_url_looks_like_the_app() -> None:
    """Same parameters in the same order as the app's /authorize request."""
    url = build_authorize_url("the-verifier", "the-state", "me@example.com")

    parts = urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == "https://auth.1komma5grad.com/authorize"
    params = parse_qsl(parts.query)
    assert [key for key, _ in params] == [
        "state", "response_type", "redirect_uri", "client_id", "code_challenge_method",
        "login_hint", "audience", "code_challenge", "ui_locales", "scope", "auth0Client",
    ]
    values = dict(params)
    assert values["state"] == "the-state"
    assert values["response_type"] == "code"
    assert values["redirect_uri"] == Client.REDIRECT_URL
    assert values["client_id"] == Client.CLIENT_ID
    assert values["code_challenge_method"] == "S256"
    assert values["login_hint"] == "me@example.com"
    assert values["audience"] == Client.AUDIENCE
    assert values["code_challenge"] == generate_code_challenge("the-verifier")
    assert "the-verifier" not in url  # only the challenge leaves Home Assistant
    assert values["scope"] == "openid profile email offline_access"  # refresh token
    assert values["auth0Client"] == AUTH0_CLIENT


def test_authorize_url_without_login_hint() -> None:
    params = dict(parse_qsl(urlsplit(build_authorize_url("v", "s")).query))
    assert "login_hint" not in params


# --- Pasted callback ------------------------------------------------------------


@pytest.mark.parametrize(
    ("pasted", "expected"),
    [
        (CALLBACK, ("the-code_1.x~y", "the-state")),
        (f'  "{CALLBACK}"\n', ("the-code_1.x~y", "the-state")),
        (f"<{CALLBACK}>", ("the-code_1.x~y", "the-state")),
        ("code=the-code&state=the-state", ("the-code", "the-state")),
        ("?code=the-code&state=the-state", ("the-code", "the-state")),
        ("state=the-state&code=the-code", ("the-code", "the-state")),
        (f"{CALLBACK}#fragment", ("the-code_1.x~y", "the-state")),
        ("the-code", ("the-code", None)),
        (" 'the-code' ", ("the-code", None)),
        (CALLBACK.split("&state=")[0], ("the-code_1.x~y", None)),
        # Copied from a browser message, a header line or with typographic quotes
        (
            f"Failed to launch '{CALLBACK}' because the scheme does not have a registered handler.",
            ("the-code_1.x~y", "the-state"),
        ),
        (f"location: {CALLBACK}\ncontent-length: 0", ("the-code_1.x~y", "the-state")),
        (f"\u201c{CALLBACK}\u201d", ("the-code_1.x~y", "the-state")),
        (f"\u201e{CALLBACK}\u201c", ("the-code_1.x~y", "the-state")),
        (f"({CALLBACK})", ("the-code_1.x~y", "the-state")),
    ],
)
def test_parse_callback(pasted: str, expected: tuple) -> None:
    assert parse_callback(pasted) == expected


def test_parse_callback_reports_auth0_errors() -> None:
    with pytest.raises(AuthorizationFailedError) as err:
        parse_callback(
            "io.onecommafive.my.production.app://x/callback"
            "?error=access_denied&error_description=Login%20aborted&state=s"
        )
    assert err.value.error == "access_denied"
    assert err.value.description == "Login aborted"


@pytest.mark.parametrize(
    "pasted",
    [
        "",
        "   ",
        "hello world",
        "https://auth.1komma5grad.com/u/login?state=abc",
        "io.onecommafive.my.production.app://x/callback?code=&state=s",
        "code=a%20b",
        "not/a/code",
    ],
)
def test_parse_callback_rejects_nonsense(pasted: str) -> None:
    with pytest.raises(InvalidCallbackError):
        parse_callback(pasted)


# --- Code exchange --------------------------------------------------------------


def test_exchange_code_like_the_app() -> None:
    updates: list[dict] = []
    client = Client(on_token_update=lambda tokens, _previous: updates.append(tokens))
    response = {"access_token": _token(), "refresh_token": "r1", "expires_in": 86400}

    with patch("requests.post", return_value=_response(200, response)) as post:
        result = client.exchange_code("the-code", "the-verifier")

    assert post.call_args.args[0] == "https://auth.1komma5grad.com/oauth/token"
    assert post.call_args.kwargs["json"] == {
        "client_id": Client.CLIENT_ID,
        "code": "the-code",
        "code_verifier": "the-verifier",
        "grant_type": "authorization_code",
        "redirect_uri": Client.REDIRECT_URL,
    }
    assert post.call_args.kwargs["headers"] == AUTH0_SDK_HEADERS
    assert result["refresh_token"] == "r1"
    assert abs(result["expires_at"] - (time.time() + 86400)) < 5
    assert client.token_set == result
    assert updates == [result]
    assert client.user_id() == "auth0|test"


@pytest.mark.parametrize("status", [400, 403])
def test_exchange_rejected_code(status: int) -> None:
    """An expired, reused or foreign code needs a new login link."""
    client = Client()
    body = {"error": "invalid_grant", "error_description": "Invalid authorization code"}
    with (
        patch("requests.post", return_value=_response(status, body)),
        pytest.raises(CodeExpiredError),
    ):
        client.exchange_code("old-code", "v")
    assert client.token_set is None


@pytest.mark.parametrize(
    "response",
    [
        _response(500, text="oops"),
        _response(400, {"error": "invalid_request"}),
        _response(200, {"access_token": "a"}),  # no refresh token: no offline_access
        _response(200, {"refresh_token": "r"}),
        _response(200, text="<html>"),
    ],
)
def test_exchange_other_failures(response) -> None:
    client = Client()
    with patch("requests.post", return_value=response), pytest.raises(AuthenticationError) as err:
        client.exchange_code("c", "v")
    assert not isinstance(err.value, CodeExpiredError)
    assert client.token_set is None


def test_exchange_network_error() -> None:
    with (
        patch("requests.post", side_effect=requests.ConnectionError("down")),
        pytest.raises(AuthenticationError),
    ):
        Client().exchange_code("c", "v")


# --- Refresh ----------------------------------------------------------------------


def _expired_client(
    updates: list | None = None, refresh_token: str = "r1", previous: list | None = None
) -> Client:
    tokens = token_set(refresh_token=refresh_token, expires_in=-10)

    def store(new_tokens: dict, previous_refresh_token: str | None) -> None:
        if updates is not None:
            updates.append(new_tokens)
        if previous is not None:
            previous.append(previous_refresh_token)

    return Client(token_set=tokens, on_token_update=store)


def test_get_token_without_login_asks_for_a_new_login() -> None:
    with patch("requests.post") as post, pytest.raises(InvalidCredentialsError):
        Client().get_token()
    post.assert_not_called()


def test_valid_token_is_not_refreshed() -> None:
    tokens = token_set()
    client = Client(token_set=tokens)
    with patch("requests.post") as post:
        assert client.get_token() == tokens["access_token"]
    post.assert_not_called()


def test_constructor_copies_the_token_set() -> None:
    tokens = token_set()
    client = Client(token_set=tokens)
    assert client.token_set == tokens
    assert client.token_set is not tokens


def test_refresh_with_rotation_reports_the_new_token() -> None:
    updates: list[dict] = []
    previous: list[str | None] = []
    client = _expired_client(updates, previous=previous)
    new_access = _token("auth0|test")
    response = {"access_token": new_access, "refresh_token": "r2", "expires_in": 600}

    with patch("requests.post", return_value=_response(200, response)) as post:
        assert client.get_token() == new_access

    assert post.call_args.kwargs["json"] == {
        "client_id": Client.CLIENT_ID,
        "refresh_token": "r1",
        "grant_type": "refresh_token",
    }
    assert post.call_args.kwargs["headers"] == AUTH0_SDK_HEADERS
    assert len(updates) == 1
    assert updates[0]["refresh_token"] == "r2"
    assert updates[0]["access_token"] == new_access
    assert abs(updates[0]["expires_at"] - (time.time() + 600)) < 5
    assert updates[0] is not client.token_set  # a copy, safe to store
    assert previous == ["r1"]  # the writer can tell which sign-in it belongs to


def test_refresh_without_rotation_keeps_the_refresh_token() -> None:
    updates: list[dict] = []
    client = _expired_client(updates)
    response = {"access_token": _token(), "expires_in": 600}

    with patch("requests.post", return_value=_response(200, response)):
        client.get_token()

    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"
    assert updates[0]["refresh_token"] == "r1"


def test_refresh_without_expires_in_falls_back_to_the_jwt() -> None:
    client = _expired_client()
    with patch("requests.post", return_value=_response(200, {"access_token": _token()})):
        client.get_token()
    assert client.token_set is not None
    assert "expires_at" not in client.token_set  # the stale one must not stay


@pytest.mark.parametrize("status", [400, 401, 403])
def test_rejected_refresh_token_asks_for_a_new_login(status: int) -> None:
    updates: list[dict] = []
    client = _expired_client(updates)
    body = {"error": "invalid_grant", "error_description": "Unknown or invalid refresh token."}
    with (
        patch("requests.post", return_value=_response(status, body)) as post,
        pytest.raises(InvalidCredentialsError),
    ):
        client.get_token()
    assert post.call_count == 1  # no retries, no password fallback
    assert updates == []


@pytest.mark.parametrize(
    "response",
    [
        _response(500, text="Internal Server Error"),
        _response(503, text="<html>"),
        _response(429, {"error": "too_many_requests"}),
        _response(403, {"error": "unauthorized_client"}),
        _response(200, text="<html>"),
    ],
)
def test_temporary_refresh_failures_do_not_ask_for_a_new_login(response) -> None:
    """Server errors are retried on the next poll instead of starting a reauth."""
    client = _expired_client()
    with patch("requests.post", return_value=response), pytest.raises(AuthenticationError) as err:
        client.get_token()
    assert not isinstance(err.value, InvalidCredentialsError)
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"  # kept for the next try


def test_refresh_network_error_does_not_ask_for_a_new_login() -> None:
    client = _expired_client()
    with (
        patch("requests.post", side_effect=requests.Timeout("slow")),
        pytest.raises(AuthenticationError) as err,
    ):
        client.get_token()
    assert not isinstance(err.value, InvalidCredentialsError)


def test_missing_refresh_token_asks_for_a_new_login() -> None:
    tokens = token_set(expires_in=-10)
    del tokens["refresh_token"]
    with patch("requests.post") as post, pytest.raises(InvalidCredentialsError):
        Client(token_set=tokens).get_token()
    post.assert_not_called()


def test_failing_token_store_does_not_break_the_refresh() -> None:
    def broken_store(_tokens: dict, _previous: str | None) -> None:
        raise RuntimeError("boom")

    client = Client(token_set=token_set(expires_in=-10), on_token_update=broken_store)
    response = {"access_token": _token(), "refresh_token": "r2", "expires_in": 600}
    with patch("requests.post", return_value=_response(200, response)):
        assert client.get_token() == response["access_token"]


class _ContendedLock:
    """Wraps the refresh lock and reports when a thread has to wait for it."""

    def __init__(self, waiters_expected: int) -> None:
        self._lock = threading.Lock()
        self._waiting = 0
        self._count_lock = threading.Lock()
        self.all_waiting = threading.Event()
        self._expected = waiters_expected

    def __enter__(self):
        if not self._lock.acquire(blocking=False):
            with self._count_lock:
                self._waiting += 1
                if self._waiting >= self._expected:
                    self.all_waiting.set()
            self._lock.acquire()
        return self

    def __exit__(self, *_exc) -> None:
        self._lock.release()


def test_parallel_requests_refresh_only_once() -> None:
    """With rotation a second refresh would spend the already used token."""
    updates: list[dict] = []
    client = _expired_client(updates)
    lock = _ContendedLock(waiters_expected=3)
    client._refresh_lock = lock  # type: ignore[assignment]
    started = threading.Event()
    release = threading.Event()
    response = {"access_token": _token(), "refresh_token": "r2", "expires_in": 600}

    def slow_post(*_args, **_kwargs):
        started.set()
        assert release.wait(5)
        return _response(200, response)

    results: list[str] = []
    errors: list[BaseException] = []

    def worker() -> None:
        try:
            results.append(client.get_token())
        except BaseException as err:  # noqa: BLE001
            errors.append(err)

    threads = [threading.Thread(target=worker) for _ in range(4)]
    try:
        with patch("requests.post", side_effect=slow_post) as post:
            threads[0].start()
            assert started.wait(5)
            for thread in threads[1:]:
                thread.start()
            # The other three really wait for the lock while the first refresh runs.
            assert lock.all_waiting.wait(5)
            release.set()
            for thread in threads:
                thread.join(5)
    finally:
        release.set()  # never leave a worker blocked if an assertion failed

    assert errors == []
    assert post.call_count == 1
    assert results == [response["access_token"]] * 4
    assert len(updates) == 1


def test_expires_at_wins_over_the_jwt() -> None:
    """The stored expiry decides, so an opaque access token works as well."""
    client = Client(token_set={"access_token": "opaque", "expires_at": time.time() + 3600})
    assert not client.is_token_expiring(60)
    client.token_set = {"access_token": "opaque", "expires_at": time.time() + 30}
    assert client.is_token_expiring(60)
    # Without expires_at the JWT's exp is used; an undecodable token counts as expiring.
    client.token_set = {"access_token": "opaque"}
    assert client.is_token_expiring(60)



# --- Kept across reloads ----------------------------------------------------------------


def test_adopt_takes_a_new_login() -> None:
    """After a reauth the stored token set is newer than the client's."""
    client = Client(token_set=token_set(refresh_token="old"))
    fresh = token_set(refresh_token="from-reauth")
    client.adopt(fresh)
    assert client.token_set == fresh


def test_adopt_ignores_a_token_the_client_already_rotated() -> None:
    """A reload before the rotated token is written back must not revive the spent one."""
    client = _expired_client(refresh_token="r1")
    stored = dict(client.token_set or {})
    response = {"access_token": _token(), "refresh_token": "r2", "expires_in": 600}
    with patch("requests.post", return_value=_response(200, response)):
        client.get_token()

    client.adopt(stored)  # still the spent r1
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r2"


def test_adopt_without_token_keeps_the_current_one() -> None:
    client = Client(token_set=token_set(refresh_token="r1"))
    client.adopt(None)
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"


def test_adopt_into_an_empty_client() -> None:
    client = Client()
    client.adopt(token_set(refresh_token="r1"))
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"


# --- Odd token responses ------------------------------------------------------------------


@pytest.mark.parametrize("value", [None, "", "  ", 42])
def test_malformed_refresh_token_keeps_the_current_one(value) -> None:
    updates: list[dict] = []
    client = _expired_client(updates)
    response = {"access_token": _token(), "refresh_token": value, "expires_in": 600}
    with patch("requests.post", return_value=_response(200, response)):
        client.get_token()
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"
    assert updates[0]["refresh_token"] == "r1"


@pytest.mark.parametrize("value", ["", "   ", None, 7])
def test_empty_access_token_is_rejected(value) -> None:
    client = _expired_client()
    response = {"access_token": value, "refresh_token": "r2", "expires_in": 600}
    with patch("requests.post", return_value=_response(200, response)), pytest.raises(
        AuthenticationError
    ) as err:
        client.get_token()
    assert not isinstance(err.value, InvalidCredentialsError)
    assert client.token_set is not None
    assert client.token_set["refresh_token"] == "r1"


@pytest.mark.parametrize(
    "expires_in", [float("inf"), float("-inf"), float("nan"), -5, 0, 10**12, "3600", True]
)
def test_unusable_expires_in_falls_back_to_the_jwt(expires_in) -> None:
    client = _expired_client()
    response = {"access_token": _token(), "expires_in": expires_in}
    with patch("requests.post", return_value=_response(200, response)):
        client.get_token()
    assert client.token_set is not None
    assert "expires_at" not in client.token_set


@pytest.mark.parametrize("value", ["", "   ", None])
def test_exchange_rejects_an_empty_refresh_token(value) -> None:
    response = {"access_token": _token(), "refresh_token": value, "expires_in": 600}
    with patch("requests.post", return_value=_response(200, response)), pytest.raises(
        AuthenticationError
    ):
        Client().exchange_code("c", "v")


def test_parse_callback_error_carries_its_state() -> None:
    with pytest.raises(AuthorizationFailedError) as err:
        parse_callback(f"{Client.REDIRECT_URL}?error=access_denied&state=old-state")
    assert err.value.state == "old-state"
