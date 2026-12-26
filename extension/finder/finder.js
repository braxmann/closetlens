// The finder page: takes a photo or a link, searches Vinted in rounds and shows a ranking.
import { assess, completeSize, DEPARTMENTS, detectDepartment, detectGroup, GROUPS, parseMeasures } from "../sizing.js";
import { readPage } from "../page.js";
import { VINTED } from "../overlay-setup.js";
import { fillSelect, loadPieces, loadQuick } from "../profile.js";
import { readItem, readListings } from "./pages.js";
import { brandInTitle, describeProbability, matchScore, nextSearch, parseLabel, rank, typicalPrice } from "./ranking.js";

// One click opens at most ROUNDS + CHECKS Vinted pages, one after the other.
const ROUNDS = 3;
const CHECKS = 5;
const PAUSE = 3000;
const PICTURES_PER_ROUND = 40;
const SHOWN = 24;
// Vinted's own category pages, so a search for men does not return women's clothes. Kids and unknown search everywhere.
const DEPARTMENT_PATHS = { men: "/catalog/5-men", women: "/catalog/1904-women" };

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
const sleep = (ms) => new Promise((resolve) => { setTimeout(resolve, ms); });

let vision = null; // the module, once the model is loaded
let photoVector = null;
let pieces = [];
let pool = new Map(); // id -> item, from all rounds
let used = [];
let upcoming = null; // the next search, if there is one
let busy = false; // loading a photo, reading a link or searching: only one at a time
let stopped = false;
let vintedTab = null;
const automatic = new Set(); // form fields that were filled in by the program and not by the user
const opened = new Set(); // ids of the cards whose explanation is open

const wanted = () => ({ text: form.text.value.trim(), brand: form.brand.value.trim(), photo: photoVector !== null });
const maxPrice = () => Number(form.maxPrice.value) || null;

/** Status line, with a progress bar if share (0 to 1) is given. */
function say(text, share = null) {
  $("#status").textContent = text;
  $("#progress").hidden = share === null;
  if (share !== null) $("#progress").value = share;
}

function fill(field, value) {
  form[field].value = value;
  automatic.add(field);
}

/** Run one task and lock the page meanwhile. Must be called directly from a click if the task asks for permissions. */
async function exclusive(task, stoppable = false) {
  if (busy) return;
  busy = true;
  stopped = false;
  const controls = [$("#start"), $("#photo"), ...$("#link-form").elements, $("#allow-image")];
  for (const control of controls) control.disabled = true;
  $("#stop").hidden = !stoppable;
  try {
    await task();
  } catch (error) {
    console.error(error);
    say(`Das hat nicht geklappt: ${error.message}`);
  } finally {
    busy = false;
    for (const control of controls) control.disabled = false;
    $("#stop").hidden = $("#continue").hidden = true;
    render();
  }
}

// --- What am I looking for? -------------------------------------------------------------------------------------

async function useVision() {
  if (vision) return true;
  try {
    const module = await import("./vision.js");
    say("Bilderkennung wird vorbereitet …");
    await module.loadModel((share) => say("Bilderkennung wird einmalig geladen (95 MB) …", share));
    vision = module;
    return true;
  } catch (error) {
    console.error(error);
    say("Die Bilderkennung lässt sich nicht laden. Ich vergleiche nur Wörter, Marke und Preis.");
    return false;
  }
}

/** Forget everything about the last garment. What the user typed stays, what the program filled in goes. */
function reset() {
  for (const { preview } of pool.values()) if (preview) URL.revokeObjectURL(preview);
  pool = new Map();
  used = [];
  upcoming = null;
  photoVector = null;
  opened.clear();
  for (const field of automatic) form[field].value = "";
  automatic.clear();
  if ($("#preview").src) URL.revokeObjectURL($("#preview").src);
  $("#preview").removeAttribute("src");
  $("#preview").hidden = true;
  $("#drop-text").hidden = false;
  $("#allow-image").hidden = true;
  $("#rounds").replaceChildren();
  render();
}

