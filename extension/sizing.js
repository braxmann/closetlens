// Does an item fit? Pure functions without browser APIs, so Node can test them.
//
// The main reference is clothing that already fits ("pieces"), because it also says how loose somebody likes it.
// Sources, best first: flat measurements in cm, a piece of the same brand, any other piece with the same kind of size,
// and last the scale in scale.js, which converts between kinds of sizes and also knows body measurements.
// Everything is compared in "steps": 1 step is about one size. Code is English, the reasons are shown in German.
import { bodyRange, girthOf, sizesApart, systemsOf } from "./scale.js";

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
const STEP = { width: 4, waist: 2 };
// How many numbers make one step. Everything that is not listed, such as EU, FR and collar sizes, counts in twos.
const SIZE_STEP = { inches: 1, shoe: 0.5, letter: 1 };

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

// "FR 40", "UK 12-14" and the other way around "40 FR". The second number must be close: "UK 12 / 38" is no range.
const COUNTRY = "DE|EUR?|FR|ES|IT|UK|GB|USA?";
const COUNTRY_SIZES = [
  new RegExp(`(?<!\\p{L})(?<country>${COUNTRY})\\s?:?\\s?(?<from>\\d{1,2})(?!\\d)(?:\\s?[-–/]\\s?(?<to>\\d{1,2})(?!\\d))?`, "iu"),
  new RegExp(`(?<!\\d)(?<from>\\d{1,2})(?:\\s?[-–/]\\s?(?<to>\\d{1,2}))?\\s?\\(?(?<country>${COUNTRY})(?!\\p{L})(?!\\s?:?\\s?\\d)`, "iu"),
];

function countrySize(text) {
  const { country, from, to } = COUNTRY_SIZES.map((pattern) => text.match(pattern)?.groups).find(Boolean) ?? {};
  if (!country || Number(from) > 70) return null; // larger ones are children's sizes
  const isRange = Number(to) > Number(from) && Number(to) - Number(from) <= 6;
  return { country: country.toUpperCase(), numbers: [Number(from), Number(isRange ? to : from)] };
}

