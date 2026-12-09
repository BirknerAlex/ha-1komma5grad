"""Manual API access for development, with the browser login of the integration.

    python tools/1komma5.py login     # print the login link, paste the callback URL
    python tools/1komma5.py prices    # print the prices of all systems (default)
    python tools/1komma5.py rotation  # refresh a few times, report refresh token rotation

The token set is kept in `.token` (git ignored) and written back after every refresh,
because Auth0 may rotate the refresh token. Never commit that file.
"""

import datetime
import json
import os
import secrets
import sys
import tempfile
import time
from pathlib import Path

sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from custom_components.einskomma5grad.api.client import (
    Client,
    build_authorize_url,
    generate_code_verifier,
    parse_callback,
)
from custom_components.einskomma5grad.api.systems import Systems

TOKEN_FILE = Path(__file__).resolve().parent.parent / ".token"


def _save(token_set: dict, _previous: str | None = None) -> None:
    """Replace .token atomically, readable only by the owner from the start.

    A half written file would lose a rotated refresh token whose predecessor is spent.
    """
    fd, tmp = tempfile.mkstemp(dir=TOKEN_FILE.parent, prefix=".token.")  # mode 0600
    with os.fdopen(fd, "w") as f:
        json.dump(token_set, f, indent=2)
    os.replace(tmp, TOKEN_FILE)


def _client() -> Client:
    if not TOKEN_FILE.exists():
        sys.exit("No .token yet, run `python tools/1komma5.py login` first")
    return Client(token_set=json.loads(TOKEN_FILE.read_text()), on_token_update=_save)


def login() -> None:
    verifier = generate_code_verifier()
    state = secrets.token_urlsafe(32)
    print("Open this link in a desktop browser, with the developer tools open on the")
    print("Network tab and 'Preserve log' enabled, and sign in:\n")
    print(build_authorize_url(verifier, state, os.getenv("LOGIN_HINT")))
    print("\nThen paste the `location` of the last 302 (io.onecommafive...://...?code=...):")
    code, returned_state = parse_callback(input("> "))
    if returned_state is not None and returned_state != state:
        sys.exit("The state does not match, this callback belongs to another login")
    client = Client()
    token_set = client.exchange_code(code, verifier)
    try:
        _save(token_set)
    except OSError as err:
        sys.exit(f"Signed in, but could not write {TOKEN_FILE}: {err}")
    print(f"Signed in as {client.user_id()}, access token valid for {token_set.get('expires_in')} s")


def prices() -> None:
    for system in Systems(_client()).get_systems():
        now = datetime.datetime.now(datetime.UTC)
        print(system.get_prices(now, now + datetime.timedelta(days=1)))


def rotation(rounds: int = 3) -> None:
    """Refresh a few times and report whether Auth0 hands out a new refresh token."""
    client = _client()
    for i in range(rounds):
        before = (client.token_set or {}).get("refresh_token")
        client.refresh_token()
        after = (client.token_set or {}).get("refresh_token")
        print(
            f"refresh {i + 1}: refresh token {'rotated' if after != before else 'unchanged'}, "
            f"access token expires in {(client.token_set or {}).get('expires_in')} s"
        )
        time.sleep(1)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "prices"
    {"login": login, "prices": prices, "rotation": rotation}[command]()
