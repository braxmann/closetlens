// Search rounds, fake probability and ranking for the Vinted finder. Pure functions without browser APIs.
import { sameBrand } from "../sizing.js";

const KEYS = "marke|brand|zustand|condition|größe|size";
const PRICE = "(?:€\\s?\\d[\\d.,]*|\\d[\\d.,]*\\s?€)";

/** "1.299,00 €" -> 1299, or null without a number. */
export function parsePrice(text) {
  if (!/\d/.test(text ?? "")) return null;
  const digits = text.replace(/[^\d.,]/g, "");
  // "1.299,00" and "1,299.00": only the last separator can be the decimal one, and only before two digits.
  const [, whole, cents] = digits.match(/^(.*?)(?:[.,](\d{1,2}))?$/);
  return Number(`${whole.replace(/[.,]/g, "")}.${cents ?? 0}`);
}

/**
 * Vinted describes every search result in one line for screen readers:
 * "Detroit Jacket, marke: Carhartt, zustand: Neu, ohne Etikett, größe: M, 129.99 €, 137.19 €"
 * The second price includes the buyer protection fee, so it is the one that is really paid.
 */
export function parseLabel(label) {
  const text = label.replace(/\s+/g, " ").trim();
  const prices = text.match(new RegExp(`(?:, ${PRICE})+$`))?.[0] ?? "";
  const rest = text.slice(0, text.length - prices.length);
  const [title, ...parts] = rest.split(new RegExp(`, (?=(?:${KEYS}): )`, "i"));
  const fields = Object.fromEntries(parts.map((part) => {
    const colon = part.indexOf(": ");
    return [part.slice(0, colon).toLowerCase(), part.slice(colon + 2)];
  }));
  const all = (prices.match(new RegExp(PRICE, "g")) ?? []).map(parsePrice);
  return {
    title,
    brand: fields.marke ?? fields.brand ?? "",
    condition: fields.zustand ?? fields.condition ?? "",
    size: fields["größe"] ?? fields.size ?? "",
    price: all.length ? all.at(-1) : null,
  };
}

// Words that say nothing about which garment it is: fillers, sizes, departments and typical search spam.
const STOPWORDS = new Set((
  "und oder mit von für in der die das den ein eine aus auf am im zu wie neu gut sehr the and with for from of to new very good size " +
  "et de la le les du des en avec pour un une taille neuf il di da con per uomo donna taglia nuovo el los para talla van maat heren dames " +
  "größe groesse gr grösse eu us uk fr it nur ca cm herren damen herrn kinder unisex men mens women womens man woman homme femme " +
  "vintage y2k retro streetwear workwear style look rare selten original authentic authentisch top zustand condition etikett neuwertig getragen " +
  "xxs xs xl xxl xxxl made usa"
).split(" "));

export function words(text) {
  // "t-shirt" stays one word. As "shirt" it would also mean the shirt with buttons.
  const plain = text.normalize("NFKC").toLowerCase().replace(/(?<!\p{L})t[\s-]?shirts?(?!\p{L})/gu, "t-shirt");
  const found = plain.match(/t-shirt|[\p{L}\d]+/gu) ?? [];
  // Two digits and "w32" are sizes. Longer numbers like "501" or "j001" name a model.
  return [...new Set(found)].filter((w) => w.length > 1 && !STOPWORDS.has(w) && !/^(?:[wl]?\d{2}|\dxl)$/.test(w));
}

const clamp = (value) => Math.min(1, Math.max(0, value));
const median = (values) => {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = sorted.length >> 1;
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
};

// Cosine similarity of two photos, measured on 320 studio photos (Fashion Product Images): two garments of the same
// type have a median of 0.63 to 0.66, the same garment in an artificially changed photo 0.92 (5 % are below 0.81).
const LOW = 0.6;
const HIGH = 0.9;

// Assumed picture score of an offer that was not compared with the photo yet. Low, because most offers are something else.
const UNSEEN = 0.1;