async function usePhoto(blob, fillWords) {
  $("#preview").src = URL.createObjectURL(blob);
  $("#preview").hidden = false;
  $("#drop-text").hidden = true;
  if (!(await useVision())) return;
  say("Foto wird angesehen …");
  try {
    photoVector = await vision.embed(blob);
  } catch (error) {
    console.error(error);
    say("Dieses Bild kann ich nicht öffnen. Nimm ein JPEG oder PNG.");
    return;
  }
  if (!fillWords) {
    say("Bereit. Prüfe die Angaben und starte die Suche.");
    return;
  }
  const seen = vision.recognize(photoVector);
  const [word, group] = CATEGORIES[seen.category];
  fill("text", [word, PATTERNS[seen.pattern], COLORS[seen.main_color]].filter(Boolean).join(" "));
  fill("group", group);
  say("So würde ich suchen. Korrigiere, was nicht stimmt, und trag die Marke ein, wenn du sie kennst.");
}

/** https address, or null. Chrome only grants access to encrypted pages. */
function secure(address) {
  try {
    const url = new URL(address);
    if (url.protocol === "http:") url.protocol = "https:";
    return url.protocol === "https:" ? url : null;
  } catch {
    return null;
  }
}

async function useImage(address) {
  const url = secure(address);
  $("#allow-image").hidden = true;
  if (!url) {
    say("Auf der Seite war kein Produktbild. Zieh ein Foto dazu, dann wird die Suche genauer.");
    return;
  }
  let blob;
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`Status ${response.status}`);
    blob = await response.blob();
  } catch {
    // Many shops keep images on another domain, which needs its own permission, and that needs a click.
    say("Für das Produktbild brauche ich noch deine Erlaubnis. Ohne geht es auch, aber ungenauer.");
    $("#allow-image").hidden = false;
    $("#allow-image").onclick = () => exclusive(async () => {
      if (await chrome.permissions.request({ origins: [`${url.origin}/*`] })) await useImage(url.href);
    });
    return;
  }
  await usePhoto(blob, false);
}

async function useProduct({ title, brand, image, group, department }) {
  reset();
  fill("text", title);
  fill("brand", brand);
  fill("group", group);
  if (department) fill("department", department);
  await useImage(image);
}

async function readLink(address) {
  const url = secure(address);
  if (!url) {
    say("Das ist kein gültiger Link.");
    return;
  }
  if (!(await chrome.permissions.request({ origins: [`${url.origin}/*`] }))) {
    say("Ohne Erlaubnis kann ich den Link nicht lesen. Du kannst die Seite öffnen und dort auf ClosetLens klicken.");
    return;
  }
  say("Seite wird gelesen …");
  let tab = null;
  let page = null;
  try {
    tab = await openPage(null, url.href);
    await sleep(1000); // many shops fill in the product a moment later
    [{ result: page }] = await chrome.scripting.executeScript({ target: { tabId: tab }, func: readPage });
  } catch (error) {
    console.error(error);
  } finally {
    if (tab !== null) await chrome.tabs.remove(tab).catch(() => {});
  }
  if (!page?.title) {
    say("Den Link konnte ich nicht lesen. Öffne die Seite selbst und klicke dort auf ClosetLens.");
    return;
  }
  await useProduct({ ...page, group: detectGroup(page.breadcrumbs, page.title), department: detectDepartment(page.breadcrumbs, page.title) });
}

// --- Reading Vinted ---------------------------------------------------------------------------------------------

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

/** What func reads from a Vinted page, or null if there was nothing to read. */
async function readVinted(url, func) {
  const exists = vintedTab !== null && await chrome.tabs.get(vintedTab).catch(() => null);
  vintedTab = await openPage(exists ? vintedTab : null, url);
  // The page can fill in its content a little after loading.
  for (let attempt = 0; attempt < 8 && !stopped; attempt += 1) {
    const [{ result }] = await chrome.scripting.executeScript({ target: { tabId: vintedTab }, func });
    if (result.ready) return result;
    if (result.blocked) {
      await waitForUser();
      attempt = 0;
    } else {
      await sleep(500);
    }
  }
  return null;
}

