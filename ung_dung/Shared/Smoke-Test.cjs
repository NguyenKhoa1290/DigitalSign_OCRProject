const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.HAU_PLAYWRIGHT_MODULE || 'playwright');
const shared = __dirname, root = path.resolve(shared, '../..'), output = path.join(root, 'outputs/native-apps');
function pdfFixture() {
    const objects = [
        '<< /Type /Catalog /Pages 2 0 R >>',
        '<< /Type /Pages /Kids [3 0 R 5 0 R] /Count 2 >>',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 420] /Resources << /Font << /F1 7 0 R >> >> /Contents 4 0 R >>',
        '<< /Length 45 >>\nstream\nBT /F1 20 Tf 30 360 Td (HAU page 1) Tj ET\nendstream',
        '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 420] /Resources << /Font << /F1 7 0 R >> >> /Contents 6 0 R >>',
        '<< /Length 45 >>\nstream\nBT /F1 20 Tf 30 360 Td (HAU page 2) Tj ET\nendstream',
        '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>'
    ];
    let text = '%PDF-1.4\n', offsets = [0];
    for (let i = 0; i < objects.length; i++) { offsets.push(Buffer.byteLength(text)); text += `${i + 1} 0 obj\n${objects[i]}\nendobj\n`; }
    const start = Buffer.byteLength(text);
    text += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
    for (const offset of offsets.slice(1)) text += `${String(offset).padStart(10, '0')} 00000 n \n`;
    text += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${start}\n%%EOF`;
    return Buffer.from(text);
}
async function main() {
    const browser = await chromium.launch({ headless: true, executablePath: process.env.HAU_TEST_CHROMIUM || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe' });
    try {
        const context = await browser.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
        await context.route('https://hauquanlycongvan.com/**', async route => {
            const url = new URL(route.request().url());
            if (url.pathname.startsWith('/__hau_native/pdf/')) {
                const relative = url.pathname.slice('/__hau_native/pdf/'.length);
                const target = path.resolve(shared, 'pdf', relative);
                if (!target.startsWith(path.resolve(shared, 'pdf') + path.sep) || !fs.existsSync(target)) return route.fulfill({ status: 404, body: '' });
                return route.fulfill({ contentType: relative.endsWith('.mjs') ? 'text/javascript' : relative.endsWith('.html') ? 'text/html' : relative.endsWith('.wasm') ? 'application/wasm' : 'application/octet-stream', body: fs.readFileSync(target) });
            }
            return route.fulfill({ contentType: 'text/html', body: '<!doctype html><html lang="vi"><head><meta name="viewport" content="width=device-width,initial-scale=1"></head><body><input id="files" type="file" multiple accept="image/*"><iframe class="pdf-frame" title="PDF" style="width:100%;height:650px;border:0"></iframe></body></html>' });
        });
        const page = await context.newPage(), errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.goto('https://hauquanlycongvan.com/');
        await page.evaluate(() => {
            window.__hauNativePlatform = 'android';
            window.saved = []; window.transfer = null; window.notices = [];
            window.prompt = message => {
                const value = JSON.parse(message.slice(11));
                if (value.action === 'notice') window.notices.push(value.message);
                if (value.action === 'begin') window.transfer = { id: 'fixture', name: value.filename, chunks: [] };
                if (value.action === 'chunk') window.transfer.chunks.push(value.data);
                if (value.action === 'end') { window.saved.push({ ...window.transfer, bytes: value.size }); window.transfer = null; }
                if (value.action === 'cancel') window.transfer = null;
                return JSON.stringify({ ok: true, id: 'fixture' });
            };
        });
        await page.addScriptTag({ content: fs.readFileSync(path.join(shared, 'native.js'), 'utf8') });
        const bytes = Buffer.alloc(2 * 1024 * 1024 + 97);
        for (let i = 0; i < bytes.length; i++) bytes[i] = i % 251;
        await page.evaluate(base64 => {
            const bytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
            const url = URL.createObjectURL(new Blob([bytes], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' }));
            const a = document.createElement('a'); a.href = url; a.download = 'Công văn đã sửa.docx'; document.body.append(a); a.click(); a.remove(); URL.revokeObjectURL(url);
        }, bytes.toString('base64'));
        await page.waitForFunction(() => window.saved.length === 1);
        const saved = await page.evaluate(() => window.saved[0]);
        assert.equal(saved.name, 'Công văn đã sửa.docx'); assert.equal(saved.bytes, bytes.length);
        assert.deepEqual(Buffer.concat(saved.chunks.map(chunk => Buffer.from(chunk, 'base64'))), bytes);
        const pdf = pdfFixture(); fs.writeFileSync(path.join(output, 'fixture-two-pages.pdf'), pdf);
        await page.evaluate(base64 => {
            const bytes = Uint8Array.from(atob(base64), c => c.charCodeAt(0));
            document.querySelector('iframe').src = URL.createObjectURL(new Blob([bytes], { type: 'application/pdf' }));
        }, pdf.toString('base64'));
        const frame = page.frameLocator('iframe.pdf-frame');
        await frame.locator('#count').filter({ hasText: '/ 2' }).waitFor({ timeout: 30000 });
        await frame.locator('#canvas:not([hidden])').waitFor();
        await frame.locator('#next').click();
        await page.waitForFunction(() => document.querySelector('iframe').contentDocument.querySelector('#page').value === '2');
        await frame.locator('#previous').click();
        await frame.locator('#zoom').click();
        await frame.locator('#zoom').filter({ hasText: '125%' }).waitFor();
        await page.screenshot({ path: path.join(output, 'android-pdf-viewer-fixture.png') });
        const pixel = await frame.locator('#canvas').evaluate(canvas => {
            const data = canvas.getContext('2d').getImageData(0, 0, canvas.width, canvas.height).data;
            let ink = 0; for (let i = 0; i < data.length; i += 4) if (data[i] < 200 && data[i + 1] < 200 && data[i + 2] < 200 && data[i + 3]) ink++;
            return ink;
        });
        assert(pixel > 100, 'PDF canvas is blank');
        await frame.locator('#download').click();
        await page.waitForFunction(() => window.saved.length === 2);
        const savedPdf = await page.evaluate(() => window.saved[1]);
        assert.deepEqual(Buffer.concat(savedPdf.chunks.map(chunk => Buffer.from(chunk, 'base64'))), pdf);
        assert.deepEqual(await page.evaluate(() => window.notices), []); assert.deepEqual(errors, []);
        fs.writeFileSync(path.join(output, 'android-browser-verification.json'), JSON.stringify({
            scope: 'Android injected integration in Chromium mobile fixture; not an Android device test',
            chunkedDownloadBytes: bytes.length, unicodeFilenamePreserved: true, byteForByteDownload: true,
            revokedBlobDownload: true, pdfPages: 2, pdfPageNavigation: true, pdfZoom: true, pdfPixels: pixel,
            pdfDownloadExactBytes: true, pageErrors: errors, productionWrites: 0, actualAndroidDeviceTest: false
        }, null, 2));
        console.log('PASS Android browser integration: >2 MB exact chunked transfer, immediate blob revoke, Unicode name, two-page PDF/zoom/save');
    } finally { await browser.close(); }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
