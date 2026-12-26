// The finder page: takes a photo or a link, searches Vinted in rounds and shows a ranking.
import { assess, completeSize, DEPARTMENTS, detectDepartment, detectGroup, GROUPS, parseMeasures } from "../sizing.js";
import { readPage } from "../page.js";
import { fillSelect, loadPieces } from "../profile.js";
import { readItem, readListings } from "./pages.js";
import { describeProbability, matchScore, nextSearch, parseLabel, rank } from "./ranking.js";

const VINTED = ["https://www.vinted.de/*", "https://images1.vinted.net/*"];
// One click opens at most ROUNDS + CHECKS Vinted pages, one after the other.
const ROUNDS = 3;
const CHECKS = 5;
const PAUSE = 3000;
const PICTURES_PER_ROUND = 40;

// Zero-shot answer -> German search word and garment group.
const CATEGORIES = {
  "t-shirt": ["t-shirt", "tops"], shirt: ["hemd", "tops"], sweater: ["pullover", "tops"], jacket: ["jacke", "jackets"],
  pants: ["hose", "bottoms"], shorts: ["shorts", "bottoms"], skirt: ["rock", "bottoms"], dress: ["kleid", "dresses"], shoes: ["schuhe", "shoes"],
};
const COLORS = {
  black: "schwarz", white: "weiß", gray: "grau", beige: "beige", brown: "braun", blue: "blau", green: "grün",
  red: "rot", yellow: "gelb", pink: "rosa", purple: "lila",
};
const PATTERNS = { striped: "gestreift", checked: "kariert", dotted: "gepunktet", graphic: "print" };
const SIZES = {
  fits: "passt wahrscheinlich", small: "eher zu klein", large: "eher zu groß", tooSmall: "zu klein", tooLarge: "zu groß", unknown: "unklar",
};

const $ = (selector) => document.querySelector(selector);
const form = $("#search");
const say = (text) => { $("#status").textContent = text; };
const sleep = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

let vision = null; // the module, once the model is loaded
let photoVector = null;
let pieces = [];
let pool = new Map(); // id -> item, from all rounds
let used = [];
let upcoming = null; // the next search, if there is one
let running = false;
let stopped = false;
let vintedTab = null;

const wanted = () => ({ text: form.text.value.trim(), brand: form.brand.value.trim() });

// --- What am I looking for? -------------------------------------------------------------------------------------

async function useVision() {
  if (vision) return true;
  try {
    const module = await import("./vision.js");
    say("Bilderkennung wird geladen …");
    await module.loadModel((share) => say(`Bilderkennung wird einmalig geladen (95 MB): ${Math.round(share * 100)} %`));
    vision = module;
    return true;
  } catch (error) {
    console.error(error);
    say("Die Bilderkennung lässt sich nicht laden. Ich vergleiche nur Wörter, Marke und Preis.");
    return false;
  }
}

function reset() {
  pool = new Map();
  used = [];
  upcoming = null;
  $("#rounds").replaceChildren();
  $("#start").textContent = "Suchen";
  render();
}

async function usePhoto(blob, fillWords) {
  $("#preview").src = URL.createObjectURL(blob);
  $("#preview").hidden = false;
  $("#drop-text").hidden = true;
  photoVector = null;
  if (!(await useVision())) return;
  say("Foto wird angesehen …");
  try {
    photoVector = await vision.embed(blob);
  } catch (error) {
    console.error(error);
    say("Dieses Bild kann ich nicht öffnen. Nimm ein JPEG oder PNG.");
    return;
  }
  if (fillWords) {
    const seen = vision.recognize(photoVector);
    const [word, group] = CATEGORIES[seen.category];
    form.text.value = [PATTERNS[seen.pattern], word, COLORS[seen.main_color]].filter(Boolean).join(" ");
    form.group.value = group;
    say("So würde ich suchen. Korrigiere, was nicht stimmt, und trag die Marke ein, wenn du sie kennst.");
  } else {
    say("Bereit. Prüfe die Suchwörter und starte.");
  }
}

