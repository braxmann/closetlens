import assert from "node:assert/strict";
import { test } from "node:test";

import { assess, completeSize, detectDepartment, detectGroup, parseMeasures, parseSize } from "../sizing.js";

const piece = (size, extra = {}) => ({ group: "tops", department: "men", brand: "H&M", size, measures: {}, ...extra });
const item = (size, extra = {}) => ({ group: "tops", department: "men", brand: "Zara", size, measures: {}, ...extra });
const verdict = (...args) => assess(...args).verdict;

test("size labels are split into their parts", () => {
  assert.deepEqual(parseSize("M / 38 / 10", "tops"), { inches: null, legs: null, number: 38, letter: 0 });
  assert.deepEqual(parseSize("W32 L34", "bottoms"), { inches: 32, legs: 34, number: null, letter: null });
  assert.deepEqual(parseSize("W 32", "bottoms"), { inches: 32, legs: null, number: null, letter: null });
  assert.equal(parseSize("36/38", "tops").number, 37);
  assert.equal(parseSize("42,5", "shoes").shoe, 42.5);
  assert.equal(parseSize("Einheitsgröße", "tops").letter, null);
});

test("letter sizes are in order", () => {
  const order = ["3XS", "XXS", "XS", "S", "M", "L", "XL", "2XL", "XXXL", "4XL"];
  assert.deepEqual(order.map((size) => parseSize(size, "tops").letter), [-4, -3, -2, -1, 0, 1, 2, 3, 4, 5]);
  assert.equal(parseSize("xxl", "tops").letter, parseSize("2XL", "tops").letter);
});

test("W and L from the title complete a letter size", () => {
  const complete = (title, description = "", extra = {}) =>
    completeSize({ size: "S", group: "bottoms", department: "men", ...extra }, title, description);
  assert.equal(complete("Levi’s 501 Jeans – W30 L36"), "S W30 L36");
  assert.equal(complete("Jeans w30/l36"), "S W30 L36");
  assert.equal(complete("Jeans 30/36"), "S W30 L36");
  assert.equal(complete("Jeans", "Größe W 30, passt gut"), "S W30");
  assert.equal(complete("Jeans W30", "Ich trage sonst W32"), "S W30");
  assert.equal(complete("Jeans", "W30 oder W32, ich weiß es nicht"), "S");
  assert.equal(complete("Jeans 36/38", "", { department: "women" }), "S");
  assert.equal(complete("Jeans 501 vom 12/24"), "S");
  assert.equal(complete("Jeans W30", "", { size: "W32" }), "W32");
  assert.equal(complete("Hemd W30", "", { group: "tops" }), "S");
  assert.deepEqual(parseSize("S W30 L36", "bottoms"), { inches: 30, legs: 36, number: null, letter: -1 });
});

test("group and department come from the breadcrumb, then the title", () => {
  assert.equal(detectGroup(["Damen", "Kleidung", "Kleider", "Sommerkleider"], ""), "dresses");
  assert.equal(detectGroup(["Herren", "Kleidung"], "Jeansjacke von Levi's"), "jackets");
  assert.equal(detectGroup(["Herren", "Kleidung"], "Schöne Kleidung"), "");
  assert.equal(detectGroup(["Herren", "Kleidung", "Hosen", "Jeans"], "Passt zu T-Shirt"), "bottoms");
  assert.equal(detectGroup([], "Strickjacke beige"), "tops");
  assert.equal(detectDepartment(["Women", "Clothing"], ""), "women");
  assert.equal(detectDepartment(["Men", "Clothing"], ""), "men");
  assert.equal(detectDepartment([], "Jeans"), "");
});

test("measurements are found in typical descriptions", () => {
  assert.deepEqual(parseMeasures("Brustbreite: 52 cm, Länge: 70,5cm"), { width: 52, length: 70.5 });
  assert.deepEqual(parseMeasures("Breite (Achsel zu Achsel) ca. 55 cm\nÄrmellänge 60 cm"), { width: 55 });
  assert.deepEqual(parseMeasures("Pit to pit 21 inch, length 27 inches"), { width: 53.3, length: 68.6 });
  assert.deepEqual(parseMeasures("Maße in cm: Bundbreite 41, Innenbeinlänge 80"), { waist: 41, inseam: 80 });
});

test("a circumference is turned into a flat width", () => {
  assert.deepEqual(parseMeasures("Brustumfang 104 cm"), { width: 52 });
  assert.deepEqual(parseMeasures("Bundweite 82 cm"), { waist: 41 });
});

test("numbers that are no measurements are ignored", () => {
  assert.deepEqual(parseMeasures("Taille 38, je mesure 180 cm"), {});
  assert.deepEqual(parseMeasures("Ich bin 180 cm groß und trage M. Preis 25 Euro"), {});
  assert.deepEqual(parseMeasures(""), {});
});

