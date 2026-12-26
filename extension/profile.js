import { DEPARTMENTS, GROUP_MEASURES, GROUPS, MEASURES } from "./sizing.js";

// storage.local stays on this computer. storage.sync would copy the profile to the Google account.
export async function loadPieces() {
  return (await chrome.storage.local.get({ pieces: [] })).pieces;
}

export async function savePieces(pieces) {
  await chrome.storage.local.set({ pieces });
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
