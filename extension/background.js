// Service worker: Chrome starts it for an event and stops it again, so it must not keep anything in variables.
import { describeProbability, fakeProbability, parseLabel, parsePrice } from "./finder/ranking.js";
import { readItem } from "./finder/pages.js";
import { syncOverlay } from "./overlay-setup.js";
import { readPage } from "./page.js";
import { loadBody, loadPieces } from "./profile.js";
import { assess, completeSize, detectDepartment, detectGroup, parseMeasures } from "./sizing.js";

const page = (path) => chrome.tabs.create({ url: chrome.runtime.getURL(path) });

chrome.runtime.onInstalled.addListener(async ({ reason }) => {
  await syncOverlay();
  if (reason === "install") await page("profile.html");
});
chrome.runtime.onStartup.addListener(syncOverlay);

async function run(tabId, func) {
  const [{ result }] = await chrome.scripting.executeScript({ target: { tabId }, func });
  return result;
}

function describeItem(info) {
  const base = { brand: info.brand, group: detectGroup(info.breadcrumbs, info.title), department: detectDepartment(info.breadcrumbs, info.title) };
  return { ...base, size: completeSize({ ...base, size: info.size }, info.title, info.description), measures: parseMeasures(info.description) };
}

/** What the box on an item page shows. */
async function judgeItem(tabId) {
  const [info, details, pieces, body] = [await run(tabId, readPage), await run(tabId, readItem), await loadPieces(), await loadBody()];
  if (!info.size && !details.ready) return null; // still loading, or no item
  const item = describeItem(info);
  const fake = fakeProbability({ title: info.title, price: parsePrice(info.price), condition: "", details }, null);
  return {
    hasProfile: pieces.length > 0 || Boolean(body), fit: assess(item, pieces, body),
    title: info.title,
    fake: { text: describeProbability(fake.probability), reasons: fake.reasons },
    wanted: { title: info.title, image: info.image, brand: info.brand, group: item.group, department: item.department },
  };
}

/** Short verdicts for the offers of a search page, by id. Offers without a clear answer are left out. */
async function judgeListings(listings, context) {
  const [pieces, body] = [await loadPieces(), await loadBody()];
  const verdicts = {};
  for (const { id, label } of listings) {
    const offer = parseLabel(label);
    const base = {
      brand: offer.brand, group: detectGroup([context], offer.title),
      department: detectDepartment([], offer.title) || detectDepartment([context], ""),
    };
    const size = completeSize({ ...base, size: offer.size }, offer.title, "");
    const { verdict, assumed } = assess({ ...base, size, measures: {} }, pieces, body);
    if (verdict !== "unknown") verdicts[id] = { verdict, assumed };
  }
  return verdicts;
}

const handlers = {
  item: (message, sender) => judgeItem(sender.tab.id),
  listings: ({ listings, context }) => judgeListings(listings, context),
  find: async ({ wanted }) => {
    await chrome.storage.session.set({ wanted });
    await page("finder/finder.html");
  },
  profile: () => page("profile.html"),
};

chrome.runtime.onMessage.addListener((message, sender, answer) => {
  const handler = Object.hasOwn(handlers, message.kind) ? handlers[message.kind] : null;
  if (!handler || sender.id !== chrome.runtime.id) return false;
  Promise.resolve(handler(message, sender)).then((result) => answer(result ?? null), (error) => {
    console.error(error);
    answer(null);
  });
  return true; // the answer comes later
});
