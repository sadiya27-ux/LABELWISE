import test from 'node:test';
import assert from 'node:assert/strict';
import {portalFetch,CUSTOMER_HOST,ADMIN_HOST} from './portal-gateway.mjs';
import consoleEdge from './console-edge.mjs';
const fixtures=()=>{let hits=0;const env={SECRET_KEY:'synthetic-credential-for-test-not-production',BREVO_API_KEY:'fixture',AUTH_RATE:{limit:async()=>({success:true})},BARCODE_RATE:{limit:async()=>({success:true})},ASSETS:{fetch:async()=>new Response('asset')},APP_COMPUTE:{getByName:()=>({dispatch:async(r,cfg)=>{hits++;assert.equal(r.redirect,'manual');return new Response('fixture',{status:200})}})}};return {env,hits:()=>hits}};
const req=(host,p,method='GET')=>new Request('https://'+host+p,{method});
test('customer cannot access administrative API or page',async()=>{const {env,hits}=fixtures();for(const p of ['/admin','/admin/','/admin/settings','/ad%6din/users/delete/1','/admin-login'])assert.equal((await portalFetch(req(CUSTOMER_HOST,p),env,'customer')).status,404);assert.equal(hits(),0)});
test('console cannot serve customer pages and cannot be invoked on customer hostname',async()=>{const {env,hits}=fixtures();for(const p of ['/register','/settings','/analyzer/','/products/saved','/profile'])assert.equal((await portalFetch(req(ADMIN_HOST,p),env,'admin')).status,404);assert.equal((await portalFetch(req(CUSTOMER_HOST,'/admin/'),env,'admin')).status,404);assert.equal(hits(),0)});
test('console root and login flow stay on console origin',async()=>{const {env,hits}=fixtures();const r=await portalFetch(req(ADMIN_HOST,'/'),env,'admin');assert.equal(r.status,302);assert.equal(r.headers.get('location'),'/admin/');assert.equal((await portalFetch(req(ADMIN_HOST,'/login','POST'),env,'admin')).status,200);assert.equal(hits(),1)});
test('customer login has no gateway redirect to admin',async()=>{const {env}=fixtures();env.APP_COMPUTE.getByName=()=>({dispatch:async()=>new Response(null,{status:302,headers:{location:'/'}})});const r=await portalFetch(req(CUSTOMER_HOST,'/login?next=/admin/','POST'),env,'customer');assert.equal(r.headers.get('location'),'/')});
test('console front worker only allows its own hostname and preserves redirect',async()=>{let called=0;const env={CORE:{fetch:async r=>{called++;assert.equal(new URL(r.url).hostname,ADMIN_HOST);assert.equal(r.redirect,'manual');return new Response(null,{status:302,headers:{location:'/admin/'}})}}};assert.equal((await consoleEdge.fetch(req(CUSTOMER_HOST,'/'),env)).status,404);assert.equal(called,0);assert.equal((await consoleEdge.fetch(req(ADMIN_HOST,'/'),env)).status,302);assert.equal(called,1)});
test('stable session is routed to the same bounded compute shard',async()=>{
 const {env}=fixtures();const names=[];
 env.APP_COMPUTE.getByName=name=>{names.push(name);return {dispatch:async()=>new Response('ok')}};
 for(const path of ['/settings','/products/saved','/analyzer/history']) {
   const r=new Request('https://'+CUSTOMER_HOST+path,{headers:{Cookie:'session=synthetic-session-only'}});
   assert.equal((await portalFetch(r,env,'customer')).status,200);
 }
 assert.equal(new Set(names).size,1);assert.match(names[0],/^app-\d+$/);
});
test('guest homepage asset bypasses compute but authenticated home does not',async()=>{
 const {env,hits}=fixtures();
 let path;
 env.ASSETS.fetch=async r=>{path=new URL(r.url).pathname;return new Response('static fixture')};
 assert.equal(await (await portalFetch(req(CUSTOMER_HOST,'/'),env,'customer')).text(),'static fixture');
 assert.equal(path,'/_labelwise-guest.html');assert.equal(hits(),0);
 const signed=new Request('https://'+CUSTOMER_HOST+'/',{headers:{Cookie:'session=synthetic'}});
 assert.equal((await portalFetch(signed,env,'customer')).status,200);assert.equal(hits(),1);
 assert.equal((await portalFetch(req(CUSTOMER_HOST,'/_labelwise-guest.html'),env,'customer')).status,404);
});
