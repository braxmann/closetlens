import { DEPARTMENTS, GROUP_MEASURES, GROUPS } from "./sizing.js";
import { describe, fillSelect, loadPieces, savePieces } from "./profile.js";

const form = document.querySelector("form");
const list = document.querySelector("#pieces");

function showMeasures() {
  document.querySelector("#measure-hint").hidden = !GROUP_MEASURES[form.group.value].length;
  for (const field of form.querySelectorAll("[data-measure]")) {
    field.hidden = !GROUP_MEASURES[form.group.value].includes(field.dataset.measure);
  }
}

async function showPieces() {
  const pieces = await loadPieces();
  document.querySelector("#empty").hidden = pieces.length > 0;
  list.replaceChildren(...pieces.map((piece, index) => {
    const row = document.createElement("li");
    const text = document.createElement("span");
    // textContent, never innerHTML: brand and size can come from a web page.
    text.textContent = describe(piece);
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "quiet";
    remove.textContent = "Entfernen";
    remove.addEventListener("click", async () => {
      await savePieces((await loadPieces()).filter((_, i) => i !== index));
      await showPieces();
    });
    row.append(text, remove);
    return row;
  }));
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const measures = {};
  for (const key of GROUP_MEASURES[form.group.value]) {
    const value = Number(form[key].value);
    if (value > 0) measures[key] = value;
  }
  const piece = {
    group: form.group.value, department: form.department.value,
    brand: form.brand.value.trim(), size: form.size.value.trim(), measures,
  };
  await savePieces([...(await loadPieces()), piece]);
  for (const field of ["brand", "size", "width", "waist", "length", "inseam"]) form[field].value = "";
  await showPieces();
});

fillSelect(form.group, GROUPS);
// Kids' sizes are body heights, which this comparison does not cover.
fillSelect(form.department, { men: DEPARTMENTS.men, women: DEPARTMENTS.women });
form.group.addEventListener("change", showMeasures);
showMeasures();
showPieces();
