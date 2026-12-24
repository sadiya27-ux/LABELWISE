import { mkdirSync, copyFileSync, rmSync } from 'node:fs';
import { join } from 'node:path';
const dir = 'app/static/vendor/ocr';
rmSync(dir, { recursive: true, force: true });
mkdirSync(join(dir, 'core'), { recursive: true });
mkdirSync(join(dir, 'lang'), { recursive: true });
for (const f of ['tesseract.min.js','worker.min.js','tesseract.min.js.LICENSE.txt','worker.min.js.LICENSE.txt']) {
  copyFileSync(join('node_modules/tesseract.js/dist', f), join(dir, f));
}
// OEM 1 uses the LSTM core; include both SIMD and non-SIMD bundles.
for (const f of ['tesseract-core-lstm.wasm.js', 'tesseract-core-simd-lstm.wasm.js', 'LICENSE']) {
  copyFileSync(join('node_modules/tesseract.js-core', f), join(dir, 'core', f));
}
copyFileSync('node_modules/@tesseract.js-data/eng/4.0.0_best_int/eng.traineddata.gz', join(dir, 'lang/eng.traineddata.gz'));
console.log('Browser OCR assets ready.');
