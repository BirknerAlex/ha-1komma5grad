# Privacy policy: 1KOMMA5° login helper for Home Assistant

This policy covers the Chrome extension "1KOMMA5° login helper for Home Assistant" from the
[ha-1komma5grad](https://github.com/BirknerAlex/ha-1komma5grad) project. It is not made by or
affiliated with 1KOMMA5° GmbH.

## What the extension does

When you sign in to your 1KOMMA5° account to set up the Home Assistant integration, the login
ends with a redirect to an address of the 1KOMMA5° app that the browser cannot open. The extension
catches this one address and shows it so that you can paste it into Home Assistant.

## Data it handles

- **The callback address at the end of the login** on `auth.1komma5grad.com`. It contains a
  one-time authorization code (valid for about 10 minutes, usable only together with a secret that
  only your Home Assistant has) and a state value, or an error message if the login failed.
- **The state value of the login you started last**, taken from the login link. It is a random
  value without personal data; the extension uses it to ignore the callback of an older login,
  which Home Assistant would reject.
- Nothing else. The extension can only see requests to `https://auth.1komma5grad.com/*`. It does
  not read your password, the content of any page, your browsing history or any other site.

## How it is stored

The address and the state value are kept in `chrome.storage.session`, which lives in memory
only. They are deleted when the browser closes. The address is also deleted when you click
**Forget this address** or start a new login.
Nothing is written to disk by the extension.

## Sharing

The extension sends no data anywhere: it has no server, no analytics, no tracking and no
advertising.

When the extension shows the address, it also copies it to the clipboard, so that you can paste
it into Home Assistant (which then exchanges it with 1KOMMA5° directly). It does not copy an
expired address, and it does not read the clipboard.

No data is sold or transferred to third parties, used for purposes unrelated to the extension's
single purpose, or used to determine creditworthiness or for lending.

## Permissions

- `webRequest` with access to `https://auth.1komma5grad.com/*`: to see the redirect at the end
  of the login.
- `storage`: to keep the address in session storage until you paste it.

## Changes and contact

Changes to this policy are published in this file; its history is visible on GitHub.
Questions: open an issue at <https://github.com/BirknerAlex/ha-1komma5grad/issues>.

Last updated: 2026-12-10