/** Some sellers forget the brand field and write the brand into the title. */
export function brandInTitle(brand, title) {
  const plain = (text) => text.toLowerCase().replace(/['’`]/g, "");
  const escaped = plain(brand).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(?<![\\p{L}\\d])${escaped}(?![\\p{L}\\d])`, "u").test(plain(title));
}

/** 0 to 1: is this the garment I am looking for? wanted is {text, brand, photo}, photo says whether there is a picture to compare. */
export function matchScore(item, wanted) {
  const terms = words(wanted.text).filter((term) => !words(wanted.brand).includes(term));
  const title = words(item.title);
  // "jacket" also counts for "jackets", and "jeans" for "jeansjacke".
  const text = terms.length ? terms.filter((term) => title.some((w) => w.startsWith(term) || term.startsWith(w))).length / terms.length : null;
  const seen = item.similarity == null ? UNSEEN : clamp((item.similarity - LOW) / (HIGH - LOW));
  const image = wanted.photo ? seen : null;
  const score = image == null ? text ?? 0.5 : text == null ? image : 0.7 * image + 0.3 * text;
  if (!wanted.brand || sameBrand(item.brand, wanted.brand)) return score;
  return score * (brandInTitle(wanted.brand, item.title) ? 0.9 : 0.3);
}

function conditionScore(condition) {
  const text = condition.toLowerCase();
  if (/neu|new/.test(text)) return /mit|with /.test(text) && !/ohne|without/.test(text) ? 1 : 0.95;
  if (/sehr gut|very good/.test(text)) return 0.85;
  if (/gut|good/.test(text)) return 0.65;
  return text ? 0.35 : 0.6;
}

const FAKE = "repli[ck]as?|repliken|replik|reps?|fakes?|fälschung(?:en)?|imitate?|imitation(?:en|s)?|kopien?|copy|copies|dupes?|contrefaçons?";
// "Kein Fake oder Replika!" proves nothing in either direction, so it is removed before looking for the bad words.
const DENIALS = new RegExp(`(?<!\\p{L})(?:keine?|no|not an?|not|nicht|pas de|ohne)\\s+(?:${FAKE})(?:\\s*(?:,|/|oder|und|noch|or|and|ou|ni)\\s*(?:keine?\\s+)?(?:${FAKE}))*(?!\\p{L})`, "giu");
// Harmless: "Fake Fur", "Imitation Leather", "Kopie der Rechnung", "kein Original Karton".
const MATERIAL = "[\\s-]*(?:fur|pelz|fell|leder|leather|wildleder|suede|taschen|pockets?|layer|pearls?|perlen)";
const PACKAGING = "[\\s-]*(?:schuh)?(?:karton|verpackung|box|schachtel|tüte|etikett|rechnung|beleg|label|tags?)";
const ADMITS = new RegExp(`(?<!\\p{L})(?:1:1|mirror quality|aaa\\+?|not authentic|keine? original(?!${PACKAGING})|(?:${FAKE})(?!${MATERIAL})(?!\\s+(?:der|des|vom|von|meiner|meines)\\s))(?!\\p{L})`, "iu");
// Could also be about a button or the shoe box.
const PARTLY = /(?<!\p{L})(?:nicht (?:im )?original|not original|inspired|inspiriert)(?!\p{L})/iu;
const UNSURE = /(?:nicht sicher|weiß nicht|weiss nicht|keine ahnung|not sure|don'?t know)[^.!\n]{0,30}(?:echt|original|authenti|real|legit)|(?:keine|ohne) (?:garantie|gewähr) (?:auf|für|dass|ob|bezüglich)[^.,!\n]{0,20}(?:echt|original|authenti)/iu;
const PROOF = /(?<!\p{L})(?:rechnung|kaufbelegs?|kassenbons?|kassenzettels?|originalbeleg|receipt|proof of purchase|facture)(?!\p{L})/iu;
const NO_PROOF = /(?:keine?n?|ohne|no|without|nicht mehr)\s+(?:\p{L}+\s+)?(?:rechnung|kaufbeleg|kassenbon|beleg|receipt|proof)|(?:rechnung|beleg)[^.!\n]{0,20}(?:nicht|verloren)/iu;

// Hardly anybody fakes a 15 euro shirt, so a low price means nothing there.
const WORTH_FAKING = 40;

// Starting point before looking at the item: how many offers of such clothes are fakes?
const PRIOR = { valuable: 0.1, cheap: 0.02, unknown: 0.05 };

/**
 * Estimated probability that an item is a fake, as {probability, reasons, checked}.
 *
 * Bayes with odds: start with the prior and multiply by one factor per sign. A factor of 3 means "three times as
 * common among fakes as among genuine items". The signs are treated as independent, which they are not quite.
 *
 * Prior and factors are hand-picked. Nobody has labelled real and fake offers for this, so the number is an
 * estimate to compare items with each other and no measured frequency.
 */
export function fakeProbability(item, typicalPrice) {
  const reasons = [];
  // Without comparable offers a high price still says that faking would pay off. A low one says nothing: it can be
  // a cheap brand or a suspicious bargain.
  const valuable = (typicalPrice ?? item.price ?? 0) >= WORTH_FAKING;
  const prior = valuable ? PRIOR.valuable : typicalPrice == null ? PRIOR.unknown : PRIOR.cheap;
  let odds = prior / (1 - prior);
  const sign = (factor, reason) => { odds *= factor; reasons.push(`${factor > 1 ? "↑" : "↓"} ${reason}`); };
  const { details } = item;
  const text = `${item.title}\n${details?.description ?? ""}`.replace(DENIALS, " ");

  if (ADMITS.test(text)) sign(200, `Im Text steht „${text.match(ADMITS)[0]}“.`);
  else if (PARTLY.test(text)) sign(4, `Im Text steht „${text.match(PARTLY)[0]}“. Frag nach, was gemeint ist.`);
  if (UNSURE.test(text)) sign(8, "Die Person ist sich bei der Echtheit selbst nicht sicher.");

  if (typicalPrice == null) reasons.push("Ohne Preisvergleich, deshalb ungenauer.");
  else if (valuable && item.price != null) {
    const share = item.price / typicalPrice;
    const cheaper = `${Math.round((1 - share) * 100)} % billiger als vergleichbare Teile.`;
    if (share < 0.35) sign(8, cheaper);
    else if (share < 0.55) sign(3, cheaper);
    if (share < 0.55 && conditionScore(item.condition) >= 0.95) sign(1.5, "Neu und trotzdem auffällig billig.");
  }
  if (details) {
    const { rating, reviews, photos } = details;
    if (reviews == null) reasons.push("Bewertungen konnte ich nicht lesen, sieh selbst nach.");
    else if (reviews === 0) sign(2.5, "Die Person hat noch keine Bewertungen.");
    else if (reviews < 5) sign(1.5, `Nur ${reviews} ${reviews === 1 ? "Bewertung" : "Bewertungen"}.`);
    if (rating != null && reviews >= 3 && rating < 4) sign(2.5, `Schlechte Bewertung: ${String(rating).replace(".", ",")} von 5.`);
    if (rating >= 4.7 && reviews >= 50) sign(0.5, `Viele gute Bewertungen (${reviews}).`);
    if (valuable && photos != null && photos <= 2) sign(1.5, `Nur ${photos === 1 ? "ein Foto" : "zwei Fotos"}, frag nach dem Etikett.`);
    if (PROOF.test(text) && !NO_PROOF.test(text)) sign(0.6, "Ein Kaufbeleg wird erwähnt. Lass ihn dir zeigen.");
  }
  return { probability: odds / (1 + odds), reasons, checked: Boolean(details) };
}

/** Steps of five percent, because the estimate is not more precise than that. */
export function describeProbability(probability) {
  const percent = Math.round(probability * 20) * 5;
  if (percent < 5) return "unter 5 %";
  return percent > 90 ? "über 90 %" : `etwa ${percent} %`;
}

/**
 * What comparable items cost, or null with too few of them.
 *
 * Offers from a search with a maximum price (limited) do not count. They would make the usual price look low, and
 * a suspiciously cheap item would no longer stand out.
 */
export function typicalPrice(items, wanted) {
  const prices = items.filter((item) => item.price != null && !item.limited && matchScore(item, wanted) >= 0.5).map((item) => item.price);
  return prices.length >= 8 ? median(prices) : null;
}

/**
 * Score all matching items: {...item, match, fake, total}, best first.
 *
 * total is the value of an item (right garment, condition, price) times the probability that it is genuine.
 * The size is left out on purpose, it is shown and can be filtered separately.
 * sort "price" lists the cheapest first, but only among items that really match.
 */
export function rank(items, wanted, sort = "total") {
  const typical = typicalPrice(items, wanted);
  const matches = items.map((item) => ({ ...item, match: matchScore(item, wanted), fake: fakeProbability(item, typical) }));
  const best = Math.max(0, ...matches.map((item) => item.match));
  const relevant = matches.filter((item) => item.match >= 0.6 * best && item.match > 0);
  const prices = relevant.map((item) => item.price).filter((price) => price != null);
  for (const item of relevant) {
    // Share of comparable items that cost more. An outlier cannot distort it, unlike the distance to the mean.
    const cheapness = item.price == null || prices.length < 2 ? 0.5 : prices.filter((price) => price > item.price).length / (prices.length - 1);
    item.total = (0.6 * item.match + 0.2 * conditionScore(item.condition) + 0.2 * cheapness) * (1 - item.fake.probability);
  }
  const byPrice = (a, b) => (a.price ?? Infinity) - (b.price ?? Infinity) || b.total - a.total;
  return relevant.sort(sort === "price" ? byPrice : (a, b) => b.total - a.total);
}

// The same garment is listed in many languages.
const TRANSLATIONS = [
  ["jacke", "jacket", "veste"], ["hemd", "shirt", "chemise"], ["pullover", "sweater", "pull"], ["hose", "pants", "pantalon"],
  ["kleid", "dress", "robe"], ["rock", "skirt", "jupe"], ["schuhe", "shoes", "chaussures"], ["mantel", "coat", "manteau"],
];

/**
 * The next search, learned from the best matches so far: {query, brand, reason}, or null if there is nothing new to try.
 *
 * Words that are common in the best titles but rare in the others describe the garment ("detroit"). This is called
 * pseudo relevance feedback: nobody marks results as good, the best scores are simply taken as good.
 */
export function nextSearch(items, wanted, used) {
  // Offers that were not compared with the photo yet have nothing to teach.
  const known = wanted.photo ? items.filter((item) => item.similarity != null) : items;
  const sorted = known.map((item) => ({ item, score: matchScore(item, wanted) })).sort((a, b) => b.score - a.score).map(({ item }) => item);
  let top = sorted.slice(0, Math.min(12, Math.ceil(sorted.length / 3)));
  let { brand } = wanted;
  let reason = "";
  let learned = [];

  if (top.length >= 3) {
    if (!brand) {
      const counts = new Map();
      for (const item of top) if (item.brand) counts.set(item.brand, (counts.get(item.brand) ?? 0) + 1);
      const [favourite, count] = [...counts].sort((a, b) => b[1] - a[1])[0] ?? ["", 0];
      if (count >= top.length / 2) {
        brand = favourite;
        reason = `${count} der ${top.length} ähnlichsten Teile sind von ${favourite}.`;
      }
    }
    // Once the brand is known, words from other brands among the best only add noise.
    const branded = top.filter((item) => sameBrand(item.brand, brand));
    if (branded.length >= 3) top = branded;
    const others = sorted.filter((item) => !top.includes(item));
    const share = (list, term) => (list.length ? list.filter((item) => words(item.title).includes(term)).length / list.length : 0);
    learned = [...new Set(top.flatMap((item) => words(item.title)))]
      .filter((term) => !words(brand).includes(term))
      .map((term) => ({ term, inTop: share(top, term), gain: share(top, term) - share(others, term) }))
      .filter(({ inTop, gain }) => inTop >= 0.3 && gain > 0.1)
      .sort((a, b) => b.gain - a.gain || b.inTop - a.inTop)
      .slice(0, 3).map(({ term }) => term);
  }

  const own = words(wanted.text).filter((term) => !words(brand).includes(term));
  const wider = [];
  for (let count = own.length - 1; count >= (brand ? 1 : 2); count -= 1) {
    wider.push({ terms: own.slice(0, count), reason: "Etwas breiter gesucht, mit weniger Wörtern." });
  }
  const translated = [];
  const base = learned.length ? learned : own;
  for (const group of TRANSLATIONS) {
    const present = base.find((term) => group.includes(term)) ?? own.find((term) => group.includes(term));
    if (!present) continue;
    for (const other of group.filter((term) => term !== present)) {
      translated.push({ terms: [...base.filter((term) => term !== present), other], reason: `Dasselbe mit „${other}“, weil viele auf Vinted in anderen Sprachen schreiben.` });
    }
  }
  const options = [];
  if (learned.length) options.push({ terms: learned, reason: `Diese Wörter stehen oft bei den ähnlichsten Teilen: ${learned.join(", ")}.` });
  // With hardly any results the words were too narrow, so widening helps more than translating.
  options.push(...(items.length < 7 ? [...wider, ...translated] : [...translated, ...wider.slice(0, 1)]));

  const key = (query) => words(query).sort().join(" ");
  const tried = new Set(used.map(key));
  for (const option of options) {
    const query = [brand, ...option.terms].filter(Boolean).join(" ");
    if (!tried.has(key(query))) return { query, brand, reason: [reason, option.reason].filter(Boolean).join(" ") };
  }
  return null;
}