/**
 * "M / 38 / 10" -> {letter: 0, numbers: [38, 38]}, "FR 40" -> {numbers: [40, 40], country: "FR"},
 * "W32 L34" -> {inches: 32, legs: 34}. Missing parts are null, an unnamed country is "".
 */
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
  const all = (rest.match(/(?<![\d.,])\d{2}(?![\d.,])/g) ?? []).map(Number).filter((n) => n >= 24 && n <= 70);
  // Next to a European number, one below 30 is the British or American version of it.
  const european = all.filter((n) => n >= 30);
  const bare = european.length ? european : all;
  const named = countrySize(rest);
  return {
    inches: inches ? Number(inches[1]) : null,
    legs: inches && legs ? Number(legs[1]) : null,
    letter: average(letters.map(letterIndex)),
    numbers: named?.numbers ?? (bare.length ? [Math.min(...bare), Math.max(...bare)] : null),
    country: named?.country ?? "",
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

/** Steps between two size labels, or null if they share no kind of size ("M" and "W32", or "38" and "FR 40"). */
function labelSteps(item, piece) {
  const [a, b] = [item, piece].map(({ size }) => systemsOf(parseSize(size, item.group), item.group, piece.department));
  // Letters last: they are the coarsest.
  const shared = Object.keys(a).filter((system) => b[system]).sort((x, y) => (x === "letter") - (y === "letter"))[0];
  return shared ? (average(a[shared]) - average(b[shared])) / (SIZE_STEP[shared] ?? 2) : null;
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

const GIRTH_NAMES = { chest: "Brust", waist: "Taille" };
const span = ([from, to]) => `${Math.round(from)} bis ${Math.round(to)} cm`;

/**
 * Convert the label of the item into cm and compare it with the labels of the pieces and with the body itself.
 * Returns {steps, basis, reasons, department} or null. The most precise reference decides.
 */
function convert(item, pieces, body) {
  const girth = girthOf(item.group);
  const size = parseSize(item.size, item.group);
  const candidates = [];
  const add = (range, department, basis, reason) => {
    const wanted = range && bodyRange(size, item.group, department);
    if (!wanted) return;
    candidates.push({
      steps: sizesApart(wanted, range), width: range[1] - range[0], basis, department,
      reasons: [`„${item.size}“ ist für etwa ${span(wanted)} ${GIRTH_NAMES[girth]} gedacht. ${reason}`],
    });
  };
  for (const piece of pieces) {
    const range = bodyRange(parseSize(piece.size, item.group), item.group, piece.department);
    if (range) add(range, piece.department, "converted", `${name(piece)}, das dir passt, für ${span(range)}.`);
  }
  const own = body?.[girth];
  if (own) {
    // Even a tape is off by a cm or two, and nobody buys clothes to the millimetre.
    const slack = Math.max(own.error, 2);
    const department = item.department || body.department;
    add([own.value - slack, own.value + slack], department, "body", `Du hast ${own.measured ? "" : "geschätzt "}${cm(own.value)}.`);
  }
  if (!candidates.length) return null;
  const finest = Math.min(...candidates.map(({ width }) => width));
  // Several pieces of the same precision make a range, like everywhere else.
  const best = candidates.filter(({ width }) => width <= finest + 0.1);
  const steps = closest(best.map((candidate) => candidate.steps));
  return { ...best.reduce((a, b) => (Math.abs(b.steps - steps) < Math.abs(a.steps - steps) ? b : a)), steps };
}

/**
 * Compare an item {brand, size, group, department, measures} with pieces that fit, which have the same fields.
 * body is optional: {department, chest: {value, error, measured}, waist: {...}} in cm.
 * Returns {verdict, basis, reasons, assumed}; basis says what the verdict rests on: measures, brand, label, converted,
 * body or none. assumed is the department of the pieces if the one of the item is unknown. The verdict only holds if
 * it is the same.
 */
export function assess(item, pieces, body = null) {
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

  const onlyFor = (department) => {
    const assumed = !item.department && item.group !== "shoes" ? department : "";
    return { assumed, remark: assumed ? [`Gilt nur, wenn es ein ${DEPARTMENTS[assumed]}teil ist. Das steht nicht dabei.`] : [] };
  };
  const converted = item.size ? convert(item, sameDepartment, body) : null;
  const viaScale = converted && (() => {
    const { assumed, remark } = onlyFor(converted.department);
    return {
      verdict: toVerdict(converted.steps), basis: converted.basis, assumed,
      reasons: [...converted.reasons, ...remark, ...lengthRemark(item, sameDepartment)],
    };
  })();
  if (!sameDepartment.length && viaScale) return viaScale;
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
    .map((piece) => ({ piece, steps: labelSteps(item, piece) }))
    .filter(({ steps }) => steps !== null);
  const sameBrandSteps = compare(brandPieces);
  const compared = sameBrandSteps.length ? sameBrandSteps : compare(sameDepartment);
  if (!compared.length && viaScale) return viaScale;
  if (!compared.length) {
    const ask = MEASURES[main] ? ` Frag nach der ${MEASURES[main]}${item.group === "bottoms" ? " oder nach W und L" : ""}.` : "";
    return unknown(`„${item.size}“ lässt sich nicht mit deinen Größen vergleichen (${sameDepartment.map(name).join(", ")}).${ask}`);
  }
  const reasons = [`Größe ${item.size}. Dir passt: ${compared.map(({ piece }) => name(piece)).join(", ")}.`];
  if (item.measures[main]) {
    reasons.push(`${MEASURES[main]} laut Beschreibung: ${cm(item.measures[main])}. Miss ein eigenes Teil, dann vergleiche ich genauer.`);
  }
  const departments = new Set(compared.map(({ piece }) => piece.department));
  const { assumed, remark } = onlyFor(departments.size === 1 ? [...departments][0] : "");
  reasons.push(...remark);
  return {
    assumed,
    verdict: toVerdict(closest(compared.map(({ steps }) => steps))), basis: sameBrandSteps.length ? "brand" : "label",
    reasons: [...reasons, ...lengthRemark(item, compared.map(({ piece }) => piece))],
  };
}
