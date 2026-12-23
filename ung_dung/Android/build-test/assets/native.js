(function install() {
    'use strict';
    if (!document.documentElement) {
        document.addEventListener('DOMContentLoaded', install, { once: true });
        return;
    }
    if (window.__hauNativeInstalled) return;
    window.__hauNativeInstalled = true;
    document.documentElement.dataset.nativeApp = window.__hauNativePlatform || 'desktop';
    if (window.__hauNativePlatform !== 'android') return;
    const origin = 'https://hauquanlycongvan.com';
    const viewerRoot = origin + '/__hau_native/pdf/';
    const maxBytes = 100 * 1024 * 1024;
    let saving = false;

    function send(value) {
        const response = JSON.parse(prompt('HAU_NATIVE:' + JSON.stringify(value), '') || '{}');
        if (!response.ok) throw new Error(response.error || 'Không thực hiện được thao tác.');
        return response;
    }
    function notice(message) {
        try { send({ action: 'notice', message }); } catch { /* The native page may have closed. */ }
    }
    function ownedBlob(url) { return url.startsWith('blob:' + origin + '/'); }

    async function save(url, filename) {
        if (saving) { notice('Hãy hoàn tất lưu tệp trước.'); return; }
        if (!ownedBlob(url) && !url.startsWith(origin + '/')) return;
        saving = true;
        let id;
        try {
            const response = await fetch(url);
            if (!response.ok) throw new Error('Không tải được tệp.');
            const length = Number(response.headers.get('content-length') || 0);
            if (length > maxBytes) throw new Error('Tệp vượt quá 100 MB.');
            const mime = (response.headers.get('content-type') || 'application/octet-stream').split(';')[0];
            id = send({ action: 'begin', filename: filename || 'tai-lieu', mime, size: length }).id;
            let total = 0;
            const append = bytes => {
                total += bytes.length;
                if (total > maxBytes) throw new Error('Tệp vượt quá 100 MB.');
                for (let offset = 0; offset < bytes.length; offset += 48 * 1024) {
                    const chunk = bytes.subarray(offset, offset + 48 * 1024);
                    send({ action: 'chunk', id, data: btoa(String.fromCharCode(...chunk)) });
                }
            };
            if (response.body?.getReader) {
                const reader = response.body.getReader();
                try {
                    while (true) {
                        const { value, done } = await reader.read();
                        if (done) break;
                        append(value);
                    }
                } finally { await reader.cancel().catch(() => {}); reader.releaseLock(); }
            } else append(new Uint8Array(await response.arrayBuffer()));
            send({ action: 'end', id, size: total });
        } catch (error) {
            if (id) { try { send({ action: 'cancel', id }); } catch {} }
            notice(error.message || 'Không lưu được tệp.');
        } finally { saving = false; }
    }

    function preview(url, mime) {
        const backdrop = document.createElement('div');
        backdrop.dataset.hauNativePreview = 'true';
        backdrop.style.cssText = 'position:fixed;inset:0;z-index:2147483646;background:#102031;display:flex;flex-direction:column';
        const bar = document.createElement('div');
        bar.style.cssText = 'padding:12px;display:flex;gap:12px;background:#173449;color:white';
        const close = document.createElement('button'); close.textContent = 'Đóng';
        close.style.cssText = 'padding:10px 20px;border:0;border-radius:20px;background:#087fbd;color:white;font:inherit';
        close.onclick = () => backdrop.remove();
        bar.append(close); backdrop.append(bar);
        const element = document.createElement(mime.includes('pdf') ? 'iframe' : 'img');
        element.style.cssText = 'width:100%;flex:1;min-height:0;border:0;object-fit:contain';
        element.src = mime.includes('pdf') ? viewerRoot + 'viewer.html?file=' + encodeURIComponent(url) : url;
        if (element.tagName === 'IFRAME') element.title = 'Xem PDF';
        backdrop.append(element); document.body.append(backdrop);
    }

    document.addEventListener('click', event => {
        const link = event.target.closest?.('a[href]');
        if (!link) return;
        const url = link.href;
        if (!ownedBlob(url)) return;
        if (link.hasAttribute('download')) {
            event.preventDefault(); event.stopImmediatePropagation();
            void save(url, link.download);
        } else if (link.target === '_blank') {
            event.preventDefault(); event.stopImmediatePropagation();
            void fetch(url).then(r => r.blob()).then(blob => {
                if (blob.type === 'application/pdf' || blob.type.startsWith('image/')) preview(url, blob.type);
                else return save(url, 'tai-lieu');
            }).catch(() => notice('Không mở được tệp.'));
        }
    }, true);

    const adaptFrames = () => {
        document.querySelectorAll('iframe.pdf-frame').forEach(frame => {
            if (ownedBlob(frame.src)) {
                frame.dataset.nativeOriginal = frame.src;
                frame.src = viewerRoot + 'viewer.html?file=' + encodeURIComponent(frame.src);
            }
        });
    };
    new MutationObserver(adaptFrames).observe(document.documentElement, { subtree: true, childList: true, attributes: true, attributeFilter: ['src'] });
    adaptFrames();
    window.addEventListener('message', event => {
        if (event.origin !== origin || event.data?.type !== 'hau.save-pdf') return;
        const frame = [...document.querySelectorAll('iframe')].find(f => f.contentWindow === event.source && f.src.startsWith(viewerRoot));
        if (frame && ownedBlob(event.data.url)) void save(event.data.url, 'tai-lieu.pdf');
    });
})();
