import assert from "node:assert/strict";
import { test } from "node:test";

import { describeProbability, fakeProbability, matchScore, nextSearch, parseLabel, rank, typicalPrice, words } from "../finder/ranking.js";

const offer = (title, price = 120, extra = {}) => ({
  id: title + price, title, brand: "Carhartt", condition: "Sehr gut", size: "M", price, ...extra,
});
const wanted = { text: "detroit jacket", brand: "Carhartt" };

test("result labels in German and English", () => {
  assert.deepEqual(parseLabel("Detroit Jacket, navy, marke: Carhartt, zustand: Neu, ohne Etikett, größe: S, 150.00 €, 158.20 €"),
    { title: "Detroit Jacket, navy", brand: "Carhartt", condition: "Neu, ohne Etikett", size: "S", price: 158.2 });
  assert.deepEqual(parseLabel("Jeans, brand: Levi's, condition: Very good, size: W32, €20.00, €21.70"),
    { title: "Jeans", brand: "Levi's", condition: "Very good", size: "W32", price: 21.7 });
  const partial = parseLabel("Schuhe\nblau, zustand: Gut, größe: 42,5, 1.299,00 €, 1.364,65 €");
  assert.deepEqual(partial, { title: "Schuhe blau", brand: "", condition: "Gut", size: "42,5", price: 1364.65 });
  assert.equal(parseLabel("Nur ein Titel").price, null);
});

test("words drop sizes and spam but keep model numbers", () => {
  assert.deepEqual(words("Vintage Levi's 501 Jeans W32 L34 Größe 48 Herren"), ["levi", "501", "jeans"]);
});

test("picture, words and brand make the match", () => {
  assert.equal(matchScore(offer("Detroit Jacket"), wanted), 1);
  assert.ok(matchScore(offer("Detroit Jacket", 120, { brand: "Zara" }), wanted) < 0.4);
  assert.ok(matchScore(offer("Carhartt Detroit Jacket", 120, { brand: "" }), wanted) > 0.8);
  const photo = { ...wanted, photo: true };
  const same = matchScore(offer("Jacke", 1, { similarity: 0.92 }), photo);
  const different = matchScore(offer("Jacke", 1, { similarity: 0.63 }), photo);
  assert.ok(same > 0.8 && different < 0.3, "another jacket is not the same jacket");
});

const good = { description: "", reviews: 20, rating: 4.9, photos: 6 };
const fake = (price, details, typical = 120, extra = {}) =>
  fakeProbability(offer("Jacke", price, { ...extra, details: details && { ...good, ...details } }), typical).probability;
const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 0.005, `${actual} is not about ${expected}`);

test("the probability starts at the prior and moves with the signs", () => {
  near(fake(120), 0.1);
  near(fake(12, null, 12), 0.02);
  near(fake(30), 0.471); // odds 1/9 * 8
  near(fake(30, { reviews: 0, rating: null, photos: 1 }), 0.769); // * 2.5 * 1.5
  near(fake(110, { reviews: 200 }), 0.053); // * 0.5
  near(fake(3, null, 12), 0.02); // cheap clothes are not worth faking
  near(fake(30, null, null), 0.05); // without a typical price nobody knows whether 30 € is suspicious
  near(fake(120, null, null), 0.1); // but an expensive item is still worth faking
});

test("the text counts, a denial does not", () => {
  const text = (description) => fake(120, { description });
  assert.ok(text("Super 1:1 Qualität") > 0.9);
  assert.ok(text("Das ist eine Replika") > 0.9);
  near(text("Kein Fake, 100 % original"), 0.1);
  near(text("Schöne Jacke, repariert"), 0.1);
  near(text("Kragen aus Fake Fur, Kopie der Rechnung liegt bei"), 0.0625);
  near(text("Leider keine Rechnung mehr"), 0.1);
  near(text("Der Karton ist nicht original"), 0.308);
  near(text("Bin mir nicht sicher, ob sie original ist"), 0.471);
  near(text("Keine Garantie für die Echtheit"), 0.471);
  for (const harmless of [
    "Keine Imitation", "Kein Fake oder Replika", "Keine Kopie, kein Fake", "Privatverkauf, keine Garantie, original Carhartt",
    "Leider kein Original Karton dabei", "Keine Originalverpackung",
  ]) near(text(harmless), 0.1);
  near(text("Kopie des Kassenbons liegt bei"), 0.0625);
});

test("unreadable reviews are said, not guessed", () => {
  const result = fakeProbability(offer("Jacke", 120, { details: { description: "", reviews: null, rating: null, photos: null } }), 120);
  near(result.probability, 0.1);
  assert.match(result.reasons.join(" "), /nicht lesen/);
});

test("the shown number is not more precise than the estimate", () => {
  assert.deepEqual([0.02, 0.1, 0.471, 0.95, 0.999].map(describeProbability),
    ["unter 5 %", "etwa 10 %", "etwa 45 %", "über 90 %", "über 90 %"]);
});

const market = [100, 110, 115, 120, 125, 130, 140, 150].map((price) => offer("Detroit Jacket", price));

