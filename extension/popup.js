import { assess, completeSize, DEPARTMENTS, detectDepartment, detectGroup, GROUPS, parseMeasures } from "./sizing.js";
import { readPage } from "./page.js";
import { addCase, loadCases, saveCases } from "./cases.js";
import { addPiece, fillSelect, loadBody, loadPieces } from "./profile.js";

const VERDICTS = {
  fits: "Passt wahrscheinlich", small: "Eher zu klein", large: "Eher zu groß",
  tooSmall: "Zu klein", tooLarge: "Zu groß", unknown: "Kann ich noch nicht sagen",
};
const BASIS = {
  measures: "Verglichen mit echten Maßen, das ist am genauesten.",
  brand: "Verglichen mit deinen Teilen derselben Marke.",
  label: "Nur nach dem Etikett. Marken fallen verschieden aus, frag im Zweifel nach Maßen.",
  converted: "Umgerechnet mit den Größentabellen mehrerer Marken. Das ist grob, frag im Zweifel nach Maßen.",
  body: "Verglichen mit deinen Körpermaßen. Wie weit du es magst, weiß ich dabei nicht.",
  none: "",
};

const $ = (selector) => document.querySelector(selector);
const form = $("form");
let measures = {};
let pieces = [];
let body = null;

const readForm = () => ({
  brand: form.brand.value.trim(), size: form.size.value.trim(),
  group: form.group.value, department: form.department.value, measures,
});

function showResult() {
  const item = readForm();
  const { verdict, basis, reasons } = assess(item, pieces, body);
  $("#verdict").textContent = VERDICTS[verdict];
  $("#verdict").dataset.verdict = verdict;
  $("#reasons").replaceChildren(...reasons.map((reason) => {
    const row = document.createElement("li");
    row.textContent = reason;
    return row;
  }));
  $("#basis").textContent = BASIS[basis];
  $("#remember").disabled = !(item.group && item.size && ["men", "women"].includes(item.department));
}

async function showCases() {
  const { length } = await loadCases();
  $("#save-cases").hidden = !length;
  $("#save-cases").textContent = length === 1 ? "1 Testfall als Datei speichern" : `${length} Testfälle als Datei speichern`;
}

async function start() {
  fillSelect(form.group, GROUPS, "Bitte wählen");
  fillSelect(form.department, DEPARTMENTS, "Unbekannt");
  $("#profile").addEventListener("click", () => chrome.runtime.openOptionsPage());
  const openFinder = () => chrome.tabs.create({ url: chrome.runtime.getURL("finder/finder.html") });
  $("#finder").addEventListener("click", openFinder);
  [pieces, body] = [await loadPieces(), await loadBody()];
  if (!pieces.length && !body) $("#setup").hidden = false;
  $("#setup").addEventListener("click", () => chrome.runtime.openOptionsPage());

  $("#save-cases").addEventListener("click", saveCases);
  await showCases();

  let page;
  try {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    [{ result: page }] = await chrome.scripting.executeScript({ target: { tabId: tab.id }, func: readPage });
  } catch {
    page = null; // Chrome does not let extensions read its own pages or the web store.
  }
  if (!page) {
    $("#title").textContent = "Öffne einen Artikel und klicke dann hier.";
    return;
  }

  $("#title").textContent = page.title;
  form.brand.value = page.brand;
  form.group.value = detectGroup(page.breadcrumbs, page.title);
  form.department.value = detectDepartment(page.breadcrumbs, page.title);
  form.size.value = completeSize({ ...readForm(), size: page.size }, page.title, page.description);
  measures = parseMeasures(page.description);
  $("#item").hidden = false;
  form.addEventListener("input", showResult);
  $("#remember").addEventListener("click", async () => {
    await addPiece(readForm());
    pieces = await loadPieces();
    showResult();
    $("#remember").disabled = true;
    $("#remember").textContent = "Gemerkt";
  });
  $("#case").addEventListener("click", async () => {
    await addCase(page, readForm(), assess(readForm(), pieces, body));
    $("#case").disabled = true;
    await showCases();
  });
  $("#find").addEventListener("click", async () => {
    // storage.session is kept in memory only and forgotten when Chrome closes.
    const { brand, group, department } = readForm();
    await chrome.storage.session.set({ wanted: { title: page.title, image: page.image, brand, group, department } });
    openFinder();
  });
  showResult();
}

start();
