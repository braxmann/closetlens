// One offer in the list of results.
import { DEPARTMENTS } from "../sizing.js";
import { describeProbability } from "./ranking.js";

const VERDICTS = {
  fits: "passt wahrscheinlich", small: "eher zu klein", large: "eher zu groß", tooSmall: "zu klein", tooLarge: "zu groß", unknown: "unklar",
};
const euros = (price) => `${price.toFixed(2).replace(".", ",")} €`;

// textContent only: titles and descriptions are written by strangers.
function element(tag, text, properties = {}) {
  const node = Object.assign(document.createElement(tag), properties);
  if (text) node.textContent = text;
  return node;
}

/** The picture, or an empty box that is replaced as soon as loadPreview() has one. */
function picture({ preview }, loadPreview) {
  if (preview) return element("img", "", { alt: "", src: preview });
  const box = element("div", "", { className: "no-image" });
  loadPreview().then((loaded) => {
    if (loaded && box.isConnected) box.replaceWith(element("img", "", { alt: "", src: loaded }));
  });
  return box;
}

function explanation({ fake, match, tried }, { open, onToggle }) {
  const details = element("details", "", { open });
  details.addEventListener("toggle", () => onToggle(details.open));
  details.append(element("summary", fake.checked ? "Warum?" : "Warum? (vorläufig)"));
  if (!fake.checked) details.append(element("p", tried ? "Die Anzeige ließ sich nicht lesen." : "Beschreibung und Bewertungen sind noch nicht gelesen."));
  details.append(...fake.reasons.map((reason) => element("p", reason)));
  details.append(element("p", `Übereinstimmung mit deiner Suche: ${Math.round(match * 100)} %.`));
  return details;
}

/**
 * item comes from rank(). The other values are
 *   tip: text above the best offer or "", fit: result of assess() plus size, hasProfile: whether the user entered sizes,
 *   open: whether the explanation is open, busy: whether a search is running,
 *   loadPreview() -> address of the picture or null, onToggle(open), onCheck()
 */
export function offerCard(item, { tip, fit, hasProfile, open, busy, loadPreview, onToggle, onCheck }) {
  const row = element("li");
  if (tip) row.append(element("span", tip, { className: "tip" }));
  row.append(
    picture(item, loadPreview),
    element("a", item.title, { href: item.url, target: "_blank", rel: "noreferrer" }),
    element("span", item.price === null ? "Preis unbekannt" : euros(item.price), { className: "price", title: "mit Käuferschutz, ohne Versand" }),
    element("span", [item.brand, item.condition].filter(Boolean).join(" · ")),
  );
  const verdict = hasProfile ? `: ${VERDICTS[fit.verdict]}${fit.assumed ? `, falls ${DEPARTMENTS[fit.assumed]}` : ""}` : "";
  row.append(element("span", `Größe ${fit.size || "fehlt"}${verdict}`));

  const { probability, checked } = item.fake;
  const meter = element("meter", "", { min: 0, max: 1, low: 0.25, high: 0.5, optimum: 0, value: probability });
  meter.setAttribute("aria-hidden", "true"); // the line above says the same
  row.append(element("strong", `Fake-Wahrscheinlichkeit: ${describeProbability(probability)}`), meter, explanation(item, { open, onToggle }));
  if (!checked) {
    const check = element("button", "Anzeige prüfen", { type: "button", className: "quiet", disabled: busy });
    check.addEventListener("click", onCheck);
    row.append(check);
  }
  return row;
}
