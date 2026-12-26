// Turns the hints on Vinted's own pages on and off.
const PAGES = "https://www.vinted.de/*";
/** What the hints and the search need: the pages and the server with the pictures. */
export const VINTED = [PAGES, "https://images1.vinted.net/*"];

export async function overlayActive() {
  return (await chrome.scripting.getRegisteredContentScripts({ ids: ["overlay"] })).length > 0;
}

/** Has to be called directly from a click, because Chrome asks the user for permission. */
export async function enableOverlay() {
  if (!(await chrome.permissions.request({ origins: VINTED }))) return false;
  await chrome.storage.local.set({ overlay: true });
  await syncOverlay();
  return true;
}

export async function disableOverlay() {
  await chrome.storage.local.set({ overlay: false });
  await syncOverlay();
}

/** Bring Chrome in line with the setting. An update of the extension forgets registered scripts. */
export async function syncOverlay() {
  const { overlay } = await chrome.storage.local.get({ overlay: false });
  const wanted = overlay && await chrome.permissions.contains({ origins: [PAGES] });
  const active = await overlayActive();
  if (wanted && !active) {
    await chrome.scripting.registerContentScripts([{ id: "overlay", matches: [PAGES], js: ["overlay.js"], runAt: "document_idle" }]);
  } else if (!wanted && active) {
    await chrome.scripting.unregisterContentScripts({ ids: ["overlay"] });
  }
}
