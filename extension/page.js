/**
 * Read the open item page. Chrome copies this function into the page, so it must not use anything from outside.
 *
 * It only reads what the page already shows and sends no requests. Vinted may change its markup at any time,
 * so every field has several sources, down to the visible text, and the popup lets the user correct all of them.
 */
export function readPage() {
  const clean = (text) => (text ?? "").replace(/[ \t\u00a0]+/g, " ").trim();
  const select = (...selectors) => {
    for (const selector of selectors) {
      const text = clean(document.querySelector(selector)?.innerText);
      if (text) return text;
    }
    return "";
  };
  // Without buttons: a "size info" button inside the field would otherwise become part of the size.
  const field = (...selectors) => {
    for (const selector of selectors) {
      const copy = document.querySelector(selector)?.cloneNode(true);
      copy?.querySelectorAll("button, [role=button], svg").forEach((part) => part.remove());
      const text = clean(copy?.textContent);
      if (text) return text;
    }
    return "";
  };
  const lines = document.body.innerText.split(/[\n\t]/).map(clean).filter(Boolean);
  // The visible text has the label and its value on neighbouring lines: "Größe", "M / 38 / 10".
  const afterLabel = (...labels) => {
    const index = lines.findIndex((line) => labels.includes(line.replace(/:$/, "").toLowerCase()));
    return index < 0 ? "" : lines[index + 1] ?? "";
  };

  // Structured data that shops embed for search engines.
  const products = [];
  let trail = [];
  for (const script of document.querySelectorAll('script[type="application/ld+json"]')) {
    try {
      const data = JSON.parse(script.textContent);
      for (const entry of [data, data["@graph"]].flat().filter(Boolean)) {
        if (entry["@type"] === "Product") products.push(entry);
        if (entry["@type"] === "BreadcrumbList") {
          trail = (entry.itemListElement ?? []).map((part) => clean(part.name ?? part.item?.name));
        }
      }
    } catch {
      // Broken data from the page is no reason to give up on the other sources.
    }
  }

  // Recommended items can have their own entries. The main one has the name in the heading, otherwise it comes first.
  const heading = select("h1").toLowerCase();
  const product = products.find(({ name }) => name && heading && (heading.includes(clean(name).toLowerCase())
    || clean(name).toLowerCase().includes(heading))) ?? products[0] ?? {};

  const links = [...document.querySelectorAll(
    '[data-testid*="breadcrumb" i] a, [class*="breadcrumb" i] a, nav[aria-label*="breadcrumb" i] a',
  )].map((link) => clean(link.innerText));
  const breadcrumbs = [...new Set((links.length ? links : trail).filter(Boolean))];
  const productBrand = typeof product.brand === "string" ? product.brand : product.brand?.name;
  const image = [product.image].flat()[0];
  const imageUrl = (typeof image === "string" ? image : image?.url ?? image?.contentUrl)
    || document.querySelector('meta[property="og:image"]')?.content || "";
  const firstLine = (text) => clean(text.split("\n")[0]);

  return {
    title: select("h1") || clean(product.name) || clean(document.title),
    brand: firstLine(field('[itemprop="brand"] [itemprop="name"]', '[itemprop="brand"]')
      || clean(productBrand) || afterLabel("marke", "brand", "marque")),
    size: firstLine(field('[itemprop="size"]') || afterLabel("größe", "size", "taille")
      || (typeof product.size === "string" ? clean(product.size) : "")),
    description: select('[itemprop="description"]', '[data-testid*="description" i]') || clean(product.description),
    breadcrumbs,
    price: String([product.offers].flat()[0]?.price ?? "") || select('[data-testid="item-price"]', '[itemprop="price"]'),
    image: imageUrl && new URL(imageUrl, location.href).href,
  };
}
