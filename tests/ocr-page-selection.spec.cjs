// Existing-document OCR only; fixture APIs never call the cloud or mutate real documents.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const {chromium}=require(process.env.HAU_PLAYWRIGHT_MODULE||'playwright');
const base=process.env.HAU_TEST_WEB||'http://localhost:5227';
const id='bbbbbbbb-0000-0000-0000-000000000001',version='cccccccc-0000-0000-0000-000000000001';
async function run(browser,width,role){
 const context=await browser.newContext({viewport:{width,height:850}});
 const token=[Buffer.from('{"alg":"none"}').toString('base64url'),Buffer.from(JSON.stringify({sub:id,name:'Document OCR fixture',role,exp:Math.floor(Date.now()/1000)+3600})).toString('base64url'),'fixture'].join('.');
 await context.addInitScript(t=>{if(window===window.top)localStorage.setItem('auth_token',t)},token);
 const doc={id,title:'Existing document',docTypeName:'CongVanDen',status:'Draft',createdById:id,concurrencyVersion:version,minioPath:'documents/source.pdf',fileName:'source.pdf',fileContentType:'application/pdf',processes:[]};
 let job=null,models=0;const calls=[],unexpected=[],errors=[];
 await context.route('**/api/**',async route=>{
  const req=route.request(),p=new URL(req.url()).pathname;
  if(p==='/api/notifications/stream')return route.fulfill({contentType:'text/event-stream',body:'data: {"unreadCount":0}\n\n'});
  if(p==='/api/documents')return route.fulfill({json:{success:true,data:{items:[],totalCount:0,page:1,pageSize:15}}});
  if(p==='/api/documents/types')return route.fulfill({json:{success:true,data:[]}});
  if(p==='/api/documents/'+id)return route.fulfill({json:{success:true,data:doc}});
  if(p.endsWith('/ocr-jobs/latest'))return route.fulfill({json:{success:true,data:job}});
  if(p.endsWith('/file'))return route.fulfill({contentType:'application/pdf',body:Buffer.from('%PDF-1.4\n%%EOF')});
  if(p==='/api/ocr/llm/models'){models++;return route.fulfill({json:{success:true,data:[{id:'gemini-first',displayName:'Model thứ nhất'},{id:'gemini-second',displayName:'Model thứ hai'}]}})}
  if(p===`/api/ocr/llm/documents/${id}/input-info`){assert.equal(req.postDataJSON().expectedVersion,version);return route.fulfill({json:{totalPages:89}})}
  if(p===`/api/documents/${id}/ocr-jobs`&&req.method()==='POST'){
   calls.push(req.postDataJSON());
   if(calls.length===1)return route.fulfill({status:429,json:{message:'Hết hạn mức fixture; chọn model khác.'}});
   job={id:'dddddddd-0000-0000-0000-000000000001',documentId:id,status:'Queued',modelId:'gemini-second',pages:'2,6'};
   return route.fulfill({status:202,json:{success:true,data:job}});
  }
  unexpected.push(req.method()+' '+p);return route.abort();
 });
 const page=await context.newPage();page.setDefaultTimeout(25000);page.on('pageerror',e=>errors.push(e.message));
 try{
  await page.goto(base+'/documents/ocr-scan');await page.waitForURL(base+'/documents');
  await page.getByRole('heading',{name:'Danh sách Công văn',exact:true}).waitFor();
  assert.equal(models,0);assert.equal(await page.locator('a[href="/documents/ocr-scan"]').count(),0);
  const bar=page.locator('flight-taskbar');assert(!(await bar.getAttribute('routes')).split('|').includes('/documents/ocr-scan'));
  assert.equal((await bar.getAttribute('routes')).split('|').length,role==='Clerk'?4:5);
  await page.goto(base+'/documents/'+id);await page.getByRole('heading',{name:doc.title,exact:true}).waitFor();
  if(width===300)await page.evaluate(()=>document.documentElement.dataset.theme='dark');
  await page.locator('.document-actions').getByRole('button',{name:'Chạy OCR',exact:true}).click();
  const panel=page.locator('#document-gemini-ocr');await panel.getByText('Tài liệu có 89 trang.',{exact:true}).waitFor();
  assert.equal(await panel.locator('input[type=file]').count(),0);
  await panel.getByRole('button',{name:'Chạy OCR',exact:true}).click();
  const dialog=page.getByRole('dialog'),confirm=dialog.getByRole('button',{name:'Gửi yêu cầu OCR',exact:true});
  await dialog.getByRole('button',{name:'5 trang đầu',exact:true}).click();assert.equal(await dialog.locator('#ocr-pages').inputValue(),'1-5');
  await dialog.locator('#ocr-pages').fill('1-6');assert(await confirm.isDisabled());
  await dialog.locator('#ocr-pages').fill('90');assert(await confirm.isDisabled());
  await dialog.locator('#ocr-pages').fill('6,2,2');await confirm.click();
  await dialog.getByRole('alert').filter({hasText:'Hết hạn mức fixture'}).waitFor();
  assert.equal(await dialog.locator('#ocr-pages').inputValue(),'6,2,2');
  await dialog.locator('#ocr-dialog-model').click();await dialog.getByRole('option',{name:'Model thứ hai',exact:true}).click();
  if(process.env.HAU_TEST_ARTIFACTS){fs.mkdirSync(process.env.HAU_TEST_ARTIFACTS,{recursive:true});await page.screenshot({path:path.join(process.env.HAU_TEST_ARTIFACTS,`document-only-${role}-${width}.png`),animations:'disabled'})}
  await confirm.click();await page.getByText('Đã xếp hàng OCR.',{exact:false}).waitFor();
  assert.deepEqual(calls,[{expectedVersion:version,modelId:'gemini-first',pages:'2,6'},{expectedVersion:version,modelId:'gemini-second',pages:'2,6'}]);
  assert.deepEqual(unexpected,[]);assert.deepEqual(errors,[]);assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  console.log(`PASS ${role} ${width}px: legacy redirect, no OCR tab, attached source, 5-page limit, model retry and queued job`);
 }finally{await context.close()}
}
(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.HAU_TEST_CHROMIUM});try{for(const width of [1366,300])for(const role of ['Clerk','Admin'])await run(browser,width,role)}finally{await browser.close()}})().catch(e=>{console.error(e);process.exitCode=1});
