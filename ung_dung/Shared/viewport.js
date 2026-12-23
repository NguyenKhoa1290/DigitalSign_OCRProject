(function installViewport() {
    'use strict';
    if (window.__hauNativePlatform !== 'android' || window.__hauViewportInstalled) return;
    window.__hauViewportInstalled = true;
    // M139+ handles IME insets inside WebView. Leave scrolling, focus and
    // visualViewport to Chromium rather than panning the Android window again.
    if (window.__hauModernViewport) return;

    // Older WebViews need adjustResize. Preserve the login card's dimensions
    // while letting the native viewport and document scroll above the IME.
    const html = document.documentElement;
    let width = innerWidth, height = innerHeight, frame;
    const style = document.createElement('style');
    style.textContent = `
        html[data-hau-legacy-ime] body { overflow-y: auto !important; }
        html[data-hau-legacy-ime] #app > :not(.viewport-too-small) {
            visibility: visible !important; pointer-events: auto !important;
        }
        html[data-hau-legacy-ime] .viewport-too-small { display: none !important; }
        html[data-hau-legacy-ime] .login-page { min-height: var(--hau-login-height) !important; }
        html[data-hau-legacy-ime] .login-card { max-height: calc(var(--hau-login-height) - 28px) !important; }
    `;
    document.head.appendChild(style);
    function update() {
        if (Math.abs(innerWidth - width) > 10 || innerHeight > height) {
            width = innerWidth; height = innerHeight;
        }
        const active = document.activeElement;
        const editing = active && active.matches('input:not([type=button]):not([type=submit]),textarea,[contenteditable=true]');
        const keyboard = editing && width >= 300 && height >= 500 && height - innerHeight > 100;
        html.toggleAttribute('data-hau-legacy-ime', !!keyboard);
        html.style.setProperty('--hau-login-height', `${height}px`);
        if (keyboard) active.scrollIntoView({block:'center', inline:'nearest', behavior:'instant'});
    }
    function schedule() { cancelAnimationFrame(frame); frame = requestAnimationFrame(update); }
    window.addEventListener('resize', schedule);
    document.addEventListener('focusin', schedule);
    document.addEventListener('focusout', schedule);
})();