async function useImageAddress(address) {
  $("#allow-image").hidden = true;
  if (!address) {
    say("Auf der Seite war kein Produktbild. Zieh ein Foto dazu, dann wird die Suche genauer.");
    return;
  }
  try {
    const response = await fetch(address);
    if (!response.ok) throw new Error(`Status ${response.status}`);
    await usePhoto(await response.blob(), false);
  } catch {
    // Many shops keep images on another domain, which needs its own permission, and that needs a click.
    say("Für das Produktbild brauche ich deine Erlaubnis. Ohne geht es auch, aber ungenauer.");
    $("#allow-image").hidden = false;
    $("#allow-image").onclick = async () => {
      if (await chrome.permissions.request({ origins: [`${new URL(address).origin}/*`] })) await useImageAddress(address);
    };
  }
}

async function useProduct({ title, brand, image, group, department }) {
  reset();
  form.text.value = title;
  form.brand.value = brand;
  form.group.value = group;
  form.department.value = department;
  await useImageAddress(image);
}

async function readLink(address) {
  const { origin } = new URL(address);
  if (!(await chrome.permissions.request({ origins: [`${origin}/*`] }))) {
    say("Ohne Erlaubnis kann ich den Link nicht lesen. Du kannst die Seite öffnen und dort auf die Erweiterung klicken.");
    return;
  }
  say("Seite wird gelesen …");
  const tab = await chrome.tabs.create({ url: "about:blank", active: false });
  try {
    await navigate(tab.id, address);
    await sleep(1000); // many shops fill in the product a moment later
    const [{ result: page }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readPage });
    await useProduct({ ...page, group: detectGroup(page.breadcrumbs, page.title), department: detectDepartment(page.breadcrumbs, page.title) });
  } catch (error) {
    console.error(error);
    say("Den Link konnte ich nicht lesen. Öffne die Seite selbst und klicke dort auf die Erweiterung.");
  } finally {
    await chrome.tabs.remove(tab.id);
  }
}

// --- Reading Vinted ---------------------------------------------------------------------------------------------

async function navigate(tabId, url) {
  const loaded = new Promise((resolve, reject) => {
    const timer = setTimeout(() => finish(new Error("Die Seite lädt zu lange.")), 30000);
    function finish(error) {
      clearTimeout(timer);
      chrome.tabs.onUpdated.removeListener(listen);
      if (error) reject(error); else resolve();
    }
    function listen(id, change, tab) {
      if (id === tabId && change.status === "complete" && tab.url !== "about:blank") finish();
    }
    chrome.tabs.onUpdated.addListener(listen);
  });
  await chrome.tabs.update(tabId, { url });
  await loaded;
}

/** Vinted asks whether a human is there. Show the page, let the user answer and wait for the "Weiter" button. */
async function waitForUser() {
  await chrome.tabs.update(vintedTab, { active: true });
  say("Vinted möchte wissen, ob du ein Mensch bist. Beantworte das im Vinted-Tab und klicke dann hier auf „Weiter“.");
  $("#continue").hidden = false;
  await new Promise((resolve) => {
    $("#continue").onclick = resolve;
    $("#stop").addEventListener("click", resolve, { once: true });
  });
  $("#continue").hidden = true;
}

async function readVinted(url, func) {
  const exists = vintedTab !== null && await chrome.tabs.get(vintedTab).catch(() => null);
  if (!exists) vintedTab = (await chrome.tabs.create({ url: "about:blank", active: false })).id;
  await navigate(vintedTab, url);
  let result;
  // The page can fill in its content a little after loading.
  for (let attempt = 0; attempt < 8 && !stopped; attempt += 1) {
    [{ result }] = await chrome.scripting.executeScript({ target: { tabId: vintedTab }, func });
    if (result.ready) return result;
    if (result.blocked) {
      await waitForUser();
      attempt = 0;
    } else {
      await sleep(500);
    }
  }
  return result;
}

async function comparePictures(items) {
  if (!photoVector) return;
  const look = wanted();
  const chosen = items.sort((a, b) => matchScore(b, look) - matchScore(a, look)).slice(0, PICTURES_PER_ROUND);
  for (const [index, item] of chosen.entries()) {
    if (stopped) return;
    say(`Bilder werden verglichen: ${index + 1} von ${chosen.length}`);
    try {
      const blob = await (await fetch(item.image)).blob();
      item.preview = URL.createObjectURL(blob);
      item.similarity = vision.similarity(photoVector, await vision.embed(blob));
    } catch (error) {
      console.error(error); // one broken picture must not end the round
    }
  }
}