test("labels decide without measurements", () => {
  const mine = [piece("M")];
  assert.deepEqual(["XS", "S", "M", "L", "XL"].map((size) => verdict(item(size), mine)),
    ["tooSmall", "small", "fits", "large", "tooLarge"]);
  assert.equal(assess(item("M"), mine).basis, "label");
});

test("different sizes at different brands make a range", () => {
  const mine = [piece("M"), piece("L", { brand: "Asos" })];
  assert.deepEqual(["S", "M", "L", "XL"].map((size) => verdict(item(size), mine)), ["small", "fits", "fits", "large"]);
});

test("the same brand beats the range", () => {
  const mine = [piece("M"), piece("L", { brand: "ZARA" })];
  assert.equal(verdict(item("M"), mine), "small");
  assert.equal(assess(item("M"), mine).basis, "brand");
});

test("the same brand without a comparable size falls back to the other pieces", () => {
  assert.equal(assess(item("M"), [piece("M"), piece("48", { brand: "Zara" })]).basis, "label");
});

test("measurements beat the label", () => {
  const mine = [piece("M", { measures: { width: 52, length: 70 } })];
  const wide = assess(item("M", { measures: { width: 60, length: 78 } }), mine);
  assert.equal(wide.verdict, "tooLarge");
  assert.equal(wide.basis, "measures");
  assert.match(wide.reasons.join(" "), /8 cm breiter.*8 cm länger/);
  assert.equal(verdict(item("L", { measures: { width: 53 } }), mine), "fits");
});

test("trousers use inches and mention the leg length", () => {
  const mine = [piece("W32 L34", { group: "bottoms", brand: "Levi's" })];
  const shorter = assess(item("W32 L30", { group: "bottoms" }), mine);
  assert.equal(shorter.verdict, "fits");
  assert.match(shorter.reasons.join(" "), /10,2 cm kürzer/);
  assert.equal(verdict(item("W33", { group: "bottoms" }), mine), "large");
  assert.equal(verdict(item("W28", { group: "bottoms" }), mine), "tooSmall");
});

test("shoes compare in half sizes", () => {
  const mine = [piece("43", { group: "shoes" })];
  assert.equal(verdict(item("43", { group: "shoes" }), mine), "fits");
  assert.equal(verdict(item("42,5", { group: "shoes" }), mine), "small");
  assert.equal(verdict(item("45", { group: "shoes" }), mine), "tooLarge");
});

test("no guess without a basis", () => {
  assert.equal(verdict(item("M"), []), "unknown");
  assert.equal(verdict(item("M", { group: "" }), [piece("M")]), "unknown");
  assert.equal(verdict(item("M", { department: "women" }), [piece("M")]), "unknown");
  assert.equal(verdict(item("M", { department: "kids" }), [piece("M")]), "unknown");
  assert.equal(verdict(item("W32"), [piece("M")]), "unknown");
  assert.match(assess(item("", { brand: "h&m" }), [piece("M")]).reasons[0], /Dir passt: H&M M/);
});

test("a word for circumference always means all the way around", () => {
  assert.deepEqual(parseMeasures("Taillenumfang 60 cm"), { waist: 30 });
  assert.deepEqual(parseMeasures("Brustumfang 74 cm"), { width: 37 });
});

test("shoulders and hem are no chest width, and later matches still count", () => {
  assert.deepEqual(parseMeasures("Breite Schultern 45 cm, Brust 52 cm"), { width: 52 });
  assert.deepEqual(parseMeasures("Breite unten 50 cm"), {});
  assert.deepEqual(parseMeasures("Breite 48 cm am Saum, Achsel zu Achsel 55 cm"), { width: 55 });
});

test("the German word in is no inch", () => {
  assert.deepEqual(parseMeasures("Maße in cm: Breite 52 in Achselhöhe, Länge 70"), { width: 52, length: 70 });
  assert.deepEqual(parseMeasures("Breite 52 in Achselhöhe"), {});
  assert.deepEqual(parseMeasures("chest 21 in, length 27 in"), { width: 53.3, length: 68.6 });
});

test("British shoe sizes are not read as European ones", () => {
  assert.equal(parseSize("UK 10 / EU 44", "shoes").shoe, 44);
  assert.equal(parseSize("UK 10", "shoes").shoe, null);
  assert.equal(parseSize("44", "shoes").shoe, 44);
});

test("an unknown department is said", () => {
  const result = assess(item("M", { department: "" }), [piece("M")]);
  assert.equal(result.verdict, "fits");
  assert.equal(result.assumed, "men");
  assert.match(result.reasons.join(" "), /nur, wenn es ein Herrenteil/);
  assert.equal(assess(item("M"), [piece("M")]).assumed, "");
  assert.equal(verdict(item("43", { group: "shoes", department: "women" }), [piece("43", { group: "shoes" })]), "fits");
});
