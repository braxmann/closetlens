// The twin page: reads the form, shows the estimated measurements and the body.
import { BufferAttribute, BufferGeometry, Color, Mesh, MeshStandardMaterial } from "../vendor/three-viewer.min.js";
import { openViewer } from "../viewer.js";
import { decodeModel, estimate, shapeBody } from "./body.js";

const LABELS = {
  chest: "Brust", waist: "Taille", hip: "Hüfte", thigh: "Oberschenkel", calf: "Wade", bicep: "Oberarm",
  inseam: "Innenbeinlänge", shoulders: "Schulterbreite",
};
const PART_COLORS = ["#c6b9ab", "#5d6b78", "#3b3f45"].map((color) => new Color(color)); // skin, shirt, shorts

const $ = (selector) => document.querySelector(selector);
const form = $("#twin-form");
const status = $("#twin-status");

/** Remember the answers in this browser only. Private windows can refuse that, then the page just forgets them. */
const memory = {
  load() {
    try { return JSON.parse(localStorage.getItem("twin")) ?? {}; } catch { return {}; }
  },
  save(answers) {
    try { localStorage.setItem("twin", JSON.stringify(answers)); } catch { /* not remembered */ }
  },
};

function readAnswers() {
  const data = new FormData(form);
  const known = {};
  for (const input of form.querySelectorAll("[data-known]")) {
    // Half-typed numbers such as "8" on the way to "84" would tear the body apart.
    if (input.value && input.validity.valid) known[input.name] = Number(input.value);
  }
  return { sex: data.get("sex"), height: Number(data.get("height")), weight: Number(data.get("weight")), known };
}

function fillForm({ sex, height, weight, known = {} }) {
  if (sex) form.elements.sex.value = sex;
  if (height) form.elements.height.value = height;
  if (weight) form.elements.weight.value = weight;
  for (const [name, value] of Object.entries(known)) if (form.elements[name]) form.elements[name].value = value;
  // Remembered values change the result, so they must be visible.
  if (Object.keys(known).length) form.querySelector("details").open = true;
}

function showMeasures(measures, known) {
  $("#measures").replaceChildren(...Object.entries(measures).flatMap(([name, { value, error }]) => {
    const term = document.createElement("dt");
    term.textContent = LABELS[name];
    const detail = document.createElement("dd");
    detail.textContent = name in known ? `${known[name]} cm` : `${Math.round(value)} cm ± ${Math.max(1, Math.round(error))}`;
    return [term, detail];
  }));
}

/** Few people in the measured group were this tall, light or heavy, so the estimate is weaker there. */
function isUnusual({ range }, { height, weight }) {
  const bmi = weight / (height / 100) ** 2;
  const outside = (value, [low, high]) => value < low || value > high;
  return outside(height, range.height) || outside(bmi, range.bmi);
}

/** Chest and waist as a file for the Chrome extension, which cannot read this page. It checks the file in cleanBody(). */
function saveForExtension(measures, { sex, known }) {
  const girth = (name) => ({ value: known[name] ?? measures[name].value, error: measures[name].error, measured: name in known });
  const body = { department: sex === "female" ? "women" : "men", chest: girth("chest"), waist: girth("waist") };
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(body, null, 2)], { type: "application/json" }));
  link.download = "closetlens-masse.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}

async function start() {
  const response = await fetch(form.dataset.model);
  if (!response.ok) throw new Error(`Status ${response.status}`);
  const model = decodeModel(await response.json());
  const { scene, draw } = openViewer($("#twin"));
  const mesh = new Mesh(new BufferGeometry(), new MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0 }));
  mesh.geometry.setIndex(new BufferAttribute(model.faces, 1));
  scene.add(mesh);

  function update() {
    const answers = readAnswers();
    $("#height-value").textContent = `${answers.height} cm`;
    $("#weight-value").textContent = `${answers.weight} kg`;
    const measures = estimate(model, answers);
    showMeasures(measures, answers.known);
    const body = model.bodies[answers.sex];
    $("#twin-hint").textContent = isUnusual(body, answers) ? "Für diese Kombination gab es kaum Vergleichspersonen, die Schätzung ist hier unsicherer." : "";
    const points = shapeBody(body, [answers.height, ...Object.values(measures).map(({ value }) => value)]);
    const colors = new Float32Array(points.length);
    body.parts.forEach((part, i) => PART_COLORS[part].toArray(colors, i * 3));
    mesh.geometry.setAttribute("position", new BufferAttribute(points, 3));
    mesh.geometry.setAttribute("color", new BufferAttribute(colors, 3));
    mesh.geometry.computeVertexNormals();
    mesh.geometry.computeBoundingSphere();
    draw();
    memory.save(answers);
  }

  $("#twin-export").addEventListener("click", () => {
    const answers = readAnswers();
    saveForExtension(estimate(model, answers), answers);
  });
  fillForm(memory.load());
  form.addEventListener("input", update);
  update();
  status.textContent = "";
}

start().catch((error) => {
  console.error(error);
  status.textContent = "Der Körper konnte auf diesem Gerät nicht angezeigt werden.";
});
