import base64
import datetime
import hashlib
import json
import logging
import math
import re
import secrets
import threading
import time
from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Any
from urllib.parse import parse_qs, urlencode, urlsplit, urlunsplit

import jwt
import requests
from jwt import PyJWKClient

from .anonymize import describe_body, describe_payload, mask_text, url_template
from .error import (
    AuthenticationError,
    AuthorizationFailedError,
    CodeExpiredError,
    InvalidCallbackError,
    InvalidCredentialsError,
    RequestError,
)

_LOGGER = logging.getLogger(__name__)

REQUEST_TIMEOUT = 30

# Expected failures that say nothing about the API: bad credentials, rate limits.
_EXPECTED_ERROR_STATUS = frozenset({401, 403, 429})

# Called with (method, url without query) and returns a context manager that
# yields an object with `set_http_status(int)`, or None.
HttpTracer = Callable[[str, str], AbstractContextManager[Any]]

# Requests mirror the 1KOMMA5° iOS app (version 1.83.0, build 3320) so they look the same.
APP_PACKAGE = "io.onecommafive.my.production.app"
APP_VERSION = "1.83.0"
APP_BUILD = "3320"
IOS_VERSION = "27.0"
APP_USER_AGENT = f"1KOMMA5%C2%B0/{APP_BUILD} CFNetwork/3896.100.1.2.1 Darwin/27.0.0"
# Sent with every Heartbeat and customer-identity request, next to x-user-id.
APP_HEADERS = {
    "x-app-package-name": APP_PACKAGE,
    "x-system-version": IOS_VERSION,
    "user-agent": APP_USER_AGENT,
    "x-app-build-number": APP_BUILD,
    "x-system-name": "iOS",
    "x-model": "iPhone",
    "x-app-version": APP_VERSION,
    "x-platform": "ios",
    "accept-language": "de",
    "accept": "*/*",
    "x-manufacturer": "apple",
}


