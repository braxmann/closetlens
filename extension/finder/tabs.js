// Opens pages in a background tab and reads them there, like a person with a second tab would.
const sleep = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

/** Show url in the tab, or in a new background tab if tabId is null, wait until it is loaded and return the tab's id. */
async function openPage(tabId, url) {
  const events = [];
  let check = () => {};
  const listen = (id, change) => {
    if (!change.status) return;
    events.push([id, change.status]);
    check();
  };
  // Listening starts first, so no event can be missed. A new tab gets the address at once and never shows about:blank,
  // whose own "complete" could be mistaken for the page.
  chrome.tabs.onUpdated.addListener(listen);
  try {
    const { id } = tabId === null ? await chrome.tabs.create({ url, active: false }) : await chrome.tabs.update(tabId, { url });
    await new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error("Die Seite lädt zu lange.")), 30000);
      check = () => {
        const own = events.filter(([eventId]) => eventId === id).map(([, status]) => status);
        const loading = own.indexOf("loading");
        if (loading >= 0 && own.indexOf("complete", loading) >= 0) {
          clearTimeout(timer);
          resolve();
        }
      };
      check();
    });
    return id;
  } finally {
    chrome.tabs.onUpdated.removeListener(listen);
  }
}

/** What func reads from any page, in a tab of its own that is closed again. null if Chrome cannot read the page. */
export async function readOnce(url, func) {
  let tab = null;
  try {
    tab = await openPage(null, url);
    await sleep(1000); // many shops fill in the product a moment later
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: tab }, func });
    return result;
  } catch (error) {
    console.error(error);
    return null;
  } finally {
    if (tab !== null) await chrome.tabs.remove(tab).catch(() => {});
  }
}

let vintedTab = null; // one tab for the whole search, so it does not fill the window

/**
 * What func reads from a Vinted page, or null if there was nothing to read.
 * If Vinted asks whether a human is there, the tab is shown and askUser() has to wait for the user.
 */
export async function readVinted(url, func, { isStopped, askUser }) {
  const exists = vintedTab !== null && await chrome.tabs.get(vintedTab).catch(() => null);
  vintedTab = await openPage(exists ? vintedTab : null, url);
  // The page can fill in its content a little after loading.
  for (let attempt = 0; attempt < 8 && !isStopped(); attempt += 1) {
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: vintedTab }, func });
    if (result?.ready) return result;
    if (result?.blocked) {
      await chrome.tabs.update(vintedTab, { active: true });
      await askUser();
      attempt = 0;
    } else {
      await sleep(500);
    }
  }
  return null;
}
