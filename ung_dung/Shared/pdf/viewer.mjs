import { getDocument, GlobalWorkerOptions } from './pdf.mjs';
GlobalWorkerOptions.workerSrc = './pdf.worker.mjs';
const source = new URL(location.href).searchParams.get('file') || '';
const origin = 'https://hauquanlycongvan.com';
const status = document.querySelector('#status'), canvas = document.querySelector('#canvas');
const pageInput = document.querySelector('#page'), previous = document.querySelector('#previous'), next = document.querySelector('#next');
let pdf, current = 1, zoom = 1, rendering = false, pending = false;
async function render() {
    if (!pdf) return;
    if (rendering) { pending = true; return; }
    rendering = true;
    try {
        const page = await pdf.getPage(current), viewport = page.getViewport({ scale: 1 });
        const width = Math.max(240, document.documentElement.clientWidth - 24);
        const scale = width / viewport.width * zoom;
        const display = page.getViewport({ scale });
        const ratio = Math.min(devicePixelRatio || 1, 2);
        const pixels = page.getViewport({ scale: scale * ratio });
        canvas.width = Math.ceil(pixels.width); canvas.height = Math.ceil(pixels.height);
        canvas.style.width = display.width + 'px'; canvas.style.height = display.height + 'px';
        await page.render({ canvasContext: canvas.getContext('2d'), viewport: pixels }).promise;
        canvas.hidden = false; status.hidden = true;
        pageInput.value = String(current); previous.disabled = current <= 1; next.disabled = current >= pdf.numPages;
    } catch { status.hidden = false; status.textContent = 'Không hiển thị được trang PDF. Bạn có thể tải tệp xuống.'; }
    finally { rendering = false; if (pending) { pending = false; void render(); } }
}
previous.onclick = () => { current = Math.max(1, current - 1); void render(); };
next.onclick = () => { current = Math.min(pdf.numPages, current + 1); void render(); };
pageInput.onchange = () => { current = Math.max(1, Math.min(pdf?.numPages || 1, Number(pageInput.value) || 1)); void render(); };
document.querySelector('#zoom').onclick = event => { zoom = zoom >= 2 ? 1 : zoom + .25; event.target.textContent = `${zoom * 100}%`; void render(); };
document.querySelector('#download').onclick = () => parent.postMessage({ type: 'hau.save-pdf', url: source }, origin);
window.addEventListener('resize', () => void render());
try {
    if (!source.startsWith('blob:' + origin + '/')) throw new Error('Invalid source');
    pdf = await getDocument({ url: source, isEvalSupported: false, cMapUrl: './cmaps/', cMapPacked: true, standardFontDataUrl: './standard_fonts/', wasmUrl: './wasm/' }).promise;
    document.querySelector('#count').textContent = '/ ' + pdf.numPages; pageInput.max = String(pdf.numPages);
    await render();
} catch { status.textContent = 'Không mở được PDF. Hãy đóng và mở lại tài liệu.'; }
