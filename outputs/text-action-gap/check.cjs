// Read-only API fixtures. No document or uploaded file is changed.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require(process.env.HAU_PLAYWRIGHT_MODULE);
const id='bbbbbbbb-0000-0000-0000-000000000001';
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.HAU_TEST_CHROMIUM});const results=[];try{
 for(const width of [1366,300])for(const theme of ['light','dark']){
  const context=await browser.newContext({viewport:{width,height:900},reducedMotion:'reduce'});
  const token=[Buffer.from('{"alg":"none"}').toString('base64url'),Buffer.from(JSON.stringify({sub:id,role:'Clerk',exp:Math.floor(Date.now()/1000)+3600})).toString('base64url'),'fixture'].join('.');
  await context.addInitScript(({token,id,theme})=>{if(window===window.top){localStorage.setItem('auth_token',token);localStorage.setItem('hau.theme.account.'+id,theme);}},{token,id,theme});
  const unexpected=[],errors=[];
  await context.route('**/api/**',route=>{const p=new URL(route.request().url()).pathname;
   if(p==='/api/notifications/stream')return route.fulfill({contentType:'text/event-stream',body:'data: {"unreadCount":0}\n\n'});
   if(p==='/api/documents/'+id)return route.fulfill({json:{success:true,data:{id,title:'Kiểm tra tệp đính kèm',docTypeName:'CongVanDen',status:'Draft',createdById:id,minioPath:'',processes:[]}}});
   unexpected.push(p);return route.abort();
  });
  const page=await context.newPage();page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://localhost:5238/documents/'+id);
  const button=page.getByRole('button',{name:'Chọn tệp đính kèm',exact:true});await button.waitFor();await button.scrollIntoViewIfNeeded();
  const metrics=await button.evaluate(b=>{const text=b.previousElementSibling,br=b.getBoundingClientRect(),tr=text.getBoundingClientRect();return {gap:br.top-tr.bottom,left:br.left,right:br.right,width:innerWidth,overflow:document.documentElement.scrollWidth>innerWidth+1};});
  assert(metrics.gap>=16);assert(metrics.left>=0&&metrics.right<=width+1);assert(!metrics.overflow);
  const chooser=page.waitForEvent('filechooser');await button.click();await chooser;
  const dir=path.join(__dirname,'screenshots');fs.mkdirSync(dir,{recursive:true});await page.screenshot({path:path.join(dir,`${width}-${theme}.png`),animations:'disabled'});
  assert.deepEqual(unexpected,[]);assert.deepEqual(errors,[]);results.push({width,theme,...metrics});console.log('PASS',width,theme,metrics);
  await context.close();
 }
 fs.writeFileSync(path.join(__dirname,'verification.json'),JSON.stringify(results,null,2));
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exitCode=1});
