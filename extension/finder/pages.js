// Functions that Chrome copies into a Vinted page. They must not use anything from outside themselves.

/** Search results as {blocked, listings: [{id, url, label, image}]}. */
export function readListings() {
  const listings = [...document.querySelectorAll('a[data-testid$="--overlay-link"]')].map((link) => ({
    id: link.href.match(/\/items\/(\d+)/)?.[1],
    url: link.href.split("?")[0],
    label: link.querySelector("[title]")?.title || link.title || link.textContent,
    image: link.parentElement.querySelector("img")?.src ?? "",
  })).filter((listing) => listing.id);
  // Vinted sometimes asks whether a human is visiting. Only the user can answer that.
  const blocked = !listings.length && (/sie ein mensch sind|you are human|captcha/i.test(document.body.innerText)
    || Boolean(document.querySelector('iframe[src*="captcha"], iframe[src*="challenges"]')));
  return { blocked, ready: listings.length > 0, listings };
}

/** Description, photos and seller of an item page. Whatever cannot be read is null, never a guess. */
export function readItem() {
  const text = document.body.innerText;
  const description = document.querySelector('[itemprop="description"], [data-testid*="description" i]')?.innerText ?? "";
  const blocked = !description && (/sie ein mensch sind|you are human|captcha/i.test(text)
    || Boolean(document.querySelector('iframe[src*="captcha"], iframe[src*="challenges"]')));

  let rating = null;
  let reviews = null;
  for (const element of document.querySelectorAll("[aria-label]")) {
    const label = element.getAttribute("aria-label");
    const match = label.match(/(\d(?:[.,]\d+)?)\s*(?:von|out of|of|\/)\s*5(?!\d)/i);
    // "Foto 1 von 5" is not a rating.
    if (!match || !/bewert|stern|rating|rated|star|review/i.test(label)) continue;
    rating = Number(match[1].replace(",", "."));
    // The number of reviews stands next to the stars: "(123)" or "123". Longer texts there hold other numbers.
    const near = [label.replace(match[0], ""), element.innerText, element.nextElementSibling?.innerText, element.parentElement.innerText];
    const count = near.map((part) => part?.trim().match(/^\D{0,30}?(\d[\d.]*)\D{0,20}$/)?.[1]).find(Boolean);
    if (count) reviews = Number(count.replace(/\./g, ""));
    break;
  }
  const labels = [...document.querySelectorAll("[aria-label]")].map((element) => element.getAttribute("aria-label")).join("\n");
  if (reviews === null && /(?:noch )?keine bewertungen|no reviews yet/i.test(`${text}\n${labels}`)) reviews = 0;

  const gallery = [...document.querySelectorAll('[data-testid^="item-photo"], [class*="item-photo"]')];
  const images = new Set(gallery.flatMap((part) => [...(part.matches("img") ? [part] : part.querySelectorAll("img"))]).map((img) => img.src));
  // The last visible photo says "+3" if there are more.
  const more = gallery.map((part) => part.innerText?.match(/^\s*\+\s?(\d+)\s*$/)?.[1]).find(Boolean);
  return { blocked, ready: Boolean(description), description, rating, reviews, photos: images.size ? images.size + Number(more ?? 0) : null };
}