async function loadPreview(item) {
  if (item.preview || item.broken || !item.image) return null;
  try {
    const response = await fetch(item.image);
    if (!response.ok) throw new Error(`Status ${response.status}`);
    const blob = await response.blob();
    item.preview ??= URL.createObjectURL(blob);
    return blob;
  } catch {
    item.broken = true;
    return null;
  }
}

/** Compare the most promising offers with the photo, including those left over from earlier rounds. */
async function comparePictures() {
  if (!photoVector) return;
  const look = { ...wanted(), photo: false }; // by words and brand, the picture is what we do not know yet
  const chosen = [...pool.values()].filter((item) => item.similarity == null && !item.broken && item.image)
    .sort((a, b) => matchScore(b, look) - matchScore(a, look)).slice(0, PICTURES_PER_ROUND);
  for (const [index, item] of chosen.entries()) {
    if (stopped) return;
    say("Bilder werden verglichen …", index / chosen.length);
    try {
      const blob = await loadPreview(item) ?? (item.preview && await (await fetch(item.preview)).blob());
      if (blob) item.similarity = vision.similarity(photoVector, await vision.embed(blob));
    } catch (error) {
      console.error(error);
      item.broken = true; // one unreadable picture must not end the round
    }
    if (index % 8 === 7) render(); // first results early
  }
}

async function searchRound({ query, reason, limited }) {
  say(`Suche nach „${query}“ …`);
  const address = new URL(DEPARTMENT_PATHS[form.department.value] ?? "/catalog", "https://www.vinted.de");
  address.searchParams.set("search_text", query);
  if (limited) address.searchParams.set("price_to", maxPrice());
  const page = await readVinted(address.href, readListings);
  if (stopped) return;
  used.push(query);
  const fresh = (page?.listings ?? []).filter((listing) => !pool.has(listing.id));
  for (const { label, ...listing } of fresh) pool.set(listing.id, { ...listing, ...parseLabel(label), limited: Boolean(limited) });
  const row = document.createElement("li");
  row.textContent = `„${query}“: ${fresh.length} neue Teile. ${reason}`;
  $("#rounds").append(row);
  await comparePictures();
}

async function checkItem(item) {
  say(`Anzeige wird geprüft: ${item.title}`);
  const details = await readVinted(item.url, readItem);
  const stored = pool.get(item.id);
  stored.tried = true; // so checkBest goes on to the next one
  if (details) stored.details = details; // otherwise the offer stays unchecked and says so
  render();
  return Boolean(details);
}

async function checkBest() {
  for (let count = 0; count < CHECKS && !stopped; count += 1) {
    // Ranked again each time, because a check can push an item down and bring up another one.
    const item = visible(ranked()).slice(0, CHECKS).find(({ tried }) => !tried);
    if (!item) return;
    await sleep(PAUSE);
    if (!stopped) await checkItem(item);
  }
}

async function search() {
  // Has to come first: Chrome only asks for permissions directly after a click.
  if (!(await chrome.permissions.request({ origins: VINTED }))) {
    say("Ohne Zugriff auf vinted.de kann ich nicht suchen.");
    return;
  }
  const { text, brand } = wanted();
  const own = brand && !brandInTitle(brand, text) ? `${brand} ${text}` : text; // titles often start with the brand
  let next = upcoming ?? { query: own, reason: "Deine Angaben." };
  for (let round = 0; round < ROUNDS && next && !stopped; round += 1) {
    if (round) await sleep(PAUSE);
    if (stopped) break;
    if (next.brand && !form.brand.value) fill("brand", next.brand);
    await searchRound(next);
    render();
    // The first search runs without the maximum price: only then it shows what such a garment usually costs.
    next = maxPrice() && next.query === own && !next.limited
      ? { query: own, limited: true, reason: `Dieselbe Suche, jetzt nur bis ${maxPrice()} €.` }
      : withLimit(nextSearch([...pool.values()], wanted(), used));
  }
  upcoming = next;
  if (!stopped) await checkBest();
  if (stopped) say("Angehalten.");
  else if (!pool.size) say("Nichts gefunden. Versuch es mit weniger Wörtern.");
  else say(`Fertig, ${pool.size} Teile verglichen.${upcoming ? ` Weiter ginge es mit „${upcoming.query}“.` : ""}`);
}

