// A 3D scene that can be turned with the finger or mouse. Used by the twin and the 3D fitting.
import {
  Color, DirectionalLight, HemisphereLight, OrbitControls, PerspectiveCamera, Scene, WebGLRenderer,
} from "./vendor/three-viewer.min.js";

/** Returns {scene, draw}. Call draw after changing the scene: nothing moves by itself, so there is no endless loop. */
export function openViewer(canvas) {
  const renderer = new WebGLRenderer({ canvas, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  const scene = new Scene();
  scene.background = new Color(0xf6f4ef);
  const camera = new PerspectiveCamera(36, 1, 0.01, 30);
  camera.position.set(0, 1.2, 3.7); // far enough for a person of 2.05 m
  const orbit = new OrbitControls(camera, canvas);
  orbit.target.set(0, 1, 0);
  const light = new DirectionalLight(0xffffff, 2);
  light.position.set(2, 4, 3);
  scene.add(light, new HemisphereLight(0xffffff, 0x92908c, 2));
  const draw = () => renderer.render(scene, camera);
  orbit.addEventListener("change", draw);
  orbit.update();
  new ResizeObserver(() => {
    renderer.setSize(canvas.clientWidth, canvas.clientHeight, false);
    camera.aspect = canvas.clientWidth / canvas.clientHeight;
    camera.updateProjectionMatrix();
    draw();
  }).observe(canvas);
  return { scene, draw };
}
