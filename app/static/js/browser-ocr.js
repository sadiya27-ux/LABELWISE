// Browser-side OCR keeps images and native OCR work off the Worker.
// Only text and original file names are sent to the existing Flask analyzer.
(() => {
  'use strict';
  const form = document.querySelector('form[data-browser-ocr]');
  if (!form) return;

  const isProduct = form.dataset.browserOcr === 'product';
  const names = isProduct ? ['ingredient_image', 'nutrition_image'] : ['label_image'];
  const fileInputs = names.map(name => form.elements.namedItem(name));
  const status = document.createElement('p');
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  form.append(status);
  let running = false;

  function setHidden(name, value) {
    let input = form.elements.namedItem(name);
    if (!input) {
      input = document.createElement('input');
      input.type = 'hidden';
      input.name = name;
      form.append(input);
    }
    input.value = value;
  }

  async function scanCanvas(file) {
    const bitmap = await createImageBitmap(file);
    try {
      if (bitmap.width < 50 || bitmap.height < 50) {
        throw new Error('Image resolution is too small.');
      }
      const scale = Math.min(1, 2400 / Math.max(bitmap.width, bitmap.height));
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(bitmap.width * scale);
      canvas.height = Math.round(bitmap.height * scale);
      const ctx = canvas.getContext('2d', {alpha: false});
      if (!ctx) throw new Error('Image processing is unavailable in this browser.');
      ctx.fillStyle = '#fff';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
      return canvas;
    } finally {
      bitmap.close();
    }
  }

  async function scan(worker, canvas, mode, grayscale = false) {
    if (grayscale) {
      const ctx = canvas.getContext('2d');
      const image = ctx.getImageData(0, 0, canvas.width, canvas.height);
      for (let i = 0; i < image.data.length; i += 4) {
        const v = 0.299 * image.data[i] + 0.587 * image.data[i + 1] + 0.114 * image.data[i + 2];
        image.data[i] = image.data[i + 1] = image.data[i + 2] = v;
      }
      ctx.putImageData(image, 0, 0);
    }
    await worker.setParameters({ tessedit_pageseg_mode: mode });
    const {data} = await worker.recognize(canvas);
    return {text: (data.text || '').trim().slice(0, 40000), confidence: Number(data.confidence) || 0};
  }

  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (running) return;
    const files = fileInputs.map(input => input?.files[0]);
    if (files.some(file => !file)) {
      status.textContent = 'Please select all required label images.';
      return;
    }
    if (files.reduce((total, file) => total + file.size, 0) > 10 * 1024 * 1024) {
      status.textContent = 'Total image size must be 10 MB or less.';
      return;
    }
    if (!window.Tesseract?.createWorker) {
      status.textContent = 'The scanner could not load. Refresh the page and try again.';
      return;
    }

    running = true;
    const buttons = [...form.querySelectorAll('button[type="submit"],input[type="submit"]')];
    buttons.forEach(button => {button.disabled = true;});
    let worker;
    try {
      status.textContent = 'Preparing the label scanner…';
      const assets = new URL('../vendor/ocr/', document.currentScript?.src || new URL('/static/js/browser-ocr.js', location.origin));
      worker = await window.Tesseract.createWorker('eng', 1, {
        workerPath: new URL('worker.min.js', assets).href,
        corePath: new URL('core/', assets).href,
        langPath: new URL('lang/', assets).href,
        logger: message => {
          if (message.status === 'recognizing text') {
            status.textContent = 'Reading the label… ' + Math.round(message.progress * 100) + '%';
          }
        }
      });

      const ingredientCanvas = await scanCanvas(files[0]);
      const first = await scan(worker, ingredientCanvas, '6');
      let chosen = first;
      if (first.confidence < 85 || !/ingredients?\b/i.test(first.text)) {
        const second = await scan(worker, ingredientCanvas, '11', true);
        const score = reading => reading.confidence + (/ingredients?\b/i.test(reading.text) ? 30 : 0);
        if (score(second) > score(first)) chosen = second;
      }
      if (!chosen.text) throw new Error('No readable ingredients found. Try a clearer image.');
      if (isProduct) {
        const nutritionCanvas = await scanCanvas(files[1]);
        const readings = [await scan(worker, nutritionCanvas, '6'), await scan(worker, nutritionCanvas, '4', true)];
        const candidates = readings.map(reading => reading.text).filter(Boolean);
        if (!candidates.length) throw new Error('No readable nutrition information found.');
        setHidden('ingredient_ocr_text', chosen.text);
        setHidden('nutrition_ocr_candidates', JSON.stringify(candidates));
        setHidden('ingredient_filename', files[0].name);
        setHidden('nutrition_filename', files[1].name);
      } else {
        setHidden('label_ocr_text', chosen.text);
        setHidden('label_filename', files[0].name);
      }
      fileInputs.forEach(input => {input.disabled = true;});
      if (worker) await worker.terminate();
      worker = null;
      status.textContent = 'Preparing the analysis…';
      HTMLFormElement.prototype.submit.call(form);
    } catch (error) {
      status.textContent = error instanceof Error ? error.message : 'Label scan failed. Please try again.';
      buttons.forEach(button => {button.disabled = false;});
      fileInputs.forEach(input => {input.disabled = false;});
      running = false;
    } finally {
      if (worker) {
        try { await worker.terminate(); } catch {}
      }
    }
  });
})();
