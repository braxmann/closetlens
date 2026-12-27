// Test cases: what a real page says about its size and what this extension makes of it. Only stored on request.
// Neither title nor description nor seller are kept, because they can contain something personal.
import { parseMeasures } from "./sizing.js";

export async function loadCases() {
  return (await chrome.storage.local.get({ cases: [] })).cases;
}

export async function addCase(page, item, { verdict, basis }) {
  const entry = {
    raw: page.size, read: item.size, breadcrumbs: page.breadcrumbs, brand: page.brand,
    group: item.group, department: item.department, measures: parseMeasures(page.description), verdict, basis,
  };
  await chrome.storage.local.set({ cases: [...(await loadCases()), entry] });
}

/** Offer all cases as a file. */
export async function saveCases() {
  const url = URL.createObjectURL(new Blob([JSON.stringify(await loadCases(), null, 2)], { type: "application/json" }));
  Object.assign(document.createElement("a"), { href: url, download: "closetlens-testfaelle.json" }).click();
}
