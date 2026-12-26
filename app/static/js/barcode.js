(() => {
    const start = document.querySelector('#barcode-camera');
    if (!start) return;
    const video = document.querySelector('#barcode-video');
    const guide = document.querySelector('#barcode-guide');
    const stop = document.querySelector('#barcode-stop');
    const status = document.querySelector('#barcode-state');
    const input = document.querySelector('#barcode-number');
    let stream, timer, detector, generation = 0;
    function release() {
        generation += 1;
        clearTimeout(timer);
        if (stream) stream.getTracks().forEach(track => track.stop());
        stream = null;
        video.srcObject = null;
        video.hidden = true;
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
    stop.addEventListener('click', () => { release(); status.textContent = 'Camera stopped.'; });
    document.addEventListener('visibilitychange', () => { if (document.hidden) release(); });
    window.addEventListener('pagehide', release);
})();
