// Does an item fit? Pure functions without browser APIs, so Node can test them.
//
// The user never enters body measurements. The reference is clothing that already fits ("pieces").
// Three sources, best first: flat measurements in cm, a piece of the same brand, any other piece.
// Everything is compared in "steps": 1 step is about one size. Code is English, the reasons are shown in German.

export const GROUPS = {
  tops: "Oberteil", jackets: "Jacke", bottoms: "Hose / Rock", dresses: "Kleid", shoes: "Schuhe",
};
export const DEPARTMENTS = { women: "Damen", men: "Herren", kids: "Kinder" };
export const MEASURES = {
  width: "Breite Achsel zu Achsel", waist: "Bundbreite", length: "Gesamtlänge", inseam: "Innenbeinlänge",
};
// Which flat measurements matter for a group. The first one decides, the others are only mentioned.
export const GROUP_MEASURES = {
  tops: ["width", "length"], jackets: ["width", "length"], dresses: ["width", "length"],
  bottoms: ["waist", "inseam"], shoes: [],
};

// How much of each unit makes one step. Rules of thumb, not measured: letter sizes are about 8 cm apart in
// circumference, so 4 cm lying flat. At the waist less is noticeable.
const STEP = { width: 4, waist: 2, inches: 1, number: 2, shoe: 0.5, letter: 1 };

// (?<!\p{L}) and (?!\p{L}) are word borders that know umlauts, unlike \b.
const word = (pattern, flags = "iu") => new RegExp(`(?<!\\p{L})(?:${pattern})(?!\\p{L})`, flags);
// Compound words count too: "Sommerkleid", "Jeansjacke". "Kleidung" must not.
const ending = (pattern) => new RegExp(`(?:${pattern})(?!\\p{L})`, "iu");

// Order matters: "Jeansjacke" is a jacket and "Rock-Shirt" a top.
const GROUP_WORDS = [
  ["shoes", ending("schuhe?|sneakers?|stiefel|stiefeletten|sandalen|boots|shoes?|trainers|heels|chaussures|baskets|bottes")],
  ["jackets", ending("(?<!strick)jacken?|mantel|mäntel|blazer|sakkos?|parka|weste|coats?|jackets?|vestes?|manteaux?")],
  ["tops", ending("shirts?|hemd|hemden|pullover|pullis?|sweater|sweatshirts?|hoodies?|blusen?|tops?|tees?|cardigans?|strickjacken?|oberteile?|jumpers?|blouses?|chemises?|pulls?")],
  ["dresses", ending("kleid|kleider|dress|dresses|jumpsuits?|robes?")],
  ["bottoms", ending("hosen?|jeans|shorts|rock|röcke|leggings|chinos?|pants|trousers|skirts?|pantalons?|jupes?")],
];
const DEPARTMENT_WORDS = [
  ["kids", word("kinder|kids|mädchen|jungen|girls|boys|enfants?|baby")],
  ["women", word("damen|women'?s?|femmes?")],
  ["men", word("herren|men'?s?|hommes?")],
];

const firstMatch = (table, text) => table.find(([, pattern]) => pattern.test(text))?.[0] ?? "";

/** Garment group from the breadcrumb (most specific entry first) and then the title; "" if unknown. */
export function detectGroup(breadcrumbs, title) {
  for (const text of [...breadcrumbs].reverse().concat(title)) {
    const group = firstMatch(GROUP_WORDS, text);
    if (group) return group;
  }
  return "";
}

export function detectDepartment(breadcrumbs, title) {
  return firstMatch(DEPARTMENT_WORDS, breadcrumbs.join(" / ")) || firstMatch(DEPARTMENT_WORDS, title);
}

const average = (numbers) => (numbers.length ? numbers.reduce((sum, n) => sum + n, 0) / numbers.length : null);
const toNumber = (text) => Number(text.replace(",", "."));

function letterIndex(letters) {
  const [, digits, xs, base] = letters.toUpperCase().match(/^(\d?)(X*)([SML])$/);
  if (base === "M") return 0;
  const extra = digits ? Number(digits) : xs.length;
  return base === "S" ? -1 - extra : 1 + extra;
}

