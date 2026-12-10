import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CODE_LIFETIME_MS,
  isFromLogin,
  isSuperseded,
  locationHeader,
  loginStart,
  parseCallback,
  remainingMs,
} from "../capture.js";

const BASE =
  "io.onecommafive.my.production.app://auth.1komma5grad.com/ios/io.onecommafive.my.production.app/callback";

test("recognises the callback with code and state", () => {
  const url = `${BASE}?code=abc_DEF-1.x~y&state=the-state`;
  assert.deepEqual(parseCallback(url), {
    url,
    code: "abc_DEF-1.x~y",
    state: "the-state",
    error: null,
    errorDescription: null,
  });
});

test("recognises the Android callback path too", () => {
  const url =
    "io.onecommafive.my.production.app://auth.1komma5grad.com/android/io.onecommafive.my.production.app/callback?code=c";
  assert.equal(parseCallback(url)?.code, "c");
});

test("reports an OAuth error instead of a code", () => {
  const result = parseCallback(
    `${BASE}?error=login_required&error_description=Login%20required&state=s`,
  );
  assert.equal(result?.code, null);
  assert.equal(result?.error, "login_required");
  assert.equal(result?.errorDescription, "Login required");
});

for (const url of [
  undefined,
  "",
  "https://auth.1komma5grad.com/u/login?state=abc",
  `${BASE}`,
  `${BASE}?state=only`,
  "io.onecommafive.my.production.app://evil.example.com/ios/x/callback?code=c",
  "io.onecommafive.my.production.app://auth.1komma5grad.com/ios/x/other?code=c",
  "other.app://auth.1komma5grad.com/ios/x/callback?code=c",
  "javascript:alert(1)//io.onecommafive.my.production.app://",
]) {
  test(`ignores ${JSON.stringify(url)}`, () => {
    assert.equal(parseCallback(url), null);
  });
}

test("only redirects of the login itself count", () => {
  assert.equal(isFromLogin("https://auth.1komma5grad.com/authorize/resume?state=x"), true);
  assert.equal(isFromLogin("https://auth.1komma5grad.com.evil.example/authorize"), false);
  assert.equal(isFromLogin("http://auth.1komma5grad.com/authorize"), false);
  assert.equal(isFromLogin("not a url"), false);
  assert.equal(isFromLogin(undefined), false);
});

test("finds the Location header case-insensitively", () => {
  assert.equal(
    locationHeader([
      { name: "content-type", value: "text/html" },
      { name: "Location", value: `${BASE}?code=c` },
    ]),
    `${BASE}?code=c`,
  );
  assert.equal(locationHeader([{ name: "content-type", value: "x" }]), null);
  assert.equal(locationHeader(undefined), null);
  assert.equal(locationHeader([{ name: "location" }]), null);
});

test("the code is valid for ten minutes", () => {
  assert.equal(remainingMs(1000, 1000), CODE_LIFETIME_MS);
  assert.equal(remainingMs(1000, 1000 + CODE_LIFETIME_MS - 1), 1);
  assert.equal(remainingMs(1000, 1000 + CODE_LIFETIME_MS), 0);
  assert.equal(remainingMs(1000, 1000 + 2 * CODE_LIFETIME_MS), 0);
});

test("a login starts on /authorize and is identified by its state", () => {
  assert.equal(loginStart("https://auth.1komma5grad.com/authorize?client_id=x&state=s1"), "s1");
  assert.equal(loginStart("https://auth.1komma5grad.com/authorize?client_id=x"), null);
});

test("other pages of the login do not start a new one", () => {
  for (const url of [
    "https://auth.1komma5grad.com/authorize/resume?state=s2",
    "https://auth.1komma5grad.com/u/login?state=s2",
    "https://example.com/authorize?state=s2",
    "not a url",
    undefined,
  ]) {
    assert.equal(loginStart(url), undefined, String(url));
  }
});

test("a callback of an older login is superseded", () => {
  assert.equal(isSuperseded("old", "new"), true);
  assert.equal(isSuperseded("new", "new"), false);
});

test("a callback is kept when a state is unknown", () => {
  assert.equal(isSuperseded(null, "new"), false);
  assert.equal(isSuperseded("old", null), false);
  assert.equal(isSuperseded("old", undefined), false);
});
