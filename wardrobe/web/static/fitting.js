// The 3D fitting page: shows draped garments on the reference body.
const button = document.querySelector("#show-scene");
const status = document.querySelector("#viewer-status");

async function show() {
  // Loaded on demand, because the 3D library is large.
  const { DoubleSide, GLTFLoader } = await import("./vendor/three-viewer.min.js");
  const { openViewer } = await import("./viewer.js");
  const canvas = document.querySelector("#fitting");
  canvas.hidden = false;
  const { scene, draw } = openViewer(canvas);
  const loader = new GLTFLoader();
  const cache = new Map();

  function load(url) {
    if (!cache.has(url)) {
      const model = loader.loadAsync(url).then(({ scene: object }) => {
        object.traverse(({ material }) => {
          if (!material) return;
          // Meshes without a material count as metal in glTF, which is black without surroundings to reflect.
          material.metalness = 0;
          // Fabric is a single layer: also draw its inside, visible through collar, sleeves and hem.
          material.side = DoubleSide;
        });
        return object;
      });
      cache.set(url, model);
      // Forget a failed download, so choosing the garment again starts a new request.
      model.catch(() => cache.delete(url));
    }
    return cache.get(url);
  }

  scene.add(await load("/fitting/body"));
  const selects = [...document.querySelectorAll("[data-layer]")];
  let visible = [];
  let version = 0;

  async function update() {
    const current = ++version;
    try {
      const next = await Promise.all(selects.filter((select) => select.value).map((select) => load(select.value)));
      if (version !== current) return; // the user has chosen something else meanwhile
      visible.forEach((object) => scene.remove(object));
      next.forEach((object) => scene.add(object));
      visible = next;
      status.textContent = "";
      draw();
    } catch {
      status.textContent = "Das gewählte Kleidungsmodell konnte nicht geladen werden.";
    }
  }

  selects.forEach((select) => select.addEventListener("change", () => {
    // A dress replaces top and bottom, and the other way round.
    if (select.value) {
      selects.filter((other) => ("dress" in other.dataset) !== ("dress" in select.dataset)).forEach((other) => { other.value = ""; });
    }
    update();
  }));
  await update();
  button.hidden = true;
}

button.addEventListener("click", () => {
  button.disabled = true;
  show().catch((error) => {
    console.error(error);
    status.textContent = "Die 3D-Ansicht konnte auf diesem Gerät nicht geöffnet werden.";
  });
}, { once: true });
