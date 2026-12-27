import { chromium } from 'playwright-core';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
const base=process.env.QA_ADMIN_URL || 'http://localhost:8765';
const browser=await chromium.launch({executablePath:process.env.QA_CHROME_PATH||undefined,headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
const dir=process.env.QA_ADMIN_OUTPUT||'.qa/admin-browser';
fs.mkdirSync(dir,{recursive:true});
let checks=0;
for(const width of [360,1440]){
 const context=await browser.newContext({viewport:{width,height:844},isMobile:width<700,deviceScaleFactor:1,reducedMotion:'reduce'});
 const page=await context.newPage();
 page.on('pageerror',e=>console.error('Browser error:',e.message));
 const go=async (selector,heading)=>{await page.locator(selector).click();await page.getByRole('heading',{name:heading,exact:true}).waitFor();checks++};
 await page.goto(base+'/login');
 await page.locator('input[name=email]').fill('admin@example.com');
 await page.locator('input[name=password]').fill('FixturePass123!');
 await page.locator('button[type=submit]').click();
 await page.getByRole('heading',{name:'Overview',exact:true}).waitFor();
 assert.equal(await page.locator('.admin-workspace-nav a').count(),4);checks++;
 assert.equal(await page.locator('.mode-sun').first().isVisible(),true);
 assert.equal(await page.locator('.mode-moon').first().isVisible(),false);checks++;
 for(const theme of ['light','dark']){
  if(theme==='dark'){await page.locator('button.theme-toggle').click();assert.equal(await page.locator('.mode-moon').first().isVisible(),true);assert.equal(await page.locator('.mode-sun').first().isVisible(),false);checks++}
  for(const [key,title] of [['overview','Overview'],['accounts','Accounts'],['catalog','Food catalog'],['settings','Admin settings']]){
   await go('.admin-workspace-nav [data-workspace-tab='+key+']',title);
   assert.equal(await page.locator('.admin-workspace-nav [aria-current=page]').getAttribute('data-workspace-tab'),key);checks++;
   const overflow=await page.evaluate(()=>document.documentElement.scrollWidth-document.documentElement.clientWidth);assert.ok(overflow<=2,'Horizontal overflow '+key+': '+overflow);checks++;
   await page.addScriptTag({path:path.resolve('node_modules/axe-core/axe.min.js')});const violations=await page.evaluate(async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}});return r.violations.map(v=>({id:v.id,targets:v.nodes.map(n=>n.target)}))});
   assert.deepEqual(violations,[],key+' '+theme+' '+width+' '+JSON.stringify(violations));checks++;
   await page.screenshot({path:path.join(dir,`${key}-${width}-${theme}.png`),fullPage:true});
  }
  await go('.admin-workspace-nav [data-workspace-tab=accounts]','Accounts');
  await page.locator('.portal-search input[name=q]').fill('Demo Customer');await page.locator('.portal-search button').click();await page.getByText('customer@example.com',{exact:true}).waitFor();assert.equal(await page.locator('.workspace-user').count(),1);checks++;
  await go('.admin-workspace-nav [data-workspace-tab=catalog]','Food catalog');
  await go('a.workspace-row[href="/admin/ingredients"]','Ingredient Management');assert.equal(await page.locator('.admin-workspace-nav [aria-current=page]').getAttribute('data-workspace-tab'),'catalog');checks++;
  await go('.admin-workspace-nav [data-workspace-tab=catalog]','Food catalog');
  await go('a.workspace-row[href="/admin/?section=quality"]','Data quality');checks++;
  await go('.admin-workspace-nav [data-workspace-tab=overview]','Overview');
  if(width<700){
   await page.evaluate(()=>{const root=document.querySelector('main.container');const send=(type,x)=>{const t=new Touch({identifier:1,target:root,clientX:x,clientY:300});root.dispatchEvent(new TouchEvent(type,{bubbles:true,touches:type==='touchstart'?[t]:[],changedTouches:[t]}))};send('touchstart',290);send('touchend',95)});
   await page.getByRole('heading',{name:'Accounts',exact:true}).waitFor();checks++;
   await page.evaluate(()=>{const root=document.querySelector('main.container');const send=(type,x)=>{const t=new Touch({identifier:1,target:root,clientX:x,clientY:300});root.dispatchEvent(new TouchEvent(type,{bubbles:true,touches:type==='touchstart'?[t]:[],changedTouches:[t]}))};send('touchstart',95);send('touchend',290)});
   await page.getByRole('heading',{name:'Overview',exact:true}).waitFor();checks++;
  }
 }
 await context.close();
}
await browser.close();console.log(checks+' logged-in browser assertions passed');
