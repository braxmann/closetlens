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
