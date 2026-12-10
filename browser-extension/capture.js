// Recognises the redirect of the 1KOMMA5° login to the app's callback address.
// Pure functions, no browser APIs, so they can be tested with `node --test`.

export const AUTH_ORIGIN = "https://auth.1komma5grad.com";
export const CALLBACK_SCHEME = "io.onecommafive.my.production.app:";
export const CALLBACK_HOST = "auth.1komma5grad.com";

// Auth0 accepts an authorization code for about 10 minutes.
export const CODE_LIFETIME_MS = 10 * 60 * 1000;

/**
 * Parses an address the login redirected to.
 *
 * Returns null unless it is the app's callback address
 * (io.onecommafive.my.production.app://auth.1komma5grad.com/.../callback) with a code or an
 * OAuth error. Otherwise returns {url, code, state, error, errorDescription}.
 */
export function parseCallback(url) {
  if (typeof url !== "string" || !url.toLowerCase().startsWith(`${CALLBACK_SCHEME}//`)) {
    return null;
  }
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }
  if (
    parsed.protocol !== CALLBACK_SCHEME ||
    parsed.host !== CALLBACK_HOST ||
    !parsed.pathname.endsWith("/callback")
  ) {
    return null;
  }
  const params = parsed.searchParams;
  const code = params.get("code");
  const error = params.get("error");
  if (!code && !error) {
    return null;
  }
  return {
    url,
    code,
    state: params.get("state"),
    error,
    errorDescription: params.get("error_description"),
  };
}

/** Whether a redirect comes from the 1KOMMA5° login itself (and not from any page). */
export function isFromLogin(requestUrl) {
  if (typeof requestUrl !== "string") {
    return false;
  }
  try {
    return new URL(requestUrl).origin === AUTH_ORIGIN;
  } catch {
    return false;
  }
}

/** The Location header of a list of webRequest response headers, or null. */
export function locationHeader(responseHeaders) {
  for (const header of responseHeaders ?? []) {
    if (header?.name?.toLowerCase() === "location" && typeof header.value === "string") {
      return header.value;
    }
  }
  return null;
}

/** Milliseconds the captured code is still valid for (0 when expired). */
export function remainingMs(capturedAt, now) {
  return Math.max(0, capturedAt + CODE_LIFETIME_MS - now);
}

/**
 * The state of a login that starts with this request, or undefined if it does not start one.
 *
 * Returns null for a login without a state parameter. Only the /authorize page of the login
 * starts one; /authorize/resume and other pages continue it.
 */
export function loginStart(requestUrl) {
  let parsed;
  try {
    parsed = new URL(requestUrl);
  } catch {
    return undefined;
  }
  if (parsed.origin !== AUTH_ORIGIN || parsed.pathname !== "/authorize") {
    return undefined;
  }
  return parsed.searchParams.get("state");
}

/**
 * Whether a callback belongs to an older login than the one started last.
 *
 * Pasting it would fail in Home Assistant, which only accepts the state of the latest link.
 * Without a known state on either side the callback is kept: rejecting it would hide a
 * valid login.
 */
export function isSuperseded(callbackState, activeState) {
  return Boolean(callbackState && activeState && callbackState !== activeState);
}
