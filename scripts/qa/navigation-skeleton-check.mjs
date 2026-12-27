import {chromium} from 'playwright-core';
import assert from 'node:assert/strict';
const browser=await chromium.launch({executablePath:process.env.QA_CHROME_PATH||'/usr/bin/chromium',headless:true,args:['--no-sandbox','--disable-dev-shm-usage']});
let checks=0;
for(const [host,email,nav,keys] of [
 ['127.0.0.1','customer@example.com','.portal-dock','products,scan,history,settings,home'],
 ['localhost','admin@example.com','.admin-workspace-nav','accounts,catalog,settings,overview']
]){
 for(const width of [390,1440]){
  const ctx=await browser.newContext({viewport:{width,height:844},isMobile:width<700,hasTouch:width<700,deviceScaleFactor:1,reducedMotion:'reduce'});
  const p=await ctx.newPage();
  await p.goto('http://'+host+':8765/login');
  await p.locator('input[name=email]').fill(email);await p.locator('input[name=password]').fill('FixturePass123!');
  await p.locator('button[type=submit]').click();
  await p.locator(nav).waitFor();
  for(const theme of ['light','dark']){
   if(theme==='dark')await p.evaluate(()=>{document.documentElement.dataset.theme='dark';sessionStorage.setItem('labelwise-theme-v2','dark')});
   for(const key of keys.split(',')){
    const a=p.locator(nav+' [data-'+(host==='localhost'?'workspace-tab':'route-skeleton')+'="'+key+'"]');
    const href=await a.getAttribute('href');
    const target=new URL(href,p.url()).href;
    // Block default navigation at window (after the document's click handler).
    // This makes the actual click's transient layout observable, then run a real navigation.
    await p.evaluate(()=>window.addEventListener('click',e=>e.preventDefault(),{once:true}));
    await a.click();
    await p.locator('.route-skeleton').waitFor({state:'visible'});
    assert.equal(await p.locator('main.container').getAttribute('aria-busy'),'true');
    assert.equal(await p.getByText('Opening…',{exact:true}).count(),0);
    assert.ok(await p.locator(nav).isVisible());
    assert.ok(await p.locator('.route-skeleton .sk-line').count()>0);
    if(key==='scan')assert.equal(await p.locator('.route-skeleton .sk-scan').count(),1);
    if(['products','history','settings'].includes(key))assert.ok(await p.locator('.route-skeleton .sk-row').count()>0);
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+2));
    if(key==='scan'&&width===390)await p.screenshot({path:'/tmp/labelwise-skeleton-'+theme+'.png'});
    checks++;
    await p.evaluate(()=>window.dispatchEvent(new Event('pageshow')));
    assert.equal(await p.locator('.route-skeleton').isVisible(),false);
    await a.click();
    await p.waitForURL(target);
    await p.locator(nav+' [aria-current=page]').waitFor();
    assert.equal(await p.locator('.route-skeleton').isVisible(),false);
    assert.equal(await p.locator('main.container').getAttribute('aria-busy'),null);
    checks++;
   }
  }
  await ctx.close()
 }
}
await browser.close();console.log(checks+' navigation skeleton assertions passed');