async function searchRound({ query, reason }) {
  say(`Suche nach „${query}“ …`);
  const address = new URL("https://www.vinted.de/catalog");
  address.searchParams.set("search_text", query);
  if (form.maxPrice.value) address.searchParams.set("price_to", form.maxPrice.value);
  used.push(query);
  const page = await readVinted(address.href, readListings);
  const fresh = (page?.listings ?? []).filter((listing) => !pool.has(listing.id))
    .map(({ label, ...listing }) => ({ ...listing, ...parseLabel(label) }))
    .filter((item) => !form.maxPrice.value || item.price === null || item.price <= Number(form.maxPrice.value));
  await comparePictures(fresh);
  for (const item of fresh) pool.set(item.id, item);
  const row = document.createElement("li");
  row.textContent = `„${query}“: ${fresh.length} neue Teile. ${reason}`;
  $("#rounds").append(row);
}

async function checkItem(item) {
  say(`Anzeige wird geprüft: ${item.title}`);
  const details = await readVinted(item.url, readItem);
  // Marked as checked even if nothing was readable, otherwise checkBest would try it again.
  pool.get(item.id).details = details ?? { description: "", rating: null, reviews: null, photos: null };
  render();
}

/** One item that the user wants to know more about. */
async function checkOne(item) {
  if (running) return;
  running = true;
  stopped = false;
  $("#stop").hidden = false;
  try {
    await checkItem(item);
    say("Anzeige geprüft.");
  } catch (error) {
    console.error(error);
    say(`Abgebrochen: ${error.message}`);
  } finally {
    running = false;
    $("#stop").hidden = true;
  }
}

async function checkBest() {
  const sort = document.querySelector("[name=sort]:checked").value;
  for (let count = 0; count < CHECKS && !stopped; count += 1) {
    // Ranked again each time, because a check can push an item down and bring up another one.
    const item = visible(rank([...pool.values()], wanted(), sort)).slice(0, CHECKS).find(({ details }) => !details);
    if (!item) return;
    await sleep(PAUSE);
    if (stopped) return;
    await checkItem(item);
  }
}

async function search() {
  // Has to come first: Chrome only asks for permissions directly after a click.
  if (!(await chrome.permissions.request({ origins: VINTED }))) {
    say("Ohne Zugriff auf vinted.de kann ich nicht suchen.");
    return;
  }
  running = true;
  stopped = false;
  $("#start").disabled = true;
  $("#stop").hidden = false;
  try {
    const first = upcoming ?? { query: [wanted().brand, form.text.value.trim()].filter(Boolean).join(" "), reason: "Deine Angaben." };
    let next = first;
    for (let round = 0; round < ROUNDS && next && !stopped; round += 1) {
      if (round) await sleep(PAUSE);
      if (stopped) break;
      if (next.brand && !form.brand.value) form.brand.value = next.brand;
      await searchRound(next);
      render();
      next = nextSearch([...pool.values()], wanted(), used);
    }
    upcoming = next;
    await checkBest();
    const more = upcoming ? ` Weiter ginge es mit „${upcoming.query}“.` : " Mehr neue Suchwörter fallen mir nicht ein.";
    say(stopped ? "Angehalten." : pool.size ? `Fertig, ${pool.size} Teile verglichen.${more}` : "Nichts gefunden. Versuch es mit weniger Wörtern.");
    $("#start").textContent = upcoming && pool.size ? "Weitersuchen" : "Suchen";
  } catch (error) {
    console.error(error);
    say(`Abgebrochen: ${error.message}`);
  } finally {
    running = false;
    $("#start").disabled = false;
    $("#stop").hidden = true;
    render();
  }
}

// --- Results ----------------------------------------------------------------------------------------------------

function sizeOf(item) {
  const base = { brand: item.brand, group: form.group.value, department: form.department.value };
  const description = item.details?.description ?? "";
  const size = completeSize({ ...base, size: item.size }, item.title, description);
  return { size, ...assess({ ...base, size, measures: parseMeasures(description) }, pieces) };
}

