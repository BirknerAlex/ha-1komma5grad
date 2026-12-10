import { remainingMs } from "./capture.js";

const $ = (id) => document.getElementById(id);
const t = (key, ...subs) => chrome.i18n.getMessage(key, subs) || key;

// The language of the messages Chrome picked, for screen readers.
document.documentElement.lang = t("lang");

for (const element of document.querySelectorAll("[data-i18n]")) {
  element.textContent = t(element.dataset.i18n);
}

let timer = null;

function show(section) {
  for (const id of ["waiting", "captured", "expired", "failed"]) {
    $(id).hidden = id !== section;
  }
  $("clear").hidden = section === "waiting";
}

async function copy(url, quiet) {
  try {
    await navigator.clipboard.writeText(url);
    $("copy-status").textContent = t("copied");
    return true;
  } catch {
    // Copying without a click only works while the page has the focus.
    if (!quiet) {
      $("callback-url").select();
      $("copy-status").textContent = t("copyFailed");
    }
    return false;
  }
}

function render(callback) {
  clearInterval(timer);
  if (!callback) {
    show("waiting");
    return;
  }
  if (callback.error) {
    $("error-text").textContent = callback.errorDescription
      ? `${callback.error}: ${callback.errorDescription}`
      : callback.error;
    show("failed");
    return;
  }

  // Clear the status of a previous address; it is set again once this one is copied.
  $("copy-status").textContent = "";
  $("callback-url").value = callback.url;

  const update = () => {
    const left = remainingMs(callback.capturedAt, Date.now());
    if (left === 0) {
      clearInterval(timer);
      show("expired");
      return false;
    }
    const minutes = Math.floor(left / 60000);
    const seconds = String(Math.floor((left % 60000) / 1000)).padStart(2, "0");
    $("remaining").textContent = t("remaining", `${minutes}:${seconds}`);
    return true;
  };
  // An expired address is not copied: it would only replace the clipboard with a dead code.
  if (!update()) {
    return;
  }
  show("captured");
  timer = setInterval(update, 1000);
  copy(callback.url, true);
}

$("copy").addEventListener("click", async () => {
  const { callback } = await chrome.storage.session.get("callback");
  if (callback?.url && remainingMs(callback.capturedAt, Date.now()) > 0) {
    await copy(callback.url, false);
  }
});

$("callback-url").addEventListener("focus", (event) => event.target.select());

$("clear").addEventListener("click", async () => {
  await chrome.storage.session.remove("callback");
  await chrome.action.setBadgeText({ text: "" });
});

chrome.storage.session.onChanged.addListener((changes) => {
  if ("callback" in changes) {
    render(changes.callback.newValue);
  }
});

const { callback } = await chrome.storage.session.get("callback");
render(callback);
