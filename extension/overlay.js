// Runs inside Vinted's pages, if the user turned it on. It only marks what the user has opened and loads nothing itself.
(() => {
  if (window.closetlensOverlay) return;
  window.closetlensOverlay = true;

  const VERDICTS = {
    fits: ["Passt wahrscheinlich", "#2f6b3c"], small: ["Eher zu klein", "#8a5a00"], large: ["Eher zu groß", "#8a5a00"],
    tooSmall: ["Zu klein", "#a3352b"], tooLarge: ["Zu groß", "#a3352b"], unknown: ["Größe unklar", "#6f6b63"],
  };
  const STYLE = `
    :host { all: initial; }
    * { box-sizing: border-box; }
    .box { width: 290px; padding: 14px 16px; border: 1px solid #dedad1; border-radius: 10px; background: #f6f4ef; color: #1a1917;
      box-shadow: 0 6px 24px rgb(0 0 0 / .16); font: 14px/1.45 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }
    header { display: flex; justify-content: space-between; align-items: center; color: #6f6b63; font-size: 12px; }
    h2 { margin: 4px 0; font: 400 22px/1.2 ui-serif, Palatino, Georgia, serif; }
    p { margin: 0 0 6px; overflow-wrap: anywhere; }
    .line { margin-top: 10px; padding-top: 10px; border-top: 1px solid #dedad1; }
    details { color: #6f6b63; font-size: 13px; }
    summary { cursor: pointer; }
    button { font: inherit; cursor: pointer; }
    .main { width: 100%; margin-top: 10px; padding: 8px 14px; border: 0; border-radius: 999px; background: #1a1917; color: #f6f4ef; }
    .close { padding: 0 4px; border: 0; background: none; color: inherit; font-size: 18px; line-height: 1; }
    :focus-visible { outline: 2px solid #1a1917; outline-offset: 2px; }`;

  const node = (tag, text, properties = {}) => {
    const created = Object.assign(document.createElement(tag), properties);
    if (text) created.textContent = text; // never innerHTML: the texts come from sellers
    return created;
  };
  const itemId = () => location.pathname.match(/\/items\/(\d+)/)?.[1] ?? null;

  let stopped = false;
  async function ask(message) {
    try {
      return await chrome.runtime.sendMessage(message);
    } catch {
      stopped = true; // the extension was updated or removed, this old copy has no connection any more
      return null;
    }
  }

  // --- Box on an item page
  let host = null;
  let shownFor = null;
  let lastTitle = "";
  let closed = false; // until the next page load

  function removeBox() {
    host?.remove();
    host = null;
  }

  function showBox({ hasProfile, fit, fake, wanted }) {
    removeBox();
    host = document.createElement("div");
    host.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:2147483000";
    const root = host.attachShadow({ mode: "closed" }); // Vinted's styles and ours cannot affect each other
    root.append(node("style", STYLE));
    const box = node("section", "", { className: "box" });
    box.setAttribute("aria-label", "ClosetLens");
    const head = node("header", "ClosetLens");
    const close = node("button", "×", { className: "close", type: "button", title: "Schließen" });
    close.setAttribute("aria-label", "Schließen");
    close.addEventListener("click", () => { closed = true; removeBox(); });
    head.append(close);
    box.append(head);
    if (hasProfile) {
      const [title, color] = VERDICTS[fit.verdict];
      const heading = node("h2", title);
      heading.style.color = color;
      box.append(heading, ...fit.reasons.map((reason) => node("p", reason)));
    } else {
      const enter = node("button", "Meine Größen eintragen", { className: "main", type: "button" });
      enter.addEventListener("click", () => ask({ kind: "profile" }));
      box.append(node("h2", "Passt dir das?"), node("p", "Trag einmal deine Größen ein, dann siehst du es hier."), enter);
    }
    const line = node("div", "", { className: "line" });
    line.append(node("p", `Fake-Wahrscheinlichkeit ohne Preisvergleich: ${fake.text}`));
    const why = node("details");
    why.append(node("summary", "Warum?"), ...fake.reasons.map((reason) => node("p", reason)),
      node("p", "Das ist eine Schätzung und kein Beweis. Ob der Preis verdächtig niedrig ist, zeigt erst die Suche."));
    const find = node("button", "Bestes Angebot dafür suchen", { className: "main", type: "button" });
    find.addEventListener("click", () => ask({ kind: "find", wanted }));
    line.append(why, find);
    box.append(line);
    root.append(box);
    document.body.append(host);
  }

  async function updateItem() {
    const id = itemId();
    if (id !== shownFor) removeBox();
    if (!id || closed || id === shownFor) return;
    shownFor = id;
    // Vinted fills in the page piece by piece, so ask again until there is something to read.
    for (let attempt = 0; attempt < 6 && !stopped; attempt += 1) {
      await new Promise((resolve) => { setTimeout(resolve, 700); });
      if (itemId() !== id) return;
      const result = await ask({ kind: "item" });
      if (itemId() !== id) return;
      // Right after a click the old item can still be on the page under the new address.
      if (result && (result.title !== lastTitle || attempt >= 4)) {
        lastTitle = result.title;
        showBox(result);
        return;
      }
    }
  }

  // --- Labels in search results
  const seen = new Map(); // link -> {href, badge}. Vinted reuses its tiles for other offers.

  async function updateListings() {
    for (const [link, { href, badge }] of seen) {
      if (link.isConnected && link.href === href) continue;
      badge?.remove();
      seen.delete(link);
    }
    const links = [...document.querySelectorAll('a[data-testid$="--overlay-link"]')].filter((link) => !seen.has(link));
    if (!links.length) return;
    const listings = links.map((link) => {
      seen.set(link, { href: link.href });
      return { id: link.href.match(/\/items\/(\d+)/)?.[1], label: link.querySelector("[title]")?.title || link.title || link.textContent, link };
    }).filter(({ id }) => id);
    // The category in the address, such as /catalog/5-men, tells the department.
    const context = decodeURIComponent(location.pathname).replace(/[/-]/g, " ");
    const verdicts = await ask({ kind: "listings", context, listings: listings.map(({ id, label }) => ({ id, label })) });
    for (const { id, link } of listings) {
      const result = verdicts?.[id];
      const known = seen.get(link);
      if (!result || !known || known.badge || !link.isConnected || !link.href.includes(`/items/${id}`)) continue;
      const [text, color] = VERDICTS[result.verdict];
      const badge = node("span", result.verdict === "fits" ? "✓ Deine Größe" : text);
      if (result.assumed) badge.textContent += "?";
      badge.dataset.closetlens = result.verdict;
      badge.style.cssText = `position:absolute;top:8px;left:8px;z-index:2;padding:2px 8px;border-radius:999px;background:#f6f4ef;color:${color};font:600 12px/1.5 system-ui,sans-serif;pointer-events:none`;
      known.badge = badge;
      link.parentElement.append(badge);
    }
  }

  // Vinted changes pages without loading them again, so look regularly. Much cheaper than reacting to every change.
  const timer = setInterval(() => {
    if (stopped) {
      clearInterval(timer);
      removeBox();
      return;
    }
    if (document.hidden) return;
    updateItem();
    updateListings();
  }, 1000);
})();
