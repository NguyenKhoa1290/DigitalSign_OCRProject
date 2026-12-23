const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const root = path.resolve(__dirname, '../..');
const out = path.resolve(process.env.HAU_KEYBOARD_OUTPUT || path.join(root, 'outputs/native-apps/emulator'));
const serial = process.env.HAU_TEST_DEVICE || 'emulator-5580';
const live = process.env.HAU_LIVE_LOGIN === '1';
const port = process.env.HAU_CDP_PORT || (serial.startsWith('emulator-') ? '9242' : '9241');
const adb = (...args) => execFileSync('C:/Users/Khoa/Tools/platform-tools/adb.exe', ['-s', serial, ...args], { timeout: 60000, maxBuffer: 16*1024*1024 });
const delay = ms => new Promise(resolve => setTimeout(resolve, ms));
class CDP {
    constructor(url) {
        this.socket = new WebSocket(url); this.next = 1; this.pending = new Map(); this.events = new Map();
        this.ready = new Promise((resolve,reject) => { this.socket.addEventListener('open',resolve,{once:true}); this.socket.addEventListener('error',reject,{once:true}); });
        this.socket.addEventListener('message', event => {
            const value = JSON.parse(event.data);
            if (value.id) {
                const p = this.pending.get(value.id); this.pending.delete(value.id);
                if (p) value.error ? p.reject(new Error(JSON.stringify(value.error))) : p.resolve(value.result);
            } else this.events.get(value.method)?.(value.params);
        });
    }
    async send(method,params={}) { await this.ready; const id=this.next++; return new Promise((resolve,reject)=>{this.pending.set(id,{resolve,reject});this.socket.send(JSON.stringify({id,method,params}));}); }
    async evaluate(expression) { const r=await this.send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true}); if(r.exceptionDetails)throw new Error(JSON.stringify(r.exceptionDetails));return r.result.value; }
}
const css = ['app.css','typography.css'].map(name => fs.readFileSync(path.join(root,'Frontend/wwwroot/css',name),'utf8')).join('\n');
const logo = fs.readFileSync(path.join(root,'Frontend/wwwroot/images/hau-logo.png')).toString('base64');
const fixture = `<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>HAU Keyboard Test</title><style>${css}</style></head><body><div id="app"><div class="login-page"><div class="login-card"><div class="login-logo"><div class="login-logo-icon"><img src="data:image/png;base64,${logo}" alt="HAU"></div><div class="login-logo-text"><h1>HAU Documents</h1><p>Hệ thống Quản lý Công văn</p></div></div><h2 class="login-title">Đăng nhập</h2><form><div class="form-group"><label for="username" class="form-label">Mã cán bộ/giảng viên hoặc email</label><input id="username" type="text" class="form-control" placeholder="Nhập mã hoặc email đã xác thực"></div><div class="form-group"><label for="password" class="form-label">Mật khẩu</label><div class="password-wrapper"><input id="password" type="password" class="form-control" placeholder="Nhập mật khẩu"></div></div><button type="button" class="btn btn-primary login-btn">Đăng nhập</button></form><div class="login-links"><a>Quên mật khẩu?</a></div><div class="login-footer"><p>Trường Đại học Kiến trúc Hà Nội</p></div></div></div></div></body></html>`;
function attributes(tag) { return Object.fromEntries([...tag.matchAll(/([\w-]+)="([^"]*)"/g)].map(x=>[x[1],x[2]])); }
function fields() {
    for(let attempt=0;attempt<4;attempt++) {
        adb('shell','uiautomator','dump','/sdcard/hau-keyboard.xml');
        const xml=adb('shell','cat','/sdcard/hau-keyboard.xml').toString();
        fs.writeFileSync(path.join(out,'hierarchy.xml'),xml);
        const found=[...xml.matchAll(/<node\b[^>]*>/g)].map(m=>attributes(m[0])).filter(n=>n.class==='android.widget.EditText').map(n=>{
            const values=[...n.bounds.matchAll(/\d+/g)].map(x=>Number(x[0]));return {...n,box:values};
        });
        if(found.length)return found;
    }
    return [];
}
function keyboardTop() {
    const dump=adb('shell','dumpsys','window','windows').toString();
    fs.writeFileSync(path.join(out,'windows-ime.txt'),dump);
    const blocks=dump.split(/(?=  Window #\d+ Window\{)/);
    const block=blocks.find(b=>/^  Window #\d+ Window\{[^\n]*InputMethod/.test(b));
    const match=block?.match(/(?:mWindowFrames|Frames):.*?frame=\[(\d+),(\d+)\]\[(\d+),(\d+)\]/);
    if(!match) throw new Error('Cannot find IME window bounds');
    const visible=block.match(/mGivenVisibleInsets=\[\d+,(\d+)\]/);
    return Number(match[2]) + Number(visible?.[1] || 0);
}
async function main() {
    fs.mkdirSync(out,{recursive:true});
    for(let i=0;i<90;i++) {
        try { if(adb('shell','getprop','sys.boot_completed').toString().trim()==='1')break; }catch{}
        if(i===89)throw new Error('Emulator did not finish booting');
        await delay(2000);
    }
    if (serial.startsWith('emulator-')) {
        for (const [group,key,value] of [['secure','show_ime_with_hard_keyboard','1'],['global','window_animation_scale','0'],['global','transition_animation_scale','0'],['global','animator_duration_scale','0']]) adb('shell','settings','put',group,key,value);
        adb('shell','input','keyevent','82');
    }
    const version=fs.readFileSync(path.join(__dirname,'AndroidManifest.xml'),'utf8').match(/android:versionName="([^"]+)"/)[1];
    const apk=process.env.HAU_EMULATOR_APK || path.join(root,`outputs/native-apps/emulator/test-apk/HAUDocs-${version}-test.apk`);
    if (!process.env.HAU_SKIP_INSTALL) adb('install','--no-streaming','-r',apk);
    adb('shell','am','force-stop','vn.hau.documents');
    adb('shell','am','start','-n','vn.hau.documents/.MainActivity');
    let pid;
    for(let i=0;i<40;i++) {
        try { pid=adb('shell','pidof','-s','vn.hau.documents').toString().trim(); }
        catch { await delay(500); continue; }
        const sockets=adb('shell','cat','/proc/net/unix').toString();
        if(pid && sockets.includes('webview_devtools_remote_'+pid))break;
        await delay(500);
    }
    adb('forward','tcp:'+port,'localabstract:webview_devtools_remote_'+pid);
    let target;
    for(let i=0;i<30;i++){try{target=(await(await fetch(`http://127.0.0.1:${port}/json/list`)).json()).find(x=>x.type==='page');if(target)break;}catch{}await delay(500);}
    assert(target,'WebView CDP target missing');
    const cdp=new CDP(target.webSocketDebuggerUrl);
    if (!live) cdp.events.set('Fetch.requestPaused', event => {
        void cdp.send('Fetch.fulfillRequest',{requestId:event.requestId,responseCode:200,responseHeaders:[{name:'Content-Type',value:'text/html; charset=utf-8'}],body:Buffer.from(fixture).toString('base64')});
    });
    await cdp.send('Page.enable'); await cdp.send('Runtime.enable');
    if (!live) await cdp.send('Fetch.enable',{patterns:[{urlPattern:'https://hauquanlycongvan.com/*',requestStage:'Request'}]});
    await cdp.send('Page.navigate',{url:'https://hauquanlycongvan.com/login'});
    for(let i=0;i<60;i++){if(await cdp.evaluate('!!document.querySelector("#password")'))break;await delay(250);}
    await delay(1000);
    const metrics=()=>cdp.evaluate('({width:innerWidth,height:innerHeight,dpr:devicePixelRatio,font:getComputedStyle(document.querySelector("#password")).fontSize,inputHeight:document.querySelector("#password").getBoundingClientRect().height,cardHeight:document.querySelector(".login-card").getBoundingClientRect().height,scale:visualViewport.scale,visualHeight:visualViewport.height,visualTop:visualViewport.offsetTop,modern:!!window.__hauModernViewport})');
    const baseline=await metrics(), results=[];
    fs.writeFileSync(path.join(out,'before.png'),adb('exec-out','screencap','-p'));
    for(let index=0;index<2;index++) {
        if(index) { adb('shell','input','keyevent','4'); await delay(400); }
        const nodes=fields(); assert.equal(nodes.length,2,JSON.stringify(nodes));
        const box=nodes[index].box;
        adb('shell','input','tap',String(Math.round((box[0]+box[2])/2)),String(Math.round((box[1]+box[3])/2)));
        await delay(1200);
        adb('shell','input','text',index?'NhapThu123':'kiemthu');
        await delay(1400);
        const shown=adb('shell','dumpsys','input_method').toString();
        fs.writeFileSync(path.join(out,`ime-${index}.txt`),shown);
        const top=keyboardTop();
        const focused=fields().find(n=>n.focused==='true'); assert(focused,'No focused field');
        const after=await metrics();
        const stable=({visualHeight,visualTop,height,...value})=>({...value,...(value.modern?{height}: {})});
        if(!process.env.HAU_RECORD_BASELINE) assert.deepEqual(stable(after),stable(baseline),'Keyboard changed layout viewport, input size or text scale');
        assert(/mInputShown=true/.test(shown),'Keyboard must actually be shown');
        fs.writeFileSync(path.join(out,`field-${index}.png`),adb('exec-out','screencap','-p'));
        results.push({field:index?'password':'username',keyboardTop:top,focusedBounds:focused.box,baseline,after,aboveKeyboard:focused.box[3]<=top});
    }
    adb('shell','input','keyevent','4'); await delay(500);
    assert.deepEqual(await cdp.evaluate('[document.querySelector("#username").value,document.querySelector("#password").value]'),['kiemthu','NhapThu123'],'Input values must survive opening/switching/hiding keyboard');
    if(!process.env.HAU_RECORD_BASELINE) assert.deepEqual(await metrics(),baseline,'Viewport must be restored after hiding keyboard');
    if(live) await cdp.evaluate('document.querySelector("#username").value="";document.querySelector("#password").value="";document.activeElement.blur();');
    fs.writeFileSync(path.join(out,'keyboard-result.json'),JSON.stringify({device:serial,scope:live?'Physical Android device; real domain login page, synthetic input only; no submit':'Android emulator with real IME; HTML login fixture served through CDP, no backend',results},null,2));
    cdp.socket.close();
    if(!process.env.HAU_RECORD_BASELINE) assert(results.every(r=>r.aboveKeyboard),JSON.stringify(results,null,2));
    console.log(process.env.HAU_RECORD_BASELINE ? 'BASELINE recorded; inspect keyboard-result.json' : 'PASS Android IME: both actual focused native input bounds above keyboard');
}
main().catch(error=>{console.error(error);process.exit(1);});
