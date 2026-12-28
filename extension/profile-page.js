import { disableOverlay, enableOverlay, overlayActive } from "./overlay-setup.js";
import { addPiece, cleanBody, describe, fillSelect, loadBody, loadPieces, loadQuick, removePiece, saveBody, saveQuick } from "./profile.js";
import { DEPARTMENTS, GROUP_MEASURES, GROUPS } from "./sizing.js";

const $ = (selector) => document.querySelector(selector);
const quick = $("#quick");
const form = $("#piece");
const bodyForm = $("#body");
// Kids' sizes are body heights, which this comparison does not cover.
const adults = { women: DEPARTMENTS.women, men: DEPARTMENTS.men };
const letters = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "3XL", "4XL"];

function showMeasures() {
  const wanted = GROUP_MEASURES[form.group.value];
  $("#measure-hint").hidden = !wanted.length;
  for (const field of form.querySelectorAll("[data-measure]")) {
    field.hidden = !wanted.includes(field.dataset.measure);
    // A hidden field with a wrong value would block the form without showing why. Disabled fields are not checked.
    field.querySelector("input").disabled = field.hidden;
  }
}

async function showPieces() {
  const pieces = (await loadPieces()).filter((piece) => !piece.quick);
  $("#empty").hidden = pieces.length > 0;
  $("#pieces").replaceChildren(...pieces.map((piece) => {
    const row = document.createElement("li");
    const text = document.createElement("span");
    // textContent, never innerHTML: brand and size can come from a web page.
    text.textContent = describe(piece);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "quiet";
    remove.textContent = "Entfernen";
    remove.addEventListener("click", () => removePiece(piece.id));
    row.append(text, remove);
    return row;
  }));
}

const BODY_LABELS = { chest: "Brust", waist: "Taille" };

/** Only what was measured goes into the fields. An estimate is shown as such, so that nobody mistakes it for a fact. */
async function showBody(note = "") {
  const body = await loadBody();
  for (const name of Object.keys(BODY_LABELS)) bodyForm[name].value = body?.[name]?.measured ? body[name].value : "";
  const estimates = Object.entries(BODY_LABELS).filter(([name]) => body?.[name] && !body[name].measured)
    .map(([name, label]) => `${label} etwa ${Math.round(body[name].value)} cm ± ${Math.round(body[name].error)} (geschätzt)`);
  $("#body-status").textContent = [note, ...estimates].filter(Boolean).join(" ");
}

async function showOverlay(note = "") {
  const active = await overlayActive();
  $("#overlay").textContent = active ? "Ausschalten" : "Einschalten";
  $("#overlay").dataset.active = active;
  $("#overlay-status").textContent = note || (active ? "Eingeschaltet." : "");
}

quick.addEventListener("submit", async (event) => {
  event.preventDefault();
  await saveQuick(Object.fromEntries(new FormData(quick)));
  $("#quick-status").textContent = "Gespeichert.";
});
quick.addEventListener("input", () => { $("#quick-status").textContent = ""; });

bodyForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const before = await loadBody();
  const body = { department: before?.department };
  for (const name of Object.keys(BODY_LABELS)) {
    const value = Number(bodyForm[name].value);
    if (value) body[name] = { value };
    else if (before?.[name] && !before[name].measured) body[name] = before[name]; // keep the estimate of the twin
  }
  await saveBody(body);
  await showBody("Gespeichert.");
});
bodyForm.addEventListener("input", () => { $("#body-status").textContent = ""; });
$("#body-file").addEventListener("change", async ({ target }) => {
  try {
    const body = cleanBody(JSON.parse(await target.files[0].text()));
    if (!body) throw new Error("no measurements");
    await saveBody(body);
    await showBody("Vom Twin übernommen.");
  } catch {
    $("#body-status").textContent = "In der Datei stehen keine Maße. Speichere sie auf der Seite „Mein Twin“ noch einmal.";
  }
  target.value = ""; // so the same file can be chosen again
});

$("#overlay").addEventListener("click", async () => {
  if ($("#overlay").dataset.active === "true") {
    await disableOverlay();
    await showOverlay("Ausgeschaltet. Lade offene Vinted-Seiten neu.");
  } else {
    const allowed = await enableOverlay();
    await showOverlay(allowed ? "Eingeschaltet. Lade offene Vinted-Seiten neu." : "Dafür braucht ClosetLens Zugriff auf vinted.de.");
  }
});
$("#finder").addEventListener("click", () => chrome.tabs.create({ url: chrome.runtime.getURL("finder/finder.html") }));

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const measures = {};
  for (const key of GROUP_MEASURES[form.group.value]) {
    const value = Number(form[key].value);
    if (value > 0) measures[key] = value;
  }
  await addPiece({
    group: form.group.value, department: form.department.value,
    brand: form.brand.value.trim(), size: form.size.value.trim(), measures,
  });
  for (const field of ["brand", "size", "width", "waist", "length", "inseam"]) form[field].value = "";
});
form.group.addEventListener("change", showMeasures);
// Also fires for changes from the popup or another tab.
chrome.storage.onChanged.addListener((changes) => { if (changes.pieces) showPieces(); });

fillSelect(quick.department, adults);
fillSelect(quick.top, Object.fromEntries(letters.map((size) => [size, size])), "Bitte wählen");
fillSelect(form.group, GROUPS);
fillSelect(form.department, adults);
const saved = await loadQuick();
if (saved.department) {
  for (const [field, value] of Object.entries(saved)) quick[field].value = value;
  form.department.value = saved.department;
}
showMeasures();
await showBody();
await showPieces();
await showOverlay();
