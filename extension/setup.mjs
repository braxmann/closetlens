// Copies the three files of ONNX Runtime that the extension needs into vendor/. Runs after "npm install".
import { cpSync, mkdirSync } from "node:fs";

mkdirSync("vendor", { recursive: true });
for (const file of ["ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"]) {
  cpSync(`node_modules/onnxruntime-web/dist/${file}`, `vendor/${file}`);
}