/** "M / 38 / 10" -> {letter: 0, number: 38}, "W32 L34" -> {inches: 32, legs: 34}. Missing parts are null. */
export function parseSize(text, group) {
  if (group === "shoes") {
    const european = text.match(/(?<!\p{L})EUR?\s?:?\s?(\d{2}(?:[.,]\d)?)/iu)?.[1];
    // "UK 10" is not a small shoe, so only numbers that exist as European sizes count.
    const numbers = (text.match(/(?<![\d.,])\d{2}(?:[.,]\d)?(?!\d)/g) ?? []).map(toNumber).filter((n) => n >= 30 && n <= 52);
    return { shoe: european ? toNumber(european) : numbers[0] ?? null };
  }
  const inches = text.match(/(?<!\p{L})W\s?(\d{2})(?!\d)/iu);
  const legs = text.match(/(?<!\p{L})L\s?(\d{2})(?!\d)/iu);
  // Without the L of "L34" removed, the text would also look like the letter size L.
  const rest = inches ? text.replace(inches[0], " ").replace(legs?.[0] ?? "", " ") : text;
  const letters = rest.match(/(?<![\p{L}\d])(?:\d?X{1,4}[SL]|[SML])(?!\p{L})/giu) ?? [];
  // Below 30 are British or American numbers, which come on top of the European one.
  const numbers = (rest.match(/(?<!\d)\d{2}(?!\d)/g) ?? []).map(Number).filter((n) => n >= 30 && n <= 70);
  return {
    inches: inches ? Number(inches[1]) : null,
    legs: inches && legs ? Number(legs[1]) : null,
    number: average(numbers), // "36/38" lies in between
    letter: average(letters.map(letterIndex)),
  };
}

/**
 * Vinted often lists jeans as "S" while the seller wrote "W30 L36" into the title. Adds that to the size: "S W30 L36".
 * The title wins over the description. Several different sizes in one text are ambiguous and change nothing.
 */
export function completeSize({ size, group, department }, title, description) {
  if (group !== "bottoms" || parseSize(size, group).inches) return size;
  for (const text of [title, description]) {
    const found = [...text.matchAll(/(?<![\p{L}\d])W\s?:?\s?(\d{2})(?!\d)(?:[\s/,x|-]{0,3}L\s?:?\s?(\d{2})(?!\d))?/giu)];
    // "30/36" is waist and length for men. For women "36/38" is a double size.
    if (department === "men") found.push(...text.matchAll(/(?<![\d/.,])(\d{2})\s?\/\s?(\d{2})(?![\d/.,])/g));
    const sizes = new Set(found
      .filter(([, waist, legs]) => waist >= 24 && waist <= 46 && (!legs || (legs >= 26 && legs <= 38)))
      .map(([, waist, legs]) => `W${waist}${legs ? ` L${legs}` : ""}`));
    if (sizes.size === 1) return `${size} ${[...sizes][0]}`.trim();
    if (sizes.size > 1) return size;
  }
  return size;
}

// "Breite Schultern 45 cm" is no chest width.
const OTHER_PART = "schulter|ärmel|saum|unten|bund|hüft|bein|shoulder|sleeve|hem|épaule|manche|bas";
// [measure, words, measured all the way around?], the most specific words of a measure first.
const MEASURE_WORDS = [
  ["width", "brustumfang|oberweite|tour de poitrine", true],
  ["width", "achsel (?:zu|bis) achsel|achselbreite|pit to pit|pit 2 pit|p2p|ptp|aisselle à aisselle", false],
  ["width", "brustbreite|brustweite|brust|chest|bust|poitrine", false],
  ["width", `(?:breite|width|largeur)(?![^\\d\\n,;]{0,30}(?:${OTHER_PART}))`, false],
  ["waist", "taillenumfang|bundumfang|tour de taille", true],
  ["waist", "bundbreite|bundweite|bund|taillenweite|taille|waist", false],
  ["length", "gesamtlänge|rückenlänge|länge|length|longueur", false],
  ["inseam", "innenbeinlänge|innenbein|schrittlänge|inseam|entrejambe", false],
];
const PLAUSIBLE = { width: [25, 75], waist: [25, 60], length: [30, 160], inseam: [40, 100] };

