// Marqo-FashionSigLIP in the browser: the same model as in the app, as int8 (see M7), without a server.
import { LABELS } from "./labels.js";

// Fixed revision and checksum, so nobody can swap the file later.
const REVISION = "c56244cc94f92419e8369fa71efdaf403b124ce8";
const SHA256 = "f1009cfce0eedd409f601e8351eedab72e8529641105eee6517821a9a634a2f4";
const MODEL = `https://huggingface.co/Marqo/marqo-fashionSigLIP/resolve/${REVISION}/onnx/vision_model_quantized.onnx`;
const SIZE = 224;

let session;
let ort;

async function download(onProgress) {
  const cache = await caches.open("closetlens-model");
  const cached = await cache.match(MODEL);
  if (cached) return cached.arrayBuffer();
  const response = await fetch(MODEL);
  if (!response.ok) throw new Error(`Modell nicht ladbar (${response.status})`);
  const total = Number(response.headers.get("content-length"));
  const chunks = [];
  let received = 0;
  for await (const chunk of response.body) {
    chunks.push(chunk);
    received += chunk.length;
    onProgress(total ? received / total : 0);
  }
  const file = await new Blob(chunks).arrayBuffer();
  const hash = [...new Uint8Array(await crypto.subtle.digest("SHA-256", file))].map((byte) => byte.toString(16).padStart(2, "0")).join("");
  if (hash !== SHA256) throw new Error("Die Modelldatei ist beschädigt oder verändert.");
  await cache.put(MODEL, new Response(file));
  return file;
}

/** Load the model once. The first time this downloads about 95 MB. */
export async function loadModel(onProgress = () => {}) {
  if (session) return;
  ort = await import("../vendor/ort.wasm.min.mjs");
  ort.env.wasm.wasmPaths = new URL("../vendor/", import.meta.url).href;
  session = await ort.InferenceSession.create(await download(onProgress), { executionProviders: ["wasm"] });
}

function normalize(vector) {
  const length = Math.hypot(...vector);
  return Float32Array.from(vector, (value) => value / length);
}

/** Image blob -> normalized vector with 768 numbers. */
export async function embed(blob) {
  const bitmap = await createImageBitmap(blob);
  const context = new OffscreenCanvas(SIZE, SIZE).getContext("2d", { willReadFrequently: true });
  context.fillStyle = "white"; // behind transparent cut-outs
  context.fillRect(0, 0, SIZE, SIZE);
  context.imageSmoothingQuality = "high";
  context.drawImage(bitmap, 0, 0, SIZE, SIZE); // squashed, not cropped, as in the model's training
  bitmap.close();
  const { data } = context.getImageData(0, 0, SIZE, SIZE);
  const pixels = new Float32Array(3 * SIZE * SIZE);
  for (let i = 0; i < SIZE * SIZE; i += 1) {
    for (let channel = 0; channel < 3; channel += 1) {
      pixels[channel * SIZE * SIZE + i] = data[4 * i + channel] / 127.5 - 1; // one plane per colour, from -1 to 1
    }
  }
  const input = new ort.Tensor("float32", pixels, [1, 3, SIZE, SIZE]);
  const output = await session.run({ [session.inputNames[0]]: input });
  const vector = Object.values(output).find((tensor) => tensor.dims.length === 2);
  return normalize(vector.data);
}

export const similarity = (a, b) => a.reduce((sum, value, i) => sum + value * b[i], 0);

const decoded = Object.fromEntries(Object.entries(LABELS).map(([attribute, { values, vectors }]) => {
  const numbers = new Int16Array(Uint8Array.from(atob(vectors), (char) => char.charCodeAt(0)).buffer);
  const width = numbers.length / values.length;
  return [attribute, values.map((value, row) => ({ value, vector: normalize(numbers.subarray(row * width, (row + 1) * width)) }))];
}));

/** Zero-shot as in wardrobe/models/zero_shot.py: the label whose text lies closest to the image. */
export function recognize(vector) {
  return Object.fromEntries(Object.entries(decoded).map(([attribute, options]) => [
    attribute, options.map(({ value, vector: text }) => ({ value, score: similarity(vector, text) })).sort((a, b) => b.score - a.score)[0].value,
  ]));
}