def base64_url_encode(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("utf-8")


# Auth0 SDK telemetry, sent as `auth0Client` on /authorize and `auth0-client` on API calls.
AUTH0_CLIENT = base64_url_encode(
    json.dumps(
        {
            "version": "1.14.0",
            "name": "auth0-flutter",
            "env": {"swift": "5.x", "iOS": IOS_VERSION, "core": "2.10.0"},
        },
        separators=(",", ":"),
    ).encode()
)
# Headers of the Auth0 SDK's own requests (token exchange, refresh, JWKS).
AUTH0_SDK_HEADERS = {
    "accept": "*/*",
    "content-type": "application/json",
    "auth0-client": AUTH0_CLIENT,
    "accept-language": "de-DE,de;q=0.9",
    "priority": "u=3",
    "user-agent": APP_USER_AGENT,
}


class Client:
    """Heartbeat API client that lives on the refresh token of a browser login.

    The integration never signs in with a password: the Auth0 login page is protected by
    a captcha (Turnstile) since December 2026. The user signs in once in a browser (see
    `build_authorize_url`), pastes the callback URL, and `exchange_code` turns its code
    into a token set. From then on only the refresh token is used, which Auth0 may rotate
    on every refresh; `on_token_update` is called with each new token set, and the refresh
    token it replaces, so that it can be stored.

    Observed on 2026-12-09: access tokens live 24 h (`expires_in` 86400), and a refresh
    returns a new access and id token but the same refresh token (no rotation). The
    rotation handling stays in place in case Auth0 is reconfigured.
    """

    AUTH_URL = "https://auth.1komma5grad.com"
    AUTHORIZE_URL = f"{AUTH_URL}/authorize"
    TOKEN_URL = f"{AUTH_URL}/oauth/token"
    AUDIENCE = "https://1komma5grad.com/api"
    JWKS_URL = f"{AUTH_URL}/.well-known/jwks.json"
    CLIENT_ID = "zJTm6GFGM5zHcmpl07xTsi6MP0TwRAw6"
    REDIRECT_URL = f"{APP_PACKAGE}://auth.1komma5grad.com/ios/{APP_PACKAGE}/callback"
    SCOPE = "openid profile email offline_access"

    HEARTBEAT_API = "https://heartbeat.1komma5grad.com"

    def __init__(
        self,
        token_set: dict | None = None,
        on_token_update: Callable[[dict, str | None], None] | None = None,
    ):
        self.jwks_client = PyJWKClient(self.JWKS_URL, headers=AUTH0_SDK_HEADERS)
        self.token_set: dict | None = dict(token_set) if token_set else None

        # Called with a copy of the token set after every successful code exchange or
        # refresh, from the thread that did it, and with the refresh token it was
        # obtained with (None for a code exchange). The writer uses the latter to not
        # overwrite a newer sign-in stored in the meantime.
        self.on_token_update = on_token_update

        # Requests run in executor threads, and a refresh started before a reload of the
        # entry can still be running when the next setup uses this client. With refresh
        # token rotation a second, concurrent refresh would use an already spent token.
        self._refresh_lock = threading.Lock()
        # Refresh tokens this client has replaced by rotated ones; never adopted again.
        self._spent_refresh_tokens: set[str] = set()

        # Optional hook to trace outgoing HTTP requests, see HttpTracer.
        self.tracer: HttpTracer | None = None

        # Optional hook for API changes: (kind, endpoint, status, details). It only
        # ever receives anonymized data, see anonymize.py.
        self.on_issue: Callable[[str, str, int | None, dict], None] | None = None

        # Structure of the last response per endpoint, kept to attach to parse errors.
        self.response_shapes: dict[str, Any] = {}

    def _send(self, method: str, url: str, send: Callable[..., Any], **kwargs):
        """Send a request and inspect the response for API changes."""
        res = self._send_traced(method, url, send, **kwargs)
        if self.on_issue is not None:
            self._inspect(method, url, res)
        return res

    def _inspect(self, method: str, url: str, res) -> None:
        """Report unexpected statuses and invalid JSON, remember response shapes."""
        template = url_template(url)
        if (urlsplit(url).hostname or "").startswith("auth."):
            return  # login pages carry credentials, never look at them
        endpoint = f"{method} {template}"
        status = res.status_code
        if status >= 400:
            if status not in _EXPECTED_ERROR_STATUS:
                self.on_issue(  # type: ignore[misc]
                    "http_error", endpoint, status, {"body": describe_body(res)}
                )
            return
        if status == 204 or not res.content:
            return
        try:
            data = res.json()
        except ValueError:
            self.on_issue(  # type: ignore[misc]
                "invalid_json", endpoint, status, {"body": mask_text(res.text)}
            )
            return
        self.response_shapes[endpoint] = describe_payload(data)
        res.json = lambda **_: data  # avoid parsing the body twice

    def _send_traced(self, method: str, url: str, send: Callable[..., Any], **kwargs):
        """Send a request, wrapped in a trace span if a tracer is set."""
        if self.tracer is None:
            return send(url, **kwargs)
        # Drop query and fragment: they carry auth state and PKCE challenges.
        parts = urlsplit(url)
        with self.tracer(method, urlunsplit(parts._replace(query="", fragment=""))) as span:
            res = send(url, **kwargs)
            if span is not None:
                span.set_http_status(res.status_code)
            return res

    def get(self, url: str, **kwargs):
        return self._send("GET", url, requests.get, **self._with_app_headers(url, kwargs))

    def post(self, url: str, **kwargs):
        return self._send("POST", url, requests.post, **self._with_app_headers(url, kwargs))

    def patch(self, url: str, **kwargs):
        return self._send("PATCH", url, requests.patch, **self._with_app_headers(url, kwargs))

    def _with_app_headers(self, url: str, kwargs: dict) -> dict:
        """Add the app's headers to API requests; the caller's headers win."""
        host = urlsplit(url).hostname or ""
        if not host.endswith(".1komma5grad.com") or host.startswith("auth."):
            return kwargs
        headers = dict(APP_HEADERS)
        if user_id := self._user_id():
            headers["x-user-id"] = user_id
        return {**kwargs, "headers": {**headers, **(kwargs.get("headers") or {})}}

    def _user_id(self) -> str | None:
        """Auth0 user id (`sub`) of the current token, which the app sends as x-user-id."""
        if self.token_set is None:
            return None
        try:
            return jwt.decode(
                self.token_set["access_token"],
                options={"verify_signature": False, "verify_exp": False},
                algorithms=["RS256"],
            ).get("sub")
        except (jwt.PyJWTError, KeyError, TypeError):
            return None

    def get_token_parsed(self) -> jwt.PyJWT:
        if self.token_set is None:
            raise AuthenticationError("No token set")

        signing_key = self.jwks_client.get_signing_key_from_jwt(
            self.token_set["access_token"]
        )

        return jwt.decode(
            jwt=self.token_set["access_token"],
            key=signing_key,
            options={"verify_exp": True},
            audience=self.AUDIENCE,
            algorithms=["RS256"],
        )

    def is_token_expiring(self, before: int) -> bool:
        """Whether the access token expires in less than `before` seconds."""
        if self.token_set is None or not self.token_set.get("access_token"):
            return True

        expires_at = self.token_set.get("expires_at")
        if isinstance(expires_at, int | float) and not isinstance(expires_at, bool):
            return expires_at - before < time.time()

        try:
            # Decode locally without signature verification to avoid JWKS network calls
            token = jwt.decode(
                self.token_set["access_token"],
                options={"verify_signature": False, "verify_exp": False},
                algorithms=["RS256"],
            )

            now = datetime.datetime.now(datetime.UTC)
            return token["exp"] - before < now.timestamp()
        except (jwt.PyJWTError, KeyError, TypeError):
            return True

    def get_token(self) -> str:
        """Return a valid access token, refreshing it if it is about to expire.

        Raises InvalidCredentialsError if there is no token or the refresh token was
        rejected: the user has to sign in again in the browser.
        """
        if self.token_set is None:
            raise InvalidCredentialsError("Not signed in")

        if not self.is_token_expiring(60):
            return self._access_token()

        with self._refresh_lock:
            # Another thread may have refreshed while this one waited for the lock.
            if not self.is_token_expiring(60):
                return self._access_token()
            return self._refresh_locked()

    def _access_token(self) -> str:
        if self.token_set is None:
            raise InvalidCredentialsError("Not signed in")
        return self.token_set["access_token"]

    def adopt(self, token_set: dict | None) -> None:
        """Take over a stored token set, unless it is one this client already replaced.

        A client is kept across reloads of its config entry. The stored token set may be
        older than the client's own (a rotated token not written back yet) or newer
        (a new browser login during a reauth); only the latter is taken over.
        """
        with self._refresh_lock:
            if not token_set:
                return
            refresh_token = token_set.get("refresh_token")
            current = (self.token_set or {}).get("refresh_token")
            if refresh_token == current or refresh_token in self._spent_refresh_tokens:
                return
            self.token_set = dict(token_set)

    def refresh_token(self) -> str:
        """Exchange the refresh token for a new access token."""
        with self._refresh_lock:
            return self._refresh_locked()

    def _refresh_locked(self) -> str:
        if self.token_set is None or not self.token_set.get("refresh_token"):
            raise InvalidCredentialsError("No refresh token, sign in again")

        try:
            res = self.post(
                url=self.TOKEN_URL,
                json={
                    "client_id": self.CLIENT_ID,
                    "refresh_token": self.token_set["refresh_token"],
                    "grant_type": "refresh_token",
                },
                headers=AUTH0_SDK_HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.RequestException as err:
            raise AuthenticationError(f"Token refresh failed due to network error: {err}") from err

        if res.status_code in (400, 401, 403) and _oauth_error(res) == "invalid_grant":
            # Expired, revoked or already used (rotation): only a new login helps.
            raise InvalidCredentialsError("Refresh token rejected: " + res.text)
        if res.status_code != 200:
            raise AuthenticationError(
                f"Failed to refresh token ({res.status_code}): " + res.text
            )

        # Merge the new tokens; Auth0 only sends a refresh_token when it rotates it.
        self._store(_token_response(res), merge=True)
        return self._access_token()

    def exchange_code(self, code: str, verifier: str) -> dict:
        """Exchange the authorization code of a browser login for a token set.

        Raises CodeExpiredError if Auth0 rejects the code: it is only valid for a few
        minutes, only once, and only with the verifier of the same login.
        """
        try:
            res = self.post(
                url=self.TOKEN_URL,
                json={
                    "client_id": self.CLIENT_ID,
                    "code": code,
                    "code_verifier": verifier,
                    "grant_type": "authorization_code",
                    "redirect_uri": self.REDIRECT_URL,
                },
                headers=AUTH0_SDK_HEADERS,
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.RequestException as err:
            raise AuthenticationError(f"Login failed due to network error: {err}") from err

        if res.status_code in (400, 401, 403) and _oauth_error(res) == "invalid_grant":
            raise CodeExpiredError("Authorization code rejected: " + res.text)
        if res.status_code != 200:
            raise AuthenticationError(f"Failed to get token ({res.status_code}): " + res.text)

        token_set = _token_response(res)
        if not _non_empty_str(token_set.get("refresh_token")):
            # Without offline_access the login would end after the first access token.
            raise AuthenticationError("Token response contains no refresh token")
        self._store(token_set, merge=False)
        return dict(self.token_set or {})

    def _store(self, response: dict, *, merge: bool) -> None:
        """Keep a token response, with its absolute expiry, and report it."""
        previous = (self.token_set or {}).get("refresh_token")
        response = dict(response)
        # Only a non-empty string counts as a (rotated) refresh token; an omitted or
        # malformed one keeps the current token. If Auth0 did spend it, the next
        # refresh fails with invalid_grant and starts a reauth.
        refresh_token = response.pop("refresh_token", None)
        token_set = {**(self.token_set or {}), **response} if merge else response
        if _non_empty_str(refresh_token):
            token_set["refresh_token"] = refresh_token
        if previous and previous != token_set.get("refresh_token"):
            self._spent_refresh_tokens.add(previous)

        expires_at = _expires_at(response.get("expires_in"))
        if expires_at is not None:
            token_set["expires_at"] = expires_at
        else:
            token_set.pop("expires_at", None)  # fall back to the JWT's exp
        self.token_set = token_set

        if self.on_token_update is not None:
            try:
                self.on_token_update(dict(token_set), previous if merge else None)
            except Exception:
                _LOGGER.exception("Failed to store the refreshed token")

    def user_id(self) -> str | None:
        """Auth0 user id (`sub`) of the signed in account."""
        return self._user_id()

    def get_user(self):
        try:
            res = self.get(
                url="https://customer-identity.1komma5grad.com/api/v1/users/me",
                headers={
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + self.get_token(),
                },
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.RequestException as err:
            raise RequestError(f"Failed to get user due to network error: {err}") from err

        if res.status_code != 200:
            raise RequestError("Failed to get user: " + res.text)

        return res.json()


def _oauth_error(res) -> str | None:
    """The OAuth `error` code of an Auth0 error response, if there is one."""
    try:
        data = res.json()
    except ValueError:
        return None
    error = data.get("error") if isinstance(data, dict) else None
    return error if isinstance(error, str) else None


def _token_response(res) -> dict:
    """The JSON of a successful token response; it must contain an access token."""
    try:
        data = res.json()
    except ValueError as err:
        raise AuthenticationError("Token response is not JSON") from err
    if not isinstance(data, dict) or not _non_empty_str(data.get("access_token")):
        raise AuthenticationError("Token response contains no access token")
    return data


def _non_empty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


# Longer than any sensible access token; also keeps int() away from inf and nan.
_MAX_EXPIRES_IN = 365 * 24 * 3600


def _expires_at(expires_in: Any) -> int | None:
    """Absolute expiry for a sensible `expires_in`, else None (the JWT's exp is used)."""
    if isinstance(expires_in, bool) or not isinstance(expires_in, int | float):
        return None
    if not math.isfinite(expires_in) or not 0 < expires_in <= _MAX_EXPIRES_IN:
        return None
    return int(time.time() + expires_in)


def build_authorize_url(verifier: str, state: str, login_hint: str | None = None) -> str:
    """URL of the Auth0 login page, with the parameters in the order the app sends them.

    `verifier` is the PKCE code verifier that `exchange_code` needs later; only its
    challenge is part of the URL.
    """
    params: list[tuple[str, str]] = [
        ("state", state),
        ("response_type", "code"),
        ("redirect_uri", Client.REDIRECT_URL),
        ("client_id", Client.CLIENT_ID),
        ("code_challenge_method", "S256"),
    ]
    if login_hint:
        params.append(("login_hint", login_hint))
    params += [
        ("audience", Client.AUDIENCE),
        ("code_challenge", generate_code_challenge(verifier)),
        ("ui_locales", "de"),
        ("scope", Client.SCOPE),
        ("auth0Client", AUTH0_CLIENT),
    ]
    return f"{Client.AUTHORIZE_URL}?{urlencode(params)}"


_CODE_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~")
# Quotes (also typographic ones) and brackets around a pasted URL, and what ends the URL
# inside a browser message such as Chrome's "Failed to launch '<url>' because ...".
_QUOTES = "\"'`<>()[]\u201c\u201d\u201e\u2018\u2019\u00ab\u00bb"
_URL_END = re.compile(r"[\s" + re.escape(_QUOTES) + r"]")


def parse_callback(text: str) -> tuple[str, str | None]:
    """Code and state from what the user pasted after the browser login.

    Accepts the whole callback URL (also inside a browser message or a copied header
    line), only its query (`code=...&state=...`) or only the code. Returns
    `(code, state)`; state is None if only the code was pasted.
    Raises AuthorizationFailedError if Auth0 sent an error instead of a code and
    InvalidCallbackError if no code can be found.
    """
    text = (text or "").strip().strip(_QUOTES).strip()
    if not text:
        raise InvalidCallbackError("Nothing was pasted")

    if "?" in text:
        query = text.split("?", 1)[1]
    elif "=" in text:
        query = text
    elif all(c in _CODE_CHARS for c in text):
        return text, None
    else:
        raise InvalidCallbackError("The pasted text is not a callback URL")

    # The URL ends at the first blank or quote; drop the fragment as well.
    query = _URL_END.split(query, 1)[0].split("#", 1)[0]
    params = parse_qs(query)
    if error := params.get("error"):
        description = params.get("error_description")
        raise AuthorizationFailedError(
            error[0],
            description[0] if description else None,
            (params.get("state") or [None])[0],
        )
    code = (params.get("code") or [""])[0]
    if not code or not all(c in _CODE_CHARS for c in code):
        raise InvalidCallbackError("The pasted URL contains no authorization code")
    state = (params.get("state") or [None])[0]
    return code, state


def generate_code_verifier():
    verifier = secrets.token_urlsafe(32)
    return verifier


def generate_code_challenge(verifier):
    sha256_hash = hashlib.sha256(verifier.encode("utf-8")).digest()
    challenge = base64_url_encode(sha256_hash)
    return challenge