/** Flat measurements in cm that a seller wrote into the description, such as "Brustbreite: 52 cm". */
export function parseMeasures(text) {
  const measures = {};
  // "Maße in cm: Brust 52, Länge 70" names the unit once. Otherwise it is required: "Taille 38" is a French size.
  // A bare "in" is an inch only at the end of a statement, because "52 in Achselhöhe" is German.
  const unit = /(?<!\p{L})in cm(?!\p{L})/iu.test(text) ? "(cm)?" : "(cm|inch(?:es)?|\"|in(?=\\s*(?:$|[.,;:)/x\\n])))";
  for (const [name, names, around] of MEASURE_WORDS) {
    if (measures[name]) continue;
    const [low, high] = PLAUSIBLE[name];
    // The gap may hold "(Achsel zu Achsel): ca." but no comma or line break, which start the next statement.
    const pattern = new RegExp(`(?<!\\p{L})(?:${names})(?!\\p{L})[^\\d\\n,;]{0,30}(\\d{2,3}(?:[.,]\\d+)?)(?!\\d)\\s*${unit}(?!\\p{L})`, "giu");
    for (const match of text.matchAll(pattern)) {
      let value = toNumber(match[1]);
      if (match[2] && !/cm/i.test(match[2])) value *= 2.54;
      // Too wide for a garment lying flat, so the seller measured all the way around without saying so.
      if (around || ((name === "width" || name === "waist") && value > high)) value /= 2;
      if (value >= low && value <= high) {
        measures[name] = Math.round(value * 10) / 10;
        break;
      }
    }
  }
  return measures;
}

export const sameBrand = (a, b) => {
  const plain = (brand) => (brand ?? "").toLowerCase().replace(/[^\p{L}\d]/gu, "");
  return plain(a) !== "" && plain(a) === plain(b);
};
const cm = (value) => `${String(Math.round(value * 10) / 10).replace(".", ",")} cm`;
const name = (piece) => [piece.brand, piece.size].filter(Boolean).join(" ");

/** The step closest to zero. With M at one brand and L at another, everything from M to L counts as fitting. */
function closest(steps) {
  if (Math.min(...steps) <= 0 && Math.max(...steps) >= 0) return 0;
  return steps.reduce((best, step) => (Math.abs(step) < Math.abs(best) ? step : best));
}

/** Steps between two size labels, or null if they share no kind of size ("M" and "W32"). */
function labelSteps(item, piece, group) {
  const [a, b] = [parseSize(item.size, group), parseSize(piece.size, group)];
  for (const kind of ["inches", "shoe", "number", "letter"]) {
    if (a[kind] != null && b[kind] != null) return (a[kind] - b[kind]) / STEP[kind];
  }
  return null;
}

function toVerdict(steps) {
  if (Math.abs(steps) <= 0.5) return "fits";
  if (Math.abs(steps) < 1.5) return steps < 0 ? "small" : "large";
  return steps < 0 ? "tooSmall" : "tooLarge";
}

/** A remark on the length, which never changes the verdict: too long can be hemmed, and taste differs. */
function lengthRemark(item, pieces) {
  const secondary = GROUP_MEASURES[item.group][1];
  let differences = [];
  if (item.measures[secondary]) {
    differences = pieces.filter((p) => p.measures?.[secondary]).map((p) => item.measures[secondary] - p.measures[secondary]);
  }
  if (!differences.length && item.group === "bottoms") {
    const legs = parseSize(item.size, "bottoms").legs;
    const known = pieces.map((p) => parseSize(p.size, "bottoms").legs).filter(Boolean);
    if (legs) differences = known.map((own) => (legs - own) * 2.54);
  }
  if (!differences.length) return [];
  const difference = closest(differences);
  if (Math.abs(difference) < 2) return ["Die Länge passt zu deinen Teilen."];
  return [`Etwa ${cm(Math.abs(difference))} ${difference < 0 ? "kürzer" : "länger"} als deine Teile.`];
}

