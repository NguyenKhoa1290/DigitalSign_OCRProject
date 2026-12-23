const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { chromium } = require(process.env.HAU_PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve(__dirname, '../..');
const output = path.join(root, 'outputs/native-apps');
async function main() {
    let browser;
    for (let attempt = 0; attempt < 60; attempt++) {
        try { browser = await chromium.connectOverCDP('http://127.0.0.1:9233'); break; }
        catch (error) { if (attempt === 59) throw error; await new Promise(resolve => setTimeout(resolve, 500)); }
    }
    const page = browser.contexts()[0].pages().find(p => p.url().includes('hauquanlycongvan.com')) || browser.contexts()[0].pages()[0];
    assert(page, 'Native WebView2 page missing');
    const cdp = await browser.contexts()[0].newCDPSession(page);
    await cdp.send('Browser.setDownloadBehavior', { behavior: 'default' });
    const errors = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.waitForURL('https://hauquanlycongvan.com/**', { timeout: 60000 });
    await page.waitForFunction(() => typeof window.documentFiles?.download === 'function', { timeout: 60000 });
    await page.locator('input[type="password"]').waitFor({ timeout: 60000 });
    assert.equal(await page.evaluate(() => window.__hauNativePlatform), 'windows');
    await page.screenshot({ path: path.join(output, 'windows-login.png') });
    const name = 'Kiểm thử HAU Docs.txt';
    const content = 'HAU Docs: tải tệp giữ nguyên tên và nội dung.\n'.repeat(1000);
    const destination = path.join(process.env.LOCALAPPDATA, 'HAUDocs/SmokeDownloads', name);
    if (fs.existsSync(destination)) fs.unlinkSync(destination);
    await page.evaluate(({ content, name }) => {
        const url = URL.createObjectURL(new Blob([content], { type: 'text/plain;charset=utf-8' }));
        window.documentFiles.download(url, name);
        setTimeout(() => URL.revokeObjectURL(url), 2000);
    }, { content, name });
    await page.waitForFunction(() => true);
    for (let i = 0; i < 40 && !fs.existsSync(destination); i++) await page.waitForTimeout(250);
    assert.equal(fs.readFileSync(destination, 'utf8'), content, 'Native blob download content/name differs');
    const initial = page.url();
    await page.goto('https://hauquanlycongvan.com/login', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.locator('input[type="password"]').waitFor();
    await page.reload({ waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.locator('input[type="password"]').waitFor();
    assert.equal(new URL(page.url()).host, 'hauquanlycongvan.com');
    assert.deepEqual(errors, []);
    fs.writeFileSync(path.join(output, 'windows-verification.json'), JSON.stringify({
        app: 'Windows WPF WebView2', realDomain: true, loginRendered: true, nativeBlobDownload: true,
        unicodeFilenamePreserved: true, downloadedBytes: Buffer.byteLength(content), reloadWorks: true,
        pageErrors: errors, loggedIn: false, productionWrites: 0, runtime: await page.evaluate(() => navigator.userAgent)
    }, null, 2));
    console.log('PASS Windows native app: real-domain login, Unicode filename and exact blob bytes, navigation/reload; no production writes');
    // Detach without closing the application from CDP.
    await browser.close();
}
main().catch(error => { console.error(error); process.exit(1); });