test("the ranking weighs all factors", () => {
  const results = rank([
    ...market, offer("Detroit Jacket", 20, { details: { description: "", reviews: 0, rating: null, photos: 1 } }),
    offer("Detroit Jacket", 90, { condition: "Zufriedenstellend" }), offer("Mütze", 10),
  ], wanted);
  assert.equal(results[0].price, 100, "the worn one is cheaper but not the best overall");
  assert.equal(results.at(-1).price, 20, "a probable fake stays in the list, at the end");
  assert.ok(!results.some((item) => item.title === "Mütze"));
});

test("best price sorts matching items only", () => {
  const results = rank([...market, offer("Mütze", 5)], wanted, "price");
  assert.deepEqual(results.map((item) => item.price), [100, 110, 115, 120, 125, 130, 140, 150]);
});

test("typical price needs enough items", () => {
  assert.equal(typicalPrice(market.slice(0, 5), wanted), null);
});

test("the next round learns brand and words from the most similar pictures", () => {
  const items = [
    ...["Detroit Jacket Carhartt", "Carhartt WIP Detroit braun", "Detroit Jacke", "Carhartt Detroit"].map((t) => offer(t, 120, { similarity: 0.88 })),
    ...Array.from({ length: 10 }, (_, i) => offer(`Jacke braun ${i}00`, 30, { brand: "Zara", similarity: 0.55 })),
  ];
  const next = nextSearch(items, { text: "jacke braun", brand: "", photo: true }, ["jacke braun"]);
  assert.equal(next.brand, "Carhartt");
  assert.match(next.query, /^Carhartt detroit/);
  assert.match(next.reason, /Carhartt/);
});

test("other brands among the best do not add words", () => {
  const items = [
    ...Array.from({ length: 5 }, (_, i) => offer(`Board Shirt ${i}00`, 60, { brand: "Pendleton", similarity: 0.85 })),
    ...Array.from({ length: 4 }, (_, i) => offer(`Pullover grau ${i}00`, 20, { brand: "H&M", similarity: 0.84 })),
    ...Array.from({ length: 20 }, (_, i) => offer(`Schuhe ${i}00`, 20, { brand: "Clarks", similarity: 0.5 })),
  ];
  const next = nextSearch(items, { text: "hemd rot", brand: "", photo: true }, ["hemd rot"]);
  assert.equal(next.brand, "Pendleton");
  assert.ok(!/pullover|grau/.test(next.query), next.query);
});

test("searches are never repeated and end at some point", () => {
  const used = ["Carhartt detroit jacket"];
  for (let round = 0; round < 10; round += 1) {
    const next = nextSearch(market, wanted, used);
    if (!next) break;
    assert.ok(!used.includes(next.query), next.query);
    used.push(next.query);
  }
  assert.ok(used.length > 1 && used.length < 8, used.join(" | "));
});

test("an offer nobody looked at does not beat the same garment", () => {
  const look = { text: "jacke schwarz", brand: "", photo: true };
  const [first] = rank([offer("Jacke schwarz", 50), offer("Jacke schwarz", 60, { similarity: 0.85 })], look);
  assert.equal(first.price, 60);
  assert.equal(nextSearch(Array.from({ length: 30 }, (_, i) => offer("Detroit Jacke", 100 + i)), look, ["jacke schwarz"]).brand, "",
    "and it teaches nothing");
});

test("a maximum price does not make cheap offers look normal", () => {
  const cheap = Array.from({ length: 10 }, (_, i) => offer("Detroit Jacket", 30 + i, { limited: true }));
  assert.equal(typicalPrice([...market, ...cheap], wanted), 122.5);
  assert.equal(typicalPrice(cheap, wanted), null);
});

test("brands made of single letters are compared too", () => {
  const look = { text: "jacke schwarz", brand: "H&M" };
  assert.ok(matchScore(offer("Jacke schwarz", 9, { brand: "Zara" }), look) < 0.4);
  assert.ok(matchScore(offer("H&M Jacke schwarz", 9, { brand: "" }), look) > 0.8);
  assert.equal(matchScore(offer("Jacke schwarz", 9, { brand: "h&m" }), look), 1);
});

test("a t-shirt is not translated as a dress shirt", () => {
  assert.deepEqual(words("T-Shirts schwarz"), ["t-shirt", "schwarz"]);
  const items = Array.from({ length: 12 }, (_, i) => offer("T-Shirt schwarz", 10 + i, { brand: `Marke ${i}` }));
  const used = ["t-shirt schwarz"];
  for (let next = nextSearch(items, { text: used[0], brand: "" }, used); next; next = nextSearch(items, { text: used[0], brand: "" }, used)) used.push(next.query);
  assert.ok(!used.some((query) => /hemd|chemise/.test(query)), used.join(" | "));
});

test("a search with few results is widened", () => {
  const next = nextSearch([], { text: "detroit jacket braun gefüttert", brand: "Carhartt" }, ["Carhartt detroit jacket braun gefüttert"]);
  assert.equal(next.query, "Carhartt detroit jacket braun");
});