/**
 * Compare an item {brand, size, group, department, measures} with pieces that fit, which have the same fields.
 * Returns {verdict, basis, reasons, assumed}; basis says what the verdict rests on: measures, brand, label or none.
 * assumed is the department of the pieces if the one of the item is unknown. The verdict only holds if it is the same.
 */
export function assess(item, pieces) {
  const unknown = (reason) => ({ verdict: "unknown", basis: "none", reasons: [reason], assumed: "" });
  if (!item.group) return unknown("Wähle oben aus, was für ein Teil es ist.");
  const label = GROUPS[item.group];
  // A women's M is smaller than a men's M, so labels are only compared within one department.
  const inGroup = pieces.filter((piece) => piece.group === item.group);
  // European shoe sizes are the length of the foot, so there it does not matter.
  const anyDepartment = !item.department || (item.group === "shoes" && item.department !== "kids");
  const sameDepartment = inGroup.filter((piece) => anyDepartment || piece.department === item.department);

  const main = GROUP_MEASURES[item.group][0];
  // Centimetres mean the same everywhere, so here the department does not matter.
  const measured = item.measures[main] ? inGroup.filter((piece) => piece.measures?.[main]) : [];
  if (measured.length) {
    const differences = measured.map((piece) => item.measures[main] - piece.measures[main]);
    const difference = closest(differences);
    const compared = difference === 0 ? "wie bei deinen Teilen"
      : `${cm(Math.abs(difference))} ${difference < 0 ? "schmaler" : "breiter"} als dein nächstes Teil`;
    return {
      verdict: toVerdict(difference / STEP[main]), basis: "measures", assumed: "",
      reasons: [`${MEASURES[main]}: ${cm(item.measures[main])}, ${compared}.`, ...lengthRemark(item, measured)],
    };
  }

  if (!inGroup.length) return unknown(`In deinem Profil fehlt noch ein Teil dieser Art (${label}).`);
  if (!sameDepartment.length) {
    return unknown(`Dein Profil hat nur Teile aus einer anderen Abteilung. ${DEPARTMENTS[item.department]}größen fallen anders aus.`);
  }
  const brandPieces = sameDepartment.filter((piece) => sameBrand(piece.brand, item.brand));
  if (!item.size) {
    const known = (brandPieces.length ? brandPieces : sameDepartment).map(name).join(", ");
    return unknown(`Auf der Seite steht keine Größe. Dir passt: ${known}.`);
  }
  const compare = (candidates) => candidates
    .map((piece) => ({ piece, steps: labelSteps(item, piece, item.group) }))
    .filter(({ steps }) => steps !== null);
  const sameBrandSteps = compare(brandPieces);
  const compared = sameBrandSteps.length ? sameBrandSteps : compare(sameDepartment);
  if (!compared.length) {
    const ask = MEASURES[main] ? ` Frag nach der ${MEASURES[main]}${item.group === "bottoms" ? " oder nach W und L" : ""}.` : "";
    return unknown(`„${item.size}“ lässt sich nicht mit deinen Größen vergleichen (${sameDepartment.map(name).join(", ")}).${ask}`);
  }
  const reasons = [`Größe ${item.size}. Dir passt: ${compared.map(({ piece }) => name(piece)).join(", ")}.`];
  if (item.measures[main]) {
    reasons.push(`${MEASURES[main]} laut Beschreibung: ${cm(item.measures[main])}. Miss ein eigenes Teil, dann vergleiche ich genauer.`);
  }
  const departments = new Set(compared.map(({ piece }) => piece.department));
  const assumed = !item.department && item.group !== "shoes" && departments.size === 1 ? [...departments][0] : "";
  if (assumed) reasons.push(`Gilt nur, wenn es ein ${DEPARTMENTS[assumed]}teil ist. Das steht nicht dabei.`);
  return {
    assumed,
    verdict: toVerdict(closest(compared.map(({ steps }) => steps))), basis: sameBrandSteps.length ? "brand" : "label",
    reasons: [...reasons, ...lengthRemark(item, compared.map(({ piece }) => piece))],
  };
}