const withLimit = (next) => next && { ...next, limited: maxPrice() !== null };

/** Tell everybody once what they are getting into, then search. */
async function start() {
  const { informed } = await chrome.storage.local.get({ informed: false });
  if (informed) exclusive(search, true);
  else $("#notice").showModal();
}

// --- Results ----------------------------------------------------------------------------------------------------

function sizeOf(item) {
  // The title can contradict the department that was searched in.
  const department = detectDepartment([], item.title) || form.department.value;
  const base = { brand: item.brand, group: form.group.value, department };
  const description = item.details?.description ?? "";
  const size = completeSize({ ...base, size: item.size }, item.title, description);
  return { size, ...assess({ ...base, size, measures: parseMeasures(description) }, pieces) };
}

const ranked = () => rank([...pool.values()], wanted(), document.querySelector("[name=sort]:checked").value);

/** What the user's own limits leave over. */
function visible(items) {
  return items.filter((item) => item.fake.probability <= Number($("#limit").value)
    && (maxPrice() === null || item.price === null || item.price <= maxPrice())
    && !($("#fitting").checked && ["tooSmall", "tooLarge"].includes(sizeOf(item).verdict)));
}

// textContent only: titles and descriptions are written by strangers.
function element(tag, text, properties = {}) {
  const node = Object.assign(document.createElement(tag), properties);
  if (text) node.textContent = text;
  return node;
}

const euros = (price) => `${price.toFixed(2).replace(".", ",")} €`;

function picture(item) {
  const image = element("img", "", { alt: "", src: item.preview ?? "" });
  if (item.preview) return image;
  const box = element("div", "", { className: "no-image" });
  // Offers that were not compared with a photo have no picture yet.
  const stored = pool.get(item.id);
  if (stored && !stored.broken) {
    stored.loading ??= loadPreview(stored);
    stored.loading.then(() => {
      if (!stored.preview || !box.isConnected) return;
      image.src = stored.preview;
      box.replaceWith(image);
    });
  }
  return box;
}

function card(item, index) {
  const row = element("li");
  // No recommendation for something that is more likely fake than not.
  if (index === 0 && item.fake.probability <= 0.5) {
    const cheapest = document.querySelector("[name=sort]:checked").value === "price";
    row.append(element("span", cheapest ? "Günstigstes Angebot" : "Bestes Gesamtpaket", { className: "tip" }));
  }
  const link = element("a", item.title, { href: item.url, target: "_blank", rel: "noreferrer" });
  row.append(picture(item), link);
  row.append(element("span", item.price === null ? "Preis unbekannt" : euros(item.price), { className: "price", title: "mit Käuferschutz, ohne Versand" }));
  row.append(element("span", [item.brand, item.condition].filter(Boolean).join(" · ")));
  const { size, verdict, assumed } = sizeOf(item);
  const fit = pieces.length ? `: ${SIZES[verdict]}${assumed ? `, falls ${DEPARTMENTS[assumed]}` : ""}` : "";
  row.append(element("span", `Größe ${size || "fehlt"}${fit}`));

  const { probability, reasons, checked } = item.fake;
  row.append(element("strong", `Fake-Wahrscheinlichkeit: ${describeProbability(probability)}`));
  const meter = element("meter", "", { min: 0, max: 1, low: 0.25, high: 0.5, optimum: 0, value: probability });
  meter.setAttribute("aria-hidden", "true"); // the line above says the same
  const why = element("details", "", { open: opened.has(item.id) });
  why.addEventListener("toggle", () => { if (why.open) opened.add(item.id); else opened.delete(item.id); });
  why.append(element("summary", checked ? "Warum?" : "Warum? (vorläufig)"));
  if (!checked) why.append(element("p", item.tried ? "Die Anzeige ließ sich nicht lesen." : "Beschreibung und Bewertungen sind noch nicht gelesen."));
  why.append(...reasons.map((reason) => element("p", reason)));
  why.append(element("p", `Übereinstimmung mit deiner Suche: ${Math.round(item.match * 100)} %.`));
  row.append(meter, why);
  if (!checked) {
    const check = element("button", "Anzeige prüfen", { type: "button", className: "quiet", disabled: busy });
    check.addEventListener("click", () => exclusive(async () => {
      say(await checkItem(item) ? "Anzeige geprüft." : "Die Anzeige ließ sich nicht lesen. Öffne sie selbst.");
    }, true));
    row.append(check);
  }
  return row;
}

