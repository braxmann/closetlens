import { disableOverlay, enableOverlay, overlayActive } from "./overlay-setup.js";
import { addPiece, describe, fillSelect, loadPieces, loadQuick, removePiece, saveQuick } from "./profile.js";
import { DEPARTMENTS, GROUP_MEASURES, GROUPS } from "./sizing.js";

const $ = (selector) => document.querySelector(selector);
const quick = $("#quick");
const form = $("#piece");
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
await showPieces();
await showOverlay();
