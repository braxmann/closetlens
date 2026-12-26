const button = document.querySelector("#show-scene");
const status = document.querySelector("#viewer-status");

button.addEventListener("click", async () => {
  button.disabled = true;
  try {
    const THREE = await import("./vendor/three-viewer.min.js");
    const canvas = document.querySelector("#fitting");
    canvas.hidden = false;
    const renderer = new THREE.WebGLRenderer({canvas, antialias: true});
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0xf6f4ef);
    const camera = new THREE.PerspectiveCamera(36, 1, 0.01, 30);
    camera.position.set(0, 1.1, 3.4);
    const orbit = new THREE.OrbitControls(camera, canvas);
    orbit.target.set(0, 0.9, 0);
    const light = new THREE.DirectionalLight(0xffffff, 2);
    light.position.set(2, 4, 3);
    scene.add(light, new THREE.HemisphereLight(0xffffff, 0x92908c, 2));
    const draw = () => renderer.render(scene, camera);
    orbit.addEventListener("change", draw);
    orbit.update();
    new ResizeObserver(() => {
      renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
      camera.aspect = canvas.clientWidth / canvas.clientHeight;
      camera.updateProjectionMatrix();
      draw();
    }).observe(canvas);
    const loader = new THREE.GLTFLoader();
    const cache = new Map();
    function load(url) {
      if (!cache.has(url)) {
        const model = loader.loadAsync(url).then(({scene}) => {
          scene.traverse(({material}) => {
            if (!material) return;
            // Meshes without a material count as metal in glTF, which is black without surroundings to reflect.
            material.metalness = 0;
            // Fabric is a single layer: also draw its inside, visible through collar, sleeves and hem.
            material.side = THREE.DoubleSide;
          });
          return scene;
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
        const next = await Promise.all(selects.filter(s => s.value).map(s => load(s.value)));
        if (version !== current) return;
        visible.forEach(object => scene.remove(object));
        next.forEach(object => scene.add(object));
        visible = next;
        status.textContent = "";
        draw();
      } catch {
        status.textContent = "Das gewählte Kleidungsmodell konnte nicht geladen werden.";
      }
    }
    selects.forEach(select => select.addEventListener("change", () => {
      // A dress replaces top and bottom, and the other way round.
      if (select.value) {
        selects.filter(s => ("dress" in s.dataset) !== ("dress" in select.dataset)).forEach(s => { s.value = ""; });
      }
      update();
    }));
    await update();
    button.hidden = true;
  } catch {
    status.textContent = "Die 3D-Ansicht konnte auf diesem Gerät nicht geöffnet werden.";
  }
}, {once: true});