/** What the user's own limits leave over. */
function visible(items) {
  return items.filter((item) => item.fake.probability <= Number($("#limit").value)
    && !($("#fitting").checked && ["tooSmall", "tooLarge"].includes(sizeOf(item).verdict)));
}

// textContent only: titles and descriptions are written by strangers.
function element(tag, text, properties = {}) {
  const node = Object.assign(document.createElement(tag), properties);
  if (text) node.textContent = text;
  return node;
}

function card(item) {
  const row = element("li");
  row.append(item.preview ? element("img", "", { src: item.preview, alt: "" }) : element("div", "", { className: "no-image" }));
  row.append(element("a", item.title, { href: item.url, target: "_blank", rel: "noreferrer" }));
  row.append(element("span", item.price === null ? "Preis unbekannt" : `${item.price.toFixed(2).replace(".", ",")} € mit Käuferschutz`, { className: "price" }));
  const { size, verdict } = sizeOf(item);
  row.append(element("span", [item.brand, item.condition].filter(Boolean).join(" · ")));
  row.append(element("span", `Größe ${size || "fehlt"}: ${SIZES[verdict]}`));
  row.append(element("span", `Übereinstimmung ${Math.round(item.match * 100)} %, gesamt ${Math.round(item.total * 100)} von 100`));
  const { probability, reasons, checked } = item.fake;
  row.append(element("strong", `Fake-Wahrscheinlichkeit: ${describeProbability(probability)}`));
  const meter = element("meter", "", { min: 0, max: 1, low: 0.25, high: 0.5, optimum: 0, value: probability });
  meter.setAttribute("aria-hidden", "true"); // the line above says the same
  row.append(meter);
  if (!checked) reasons.push("Vorläufig, Beschreibung und Bewertungen sind noch nicht gelesen.");
  row.append(element("p", reasons.join(" "), { className: "reasons" }));
  if (!checked) {
    const check = element("button", "Anzeige prüfen", { type: "button", className: "quiet" });
    check.addEventListener("click", () => checkOne(item));
    row.append(check);
  }
  return row;
}

function render() {
  const sort = document.querySelector("[name=sort]:checked").value;
  const ranked = rank([...pool.values()], wanted(), sort);
  const shown = visible(ranked);
  $("#controls").hidden = $("#note").hidden = !pool.size;
  const hidden = ranked.length - shown.length;
  $("#hidden-count").textContent = hidden ? `${hidden === 1 ? "Ein Teil liegt" : `${hidden} Teile liegen`} außerhalb deiner Grenzen.` : "";
  $("#results").replaceChildren(...shown.slice(0, 24).map(card));
}

// --- Start ------------------------------------------------------------------------------------------------------

const takePhoto = async (file) => {
  if (!file?.type.startsWith("image/") || running) return;
  reset();
  await usePhoto(file, true);
};

$("#photo").addEventListener("change", (event) => takePhoto(event.target.files[0]));
$("#drop").addEventListener("dragover", (event) => { event.preventDefault(); $("#drop").classList.add("over"); });
$("#drop").addEventListener("dragleave", () => $("#drop").classList.remove("over"));
$("#drop").addEventListener("drop", (event) => {
  event.preventDefault();
  $("#drop").classList.remove("over");
  takePhoto(event.dataTransfer.files[0]);
});
document.addEventListener("paste", (event) => takePhoto(event.clipboardData.files[0]));
$("#link-form").addEventListener("submit", (event) => { event.preventDefault(); if (!running) readLink($("#link").value); });
form.addEventListener("submit", (event) => { event.preventDefault(); if (!running) search(); });
// Other words or another brand are a new search. Results so far stay, they are ranked by the new words.
form.addEventListener("input", () => { upcoming = null; $("#start").textContent = "Suchen"; render(); });
$("#stop").addEventListener("click", () => { stopped = true; say("Wird angehalten …"); });
$("#controls").addEventListener("change", render);

fillSelect(form.group, GROUPS, "Unbekannt");
fillSelect(form.department, DEPARTMENTS, "Unbekannt");
pieces = await loadPieces();
const { wanted: handedOver } = await chrome.storage.session.get("wanted");
if (handedOver) {
  await chrome.storage.session.remove("wanted");
  await useProduct(handedOver);
}
