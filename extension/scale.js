// One scale for all sizes: the body girth in cm that a label is made for. Pure functions, so Node can test them.
//
// "M", "FR 40" and "W29" cannot be compared with each other, but each one stands for a range of chests or waists.
// The tables are rounded averages of the body charts of 14 brands (Zara, H&M, Mango, ASOS, Nike, Adidas, Levi's ...),
// 5 to 11 per table, collected by github.com/rustykuntz/womens-dress-size-chart-2026 (CC0) and
// github.com/MoMalley254/clothes-size-converter (ISC).
// Brands differ by several cm, so a label is always a range and never one number.

/** Read a table at any position. Between two entries on a straight line, beyond the ends with the last step. */
const table = (start, step, values) => (position) => {
  const index = (position - start) / step;
  const left = Math.min(Math.max(Math.floor(index), 0), values.length - 2);
  return values[left] + (index - left) * (values[left + 1] - values[left]);
};

// Letters count from M = 0, so the tables start at XXS = -3. Women's numbers are European ones from 32.
const GIRTHS = {
  women: {
    chest: { letter: table(-3, 1, [76, 81, 86.5, 92.5, 98.5, 105.5, 115]), EU: table(32, 2, [78, 81, 85, 89, 94, 99, 103.5, 108, 112, 118, 124]) },
    waist: { letter: table(-3, 1, [59, 63, 68.5, 74, 80.5, 87.5, 99]), EU: table(32, 2, [59, 62.5, 66, 70.5, 75, 80, 84.5, 89, 94, 100, 106]) },
  },
  men: {
    // A men's 50 is made for 100 cm around the chest.
    chest: { letter: table(-3, 1, [76, 84, 91, 98, 105.5, 113.5, 124]), EU: (number) => 2 * number },
    // Trousers in 50 are W34, 48 are W32. Men wear them a little tighter than the waist they are made for.
    waist: { letter: table(-3, 1, [62.5, 70, 77, 84.5, 92.5, 101.5, 112]), EU: (number) => (number - 16) * 2.54 + 1.2 },
  },
};
// Brands call bodies up to 5 cm apart "M".
const LETTER_SPREAD = 5;

// How far the numbers of a country lie from the European ones. For women, sources disagree by one size: a German 38 is
// a French 40 in German tables and a French 38 in the charts of international brands. So both count: [smaller, larger].
const OFFSETS = {
  women: { FR: [-2, 0], IT: [-6, -4], UK: [26, 28], US: [30, 32] },
  men: { UK: [10, 10], FR: [6, 6] },
};

/** Which girth decides for a garment group, or "" where cm around the body do not help. */
export const girthOf = (group) => ({ tops: "chest", jackets: "chest", dresses: "chest", bottoms: "waist" })[group] ?? "";

/**
 * The ways a label states its size, as {system: [from, to]}. Labels of the same system can be compared directly.
 * size comes from parseSize(). Which system a bare number belongs to depends on what it is written on.
 */
export function systemsOf(size, group, department) {
  const systems = {};
  if (size.shoe != null) return { shoe: [size.shoe, size.shoe] };
  if (size.inches != null) systems.inches = [size.inches, size.inches];
  if (size.letter != null) systems.letter = [size.letter, size.letter];
  if (!size.numbers) return systems;

  const [from, to] = size.numbers;
  let country = { GB: "UK", ES: "FR", USA: "US", EUR: "EU", DE: "EU" }[size.country] ?? size.country;
  const trousers = group === "bottoms";
  if (department === "men") {
    // Italy uses the German numbers for men, France does so except for trousers.
    if (country === "IT" || (country === "FR" && !trousers)) country = "EU";
    // British and American men's sizes are inches: around the waist for trousers, around the chest for the rest.
    if (country === "US") country = "UK";
    if (country === "UK" && trousers) country = "inches";
    if (!country && trousers) country = from < 40 ? "inches" : from >= 44 ? "EU" : "unclear"; // W40 or a French 42?
    // Shirts state the collar in cm. A 44 could be a wide collar (XL) or a small European size (XS).
    if (!country && group === "tops") country = from <= 43 ? "collar" : from > 46 ? "EU" : "unclear";
    if (!country && group === "jackets" && from < 44) country = "unclear"; // European or British?
  } else if (trousers && from >= 24 && ((!country && (from < 32 || from === 33)) || country === "US")) {
    country = "inches";
  }
  if (!country && from < 30) country = "unclear"; // a British or American number without its country
  if (country === "inches") systems.inches ??= [from, from]; // the second number of "32/34" is the length
  else if (country !== "unclear") systems[country || "EU"] = [from, to];
  return systems;
}

function range(system, [from, to], girth, department) {
  const { letter, EU } = GIRTHS[department][girth];
  if (system === "letter") return [letter(from) - LETTER_SPREAD, letter(to) + LETTER_SPREAD];
  // Men's collars come in pairs: 39/40 is M, 41/42 is L.
  if (system === "collar") return girth === "chest" ? [letter((from - 40.5) / 2) - 1, letter((to - 38.5) / 2) + 1] : null;
  if (system === "inches") {
    if (girth !== "waist") return null;
    return department === "men" ? [from * 2.54, from * 2.54 + 2.5] : [from * 2.54 - 1.3, from * 2.54 + 1.3];
  }
  if (system === "EU") return [EU(from - 1), EU(to + 1)];
  const offset = OFFSETS[department][system];
  return offset ? [EU(from + offset[0] - 1), EU(to + offset[1] + 1)] : null;
}

/** The body girth in cm that a label is made for, as [from, to]. If it states several sizes, the most precise one. */
export function bodyRange(size, group, department) {
  const girth = girthOf(group);
  if (!girth || !GIRTHS[department]) return null;
  return Object.entries(systemsOf(size, group, department))
    .map(([system, values]) => range(system, values, girth, department))
    .filter(Boolean)
    .sort((a, b) => (a[1] - a[0]) - (b[1] - b[0]))[0] ?? null;
}

/** How many sizes range a is larger than range b. One size is the average width of both, so vague labels move less. */
export function sizesApart(a, b) {
  const middle = ([from, to]) => (from + to) / 2;
  const width = ([from, to]) => to - from;
  return (middle(a) - middle(b)) / ((width(a) + width(b)) / 2);
}