function render() {
  const all = ranked();
  const shown = visible(all);
  const typical = typicalPrice([...pool.values()], wanted());
  $("#controls").hidden = $("#note").hidden = !pool.size;
  $("#typical").textContent = typical ? `Üblicher Preis: etwa ${Math.round(typical)} €.` : "";
  const hidden = all.length - shown.length;
  $("#hidden-count").textContent = hidden ? `${hidden === 1 ? "Ein Teil liegt" : `${hidden} Teile liegen`} außerhalb deiner Grenzen.` : "";
  $("#results").replaceChildren(...shown.slice(0, SHOWN).map(card));
  $("#start").textContent = upcoming && pool.size ? "Weitersuchen" : "Suchen";
}

// --- Start ------------------------------------------------------------------------------------------------------

const takePhoto = (file) => {
  if (!file?.type.startsWith("image/")) return;
  exclusive(async () => {
    reset();
    await usePhoto(file, true);
  });
};

$("#photo").addEventListener("change", (event) => {
  takePhoto(event.target.files[0]);
  event.target.value = ""; // so the same file can be chosen again
});
$("#drop").addEventListener("dragover", (event) => { event.preventDefault(); $("#drop").classList.add("over"); });
$("#drop").addEventListener("dragleave", () => $("#drop").classList.remove("over"));
$("#drop").addEventListener("drop", (event) => {
  event.preventDefault();
  $("#drop").classList.remove("over");
  takePhoto(event.dataTransfer.files[0]);
});
document.addEventListener("paste", (event) => takePhoto(event.clipboardData.files[0]));
$("#link-form").addEventListener("submit", (event) => { event.preventDefault(); exclusive(() => readLink($("#link").value)); });
form.addEventListener("submit", (event) => { event.preventDefault(); if (!busy) start(); });
form.addEventListener("input", (event) => {
  automatic.delete(event.target.name);
  // Other words or another brand are a new search. Results so far stay and are ranked by the new words.
  if (["text", "brand", "department", "maxPrice"].includes(event.target.name) && !busy) upcoming = null;
  render();
});
$("#agree").addEventListener("click", () => {
  chrome.storage.local.set({ informed: true });
  $("#notice").close();
  exclusive(search, true);
});
$("#decline").addEventListener("click", () => $("#notice").close());
$("#stop").addEventListener("click", () => { stopped = true; say("Wird angehalten …"); });
$("#controls").addEventListener("change", render);
chrome.storage.onChanged.addListener(async (changes) => {
  if (!changes.pieces) return;
  pieces = await loadPieces();
  render();
});

fillSelect(form.group, GROUPS, "Unbekannt");
fillSelect(form.department, DEPARTMENTS, "Alle");
pieces = await loadPieces();
form.department.value = (await loadQuick()).department;
render();
const { wanted: handedOver } = await chrome.storage.session.get("wanted");
if (handedOver) {
  await chrome.storage.session.remove("wanted");
  exclusive(() => useProduct(handedOver));
}
