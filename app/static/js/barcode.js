(() => {
    const start = document.querySelector('#barcode-camera');
    if (!start) return;
    const video = document.querySelector('#barcode-video');
    const guide = document.querySelector('#barcode-guide');
    const stop = document.querySelector('#barcode-stop');
    const status = document.querySelector('#barcode-state');
    const input = document.querySelector('#barcode-number');
    const liveGuide = document.querySelector('#barcode-live-guide');
    const torch = document.querySelector('#barcode-torch');
    const error = document.querySelector('#barcode-error');
    const form = document.querySelector('#barcode-form');
    let stream, timer, detector, generation = 0, torchOn = false, submitting = false;
    function resetTorch() {
        torchOn = false;
        if (!torch) return;
        torch.hidden = true;
        torch.disabled = false;
        torch.setAttribute('aria-pressed', 'false');
        torch.querySelector('span').textContent = 'Torch off';
    }
    function showError(message) {
        if (!error) return;
        error.textContent = message;
        error.hidden = !message;
        if (message) input.setAttribute('aria-invalid', 'true');
        else input.removeAttribute('aria-invalid');
    }
    function release() {
        generation += 1;
        clearTimeout(timer);
        if (stream) stream.getTracks().forEach(track => track.stop());
        stream = null;
        video.srcObject = null;
        video.hidden = true;
        if(liveGuide)liveGuide.hidden = true;
        resetTorch();
        if(guide)guide.hidden = false;
        stop.hidden = true;
        start.disabled = false;
    }
    function valid(code) {
        if (!/^(?:\d{8}|\d{12}|\d{13}|\d{14})$/.test(code)) return false;
        let sum = 0;
        for (let i = code.length - 2, n = 0; i >= 0; i--, n++) sum += Number(code[i]) * (n % 2 ? 1 : 3);
        return (10 - sum % 10) % 10 === Number(code.at(-1));
    }
    async function scan(id) {
        if (id !== generation || !stream) return;
        try {
            const items = video.readyState >= 2 ? await detector.detect(video) : [];
            if (id !== generation) return;
            const code = items.map(item => item.rawValue).find(valid);
            if (code) {
                input.value = code;
                showError("");
                release();
                status.textContent = 'Barcode detected. Confirm the number, then look up the product.';
                input.focus();
                return;
            }
            timer = setTimeout(() => scan(id), 300);
        } catch {
            release();
            status.textContent = 'Camera scanning failed. Type the barcode number instead.';
        }
    }
    start.addEventListener('click', async () => {
        if (!window.BarcodeDetector || !navigator.mediaDevices?.getUserMedia) {
            status.textContent = 'Live barcode scanning is not supported on this browser. Type the number instead.';
            return;
        }
        start.disabled = true;
        const id = ++generation;
        try {
            const supported = await BarcodeDetector.getSupportedFormats();
            const formats = ['ean_13','ean_8','upc_a','itf'].filter(f => supported.includes(f));
            if (!formats.length) throw new Error('unsupported');
            detector = new BarcodeDetector({formats});
            const got = await navigator.mediaDevices.getUserMedia({video:{facingMode:{ideal:'environment'},width:{ideal:640}},audio:false});
            if (id !== generation || document.hidden) {
                got.getTracks().forEach(t => t.stop());
                if (id === generation) release();
                return;
            }
            stream = got;
            video.srcObject = stream;
            video.hidden = false;
            if(guide)guide.hidden = true;
            stop.hidden = false;
            if(liveGuide)liveGuide.hidden = false;
            const track = stream.getVideoTracks()[0];
            if (torch && track?.getCapabilities?.().torch === true && typeof track.applyConstraints === 'function') torch.hidden = false;
            await video.play();
            status.textContent = 'Hold the barcode still in view.';
            scan(id);
        } catch {
            if (id === generation) {
                release();
                status.textContent = 'Camera unavailable. Type the number instead.';
            }
        }
    });
    torch?.addEventListener('click', async () => {
        const track = stream?.getVideoTracks()[0], id = generation;
        if (!track || torch.hidden || torch.disabled) return;
        torch.disabled = true;
        try {
            await track.applyConstraints({advanced:[{torch:!torchOn}]});
            if (id !== generation) return;
            torchOn = !torchOn;
            torch.setAttribute('aria-pressed', String(torchOn));
            torch.querySelector('span').textContent = torchOn ? 'Torch on' : 'Torch off';
        } catch {
            if (id === generation) status.textContent = 'Torch is unavailable on this device. Continue without it.';
        } finally {
            if (id === generation) torch.disabled = false;
        }
    });
    input.addEventListener('input', () => showError(''));
    form?.addEventListener('submit', event => {
        if (submitting) { event.preventDefault(); return; }
        if (!valid(input.value.trim())) {
            event.preventDefault();
            showError('Check the barcode digits, including the final check digit.');
            input.focus();
            return;
        }
        release();
        submitting = true;
        const button = form.querySelector('button[type=submit]');
        if (button) { button.disabled = true; button.textContent = 'Looking up…'; }
    });
    window.addEventListener('pageshow', () => {
        if (!submitting) return;
        submitting = false;
        const button = form?.querySelector('button[type=submit]');
        if (button) { button.disabled = false; button.textContent = 'Look up product'; }
    });
    stop.addEventListener('click', () => { release(); status.textContent = 'Camera stopped.'; });
    document.addEventListener('visibilitychange', () => { if (document.hidden) release(); });
    window.addEventListener('pagehide', release);
})();
