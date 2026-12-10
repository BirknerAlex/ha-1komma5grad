# 1KOMMA5° login helper for Home Assistant (Chrome)

A small Chrome extension that makes the browser login of the
[1KOMMA5GRAD integration](../README.md#configuration) easier: no developer tools needed.

After the 1KOMMA5° login, the browser is redirected to the address of the 1KOMMA5° app
(`io.onecommafive.my.production.app://...`), which it cannot open, so nothing seems to happen.
The extension catches that redirect, opens a page that shows the address, and copies it to the
clipboard. Paste it into the Home Assistant dialog.

It works in Chrome, Edge, Brave and other Chromium based browsers (version 116 or newer).

## Install

Install it from the [Chrome Web Store](https://chromewebstore.google.com/detail/bkgjchegebmlicaaneojbcbjbobalafg).
Edge can install it from there too after you allow extensions from other stores.

To run the code from this folder instead (for development):

1. Open `chrome://extensions` (Edge: `edge://extensions`).
2. Enable **Developer mode** (top right).
3. Click **Load unpacked** and select the `browser-extension` folder.

Optional: pin the extension (puzzle icon in the toolbar) to see its status badge.

## Use

1. In Home Assistant, add the 1KOMMA5GRAD integration (or open its re-authentication) and click
   the link to the 1KOMMA5° login page.
2. Sign in with your 1KOMMA5° account.
3. The login tab turns into the helper page, which shows the address and copies it. Check that it
   says **Copied to the clipboard**; otherwise click **Copy address** (if that fails too, the address
   is selected, press Ctrl+C or Cmd+C). Paste it into the Home Assistant dialog within about
   10 minutes.

If 1KOMMA5° reports an error instead (for example because the login was cancelled), the page shows
it; open the link from Home Assistant again. Opening a new login forgets the previous address.

## Privacy

The full policy is in [PRIVACY.md](PRIVACY.md) (also published as a
[gist](https://gist.github.com/BirknerAlex/17c0bab40f5d571f1fc7594babc8ed4d) for the store listing).

- Permissions: `webRequest` and `storage`, and access to `https://auth.1komma5grad.com/*` only.
  The extension cannot see any other site.
- It only reads the redirect at the end of the login. It never sees your password, sends nothing
  anywhere and has no analytics.
- The address is kept in `chrome.storage.session`: in memory only, gone when the browser closes,
  or earlier with **Forget this address**.
- The code in the address works only once, for about 10 minutes, and only together with a secret
  (PKCE verifier) that only your Home Assistant has.

## Development

```bash
node --test browser-extension/test/*.test.mjs   # unit tests of capture.js, also run in CI
```

- `capture.js`: recognises the callback address (pure functions, tested).
- `background.js`: service worker; listens to redirects of `auth.1komma5grad.com`
  (`onBeforeRedirect`, with the `Location` header of 3xx responses as a fallback), stores the
  address and switches the login tab to `page.html`.
- `page.html` / `page.js`: the page in the tab and in the toolbar popup.
- `_locales/en`, `_locales/de`: texts.

To check it against the real login without signing in, open the login link with `&prompt=none`
appended: Auth0 then redirects at once with `error=login_required`, and the helper page has to show it.
