// Catches the redirect of the 1KOMMA5° login to the app's callback address, which the
// browser cannot open, and shows it on the extension's page so that it can be pasted
// into Home Assistant.
//
// Privacy: the extension only observes requests to auth.1komma5grad.com, sends nothing
// anywhere and keeps the address in session storage (memory only, gone when the browser
// closes). The code in it is useless without the PKCE verifier that only Home Assistant has.

import { isFromLogin, isSuperseded, locationHeader, loginStart, parseCallback } from "./capture.js";

const FILTER = { urls: ["https://auth.1komma5grad.com/*"] };

// The same redirect is reported by two listeners; handle it once. A URL counts as handled
// only after the helper page was opened for it, so a failed attempt can be repeated.
let handledUrl = null;
let pendingUrl = null;

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Replace the dead end in the login tab with the page that shows the address. Moving a tab
// fails while the user drags it, so try a few times and open a new tab as the last resort.
async function openPage(tabId) {
  const page = chrome.runtime.getURL("page.html");
  if (tabId >= 0) {
    for (const delay of [0, 500, 2000]) {
      await sleep(delay);
      try {
        await chrome.tabs.update(tabId, { url: page });
        return;
      } catch (err) {
        console.warn("could not switch the login tab", err);
      }
    }
  }
  await chrome.tabs.create({ url: page });
}

async function capture(details, redirectUrl) {
  if (!isFromLogin(details.url)) {
    return;
  }
  const callback = parseCallback(redirectUrl);
  if (callback === null || callback.url === handledUrl || callback.url === pendingUrl) {
    return;
  }
  pendingUrl = callback.url;
  try {
    // The state is kept in session storage because the service worker can be stopped
    // between the start of the login and its end.
    const { activeState } = await chrome.storage.session.get("activeState");
    if (isSuperseded(callback.state, activeState)) {
      console.info("ignored the callback of an older login");
      return;
    }
    await chrome.storage.session.set({
      callback: { ...callback, capturedAt: Date.now() },
    });
    await chrome.action.setBadgeBackgroundColor({ color: callback.error ? "#c62828" : "#2e7d32" });
    await chrome.action.setBadgeText({ text: callback.error ? "!" : "1" });
    await openPage(details.tabId);
    handledUrl = callback.url;
  } finally {
    pendingUrl = null;
  }
}

chrome.webRequest.onBeforeRedirect.addListener((details) => {
  capture(details, details.redirectUrl).catch((err) => console.error("capture failed", err));
}, FILTER);

// Fallback: some Chrome versions do not report redirects to unknown schemes as such.
chrome.webRequest.onHeadersReceived.addListener(
  (details) => {
    if (details.statusCode < 300 || details.statusCode >= 400) {
      return;
    }
    const location = locationHeader(details.responseHeaders);
    if (location) {
      capture(details, location).catch((err) => console.error("capture failed", err));
    }
  },
  FILTER,
  ["responseHeaders"],
);

// A new login starts: forget the previous address so an old one is not pasted by mistake,
// and remember its state to ignore late callbacks of older logins.
chrome.webRequest.onBeforeRequest.addListener(
  (details) => {
    if (details.type !== "main_frame") {
      return;
    }
    const state = loginStart(details.url);
    if (state === undefined) {
      return;
    }
    handledUrl = null;
    chrome.storage.session.remove("callback").catch(() => {});
    chrome.storage.session.set({ activeState: state }).catch(() => {});
    chrome.action.setBadgeText({ text: "" }).catch(() => {});
  },
  FILTER,
);
