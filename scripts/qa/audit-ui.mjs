import { chromium } from "playwright-core";
import fs from 'node:fs';
import path from 'node:path';
import http from 'node:http';
const base=path.resolve(process.argv[2]||'.qa/ui-fixtures');
const output=process.argv[3]||'.qa/ui-audit';
const widths=[390,1440];
const mime={'.html':'text/html','.css':'text/css','.js':'application/javascript','.png':'image/png','.gz':'application/gzip'};
const server=http.createServer((req,res)=>{
  const file=path.resolve(base,'.'+new URL(req.url,'http://127.0.0.1').pathname);
  if(!file.startsWith(base+path.sep)||!fs.existsSync(file)||!fs.statSync(file).isFile()){res.writeHead(404);res.end();return;}
  res.setHeader('Content-Type',mime[path.extname(file)]||'application/octet-stream');
  fs.createReadStream(file).pipe(res);
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
const root='http://127.0.0.1:'+server.address().port;
const names=fs.readdirSync(base).filter(x=>x.endsWith('.html')).map(x=>x.slice(0,-5)).sort();
fs.mkdirSync(output,{recursive:true});
const browser=await chromium.launch({...(process.env.QA_CHROME_PATH?{executablePath:process.env.QA_CHROME_PATH}:{}),headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--disable-gpu']});
let findings=[];
for(const width of widths){
 for(const theme of ['light','dark']){
  const ctx=await browser.newContext({viewport:{width,height:844},isMobile:width<700,deviceScaleFactor:1,reducedMotion:'reduce'});
  await ctx.addInitScript(t=>{sessionStorage.setItem('labelwise-theme-v2',t)},theme);
  const page=await ctx.newPage();
  for(const name of names){
   try{
    await page.goto(root+'/'+name+'.html',{waitUntil:'load',timeout:15000});
    await page.addScriptTag({path:path.resolve('node_modules/axe-core/axe.min.js')});
    await page.locator('body').waitFor({state:'visible'});
    if(name.includes('settings')){const summaries=page.locator('.settings-privacy-detail summary');if(await summaries.count())await summaries.first().click();}
    if(process.env.QA_SCREENSHOTS==='1')await page.screenshot({path:path.join(output,`${name}-${width}-${theme}.png`),fullPage:true,animations:'disabled'});
    const axe=await page.evaluate(async()=>{const {violations,incomplete}=await window.axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','best-practice']}});return {violations:violations.map(v=>({id:v.id,impact:v.impact,nodes:v.nodes.map(n=>({target:n.target,summary:n.failureSummary?.slice(0,180)}))})),incomplete:incomplete.map(v=>({id:v.id,count:v.nodes.length}))}});
    const custom=await page.evaluate(()=>{
      const visible=e=>e.getClientRects().length&&getComputedStyle(e).visibility!=='hidden';
      const heads=[...document.querySelectorAll('main h1,main h2,main h3')].filter(visible).map(e=>({tag:e.tagName,text:e.textContent.trim().replace(/\s+/g,' ')}));
      const duplicates=heads.filter((h,i)=>heads.slice(0,i).some(t=>t.text===h.text));
      const ratio=(a,b)=>{const L=c=>c.slice(0,3).map(x=>x/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4).reduce((s,x,i)=>s+x*[.2126,.7152,.0722][i],0);return (Math.max(L(a),L(b))+.05)/(Math.min(L(a),L(b))+.05)};
      const colors=s=>[...s.matchAll(/rgba?\(([^)]+)\)/g)].map(m=>m[1].split(/[,\s/]+/).filter(Boolean).map(Number));
      const desc=e=>e.tagName.toLowerCase()+'.'+(typeof e.className==='string'?e.className.trim().split(/\s+/).join('.'):'');
      const bg=e=>{for(let p=e;p;p=p.parentElement){const s=getComputedStyle(p);const gs=colors(s.backgroundImage).filter(c=>c[3]!==0);if(gs.length)return {c:gs,source:desc(p)};const cs=colors(s.backgroundColor);if(cs.length&&cs[0][3]!==0)return {c:cs,source:desc(p)}}return {c:[[255,255,255]],source:'fallback'}};
      const textFails=[];for(const el of document.querySelectorAll('main *,nav *')){
       if(el.closest('svg')||['SCRIPT','STYLE','OPTION','NOSCRIPT'].includes(el.tagName)||!visible(el)||el.disabled)continue;
       const t=[...el.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent.trim()).join(' ').trim();if(!t)continue;
       const s=getComputedStyle(el),c=colors(s.color)[0];if(!c||parseFloat(s.fontSize)===0)continue;const b=bg(el);const cr=Math.min(...b.c.map(x=>ratio(c,x)));const min=(parseFloat(s.fontSize)>=24||(parseFloat(s.fontSize)>=18.66&&parseFloat(s.fontWeight)>=700))?3:4.5;if(cr<min)textFails.push({el:desc(el),text:t.slice(0,45),ratio:Math.round(cr*100)/100,bg:b.source,color:s.color});
      }
      return {heads,duplicates,textFails,overflow:document.documentElement.scrollWidth-document.documentElement.clientWidth}
    });
    findings.push({name,width,theme,axe,custom});
    console.log(name,width,theme,'violations',axe.violations.length,'contrast',custom.textFails.length,'dupes',custom.duplicates.length);
   }catch(err){findings.push({name,width,theme,error:String(err)});console.error(name,String(err))}
  }
  await ctx.close();
 }
}
await browser.close();server.close();fs.writeFileSync(path.join(output,'audit.json'),JSON.stringify(findings,null,2));
const failed=findings.filter(x=>x.error||x.axe?.violations?.length||x.custom?.textFails?.length||x.custom?.duplicates?.length||x.custom?.overflow>2);
console.log('Audited views:',findings.length,'Flagged views:',failed.length);
if(failed.length){for(const x of failed)console.error(x.name,x.width,x.theme,x.error||JSON.stringify({axe:x.axe.violations,custom:x.custom}));process.exitCode=1;}
