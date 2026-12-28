import { DEPARTMENTS, GROUP_MEASURES, GROUPS, MEASURES } from "./sizing.js";

// storage.local stays on this computer. storage.sync would copy the profile to the Google account.
export async function loadPieces() {
  const { pieces } = await chrome.storage.local.get({ pieces: [] });
  // Pieces from version 0.1 have no id yet.
  if (pieces.some((piece) => !piece.id)) {
    for (const piece of pieces) piece.id ??= crypto.randomUUID();
    await chrome.storage.local.set({ pieces });
  }
  return pieces;
}

const savePieces = (pieces) => chrome.storage.local.set({ pieces });

export async function addPiece(piece) {
  await savePieces([...(await loadPieces()), { ...piece, id: crypto.randomUUID() }]);
}

// By id, not by position: the list can have changed in another tab.
export async function removePiece(id) {
  await savePieces((await loadPieces()).filter((piece) => piece.id !== id));
}

// What a tape around the body is typically off by, in cm.
const TAPE_ERROR = 1.5;
const GIRTHS = { chest: [70, 160], waist: [55, 160] };

/** Body measurements as {department, chest: {value, error, measured}, waist: {...}}, or null. */
export async function loadBody() {
  const { body } = await chrome.storage.local.get({ body: null });
  return body && { ...body, department: body.department || (await loadQuick()).department };
}

/** Keeps only what makes sense, because a file can contain anything. Returns null if nothing is left. */
export function cleanBody({ department, ...girths } = {}) {
  const body = {};
  for (const [name, [low, high]] of Object.entries(GIRTHS)) {
    const value = Number(girths[name]?.value);
    if (!(value >= low && value <= high)) continue;
    const measured = girths[name].measured !== false;
    const error = Number(girths[name].error);
    body[name] = { value: Math.round(value * 10) / 10, measured, error: !measured && error > 0 && error < 20 ? error : TAPE_ERROR };
  }
  if (!Object.keys(body).length) return null;
  return { department: ["women", "men"].includes(department) ? department : "", ...body };
}

export const saveBody = (body) => chrome.storage.local.set({ body: body && cleanBody(body) });

/** The short form "tops M, trousers W32 L34, shoes 43" as pieces without a brand. Replaces the last short form. */
export function quickPieces({ department, top, bottom, shoe }) {
  const sizes = { tops: top, jackets: top, dresses: department === "women" ? top : "", bottoms: bottom, shoes: shoe };
  return Object.entries(sizes).filter(([, size]) => size?.trim())
    .map(([group, size]) => ({ id: crypto.randomUUID(), quick: true, group, department, brand: "", size: size.trim(), measures: {} }));
}

export async function saveQuick(answers) {
  await savePieces([...quickPieces(answers), ...(await loadPieces()).filter((piece) => !piece.quick)]);
}

export async function loadQuick() {
  const quick = (await loadPieces()).filter((piece) => piece.quick);
  const size = (group) => quick.find((piece) => piece.group === group)?.size ?? "";
  return { department: quick[0]?.department ?? "", top: size("tops"), bottom: size("bottoms"), shoe: size("shoes") };
}

export function fillSelect(select, labels, empty) {
  const options = Object.entries(labels).map(([value, label]) => new Option(label, value));
  select.replaceChildren(...(empty ? [new Option(empty, "")] : []), ...options);
}

export function describe(piece) {
  const measures = GROUP_MEASURES[piece.group].filter((key) => piece.measures?.[key])
    .map((key) => `${MEASURES[key]} ${String(piece.measures[key]).replace(".", ",")} cm`);
  return [GROUPS[piece.group], DEPARTMENTS[piece.department], piece.brand, piece.size, ...measures].filter(Boolean).join(" · ");
}
