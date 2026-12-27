import test from 'node:test';
import assert from 'node:assert/strict';
import gateway from './rpc-edge.mjs';

function config({allowed=true, fail=false}={}) {
  let hits=0;
  const fixture={session_key:'synthetic-only-session-key-should-never-be-used-live',mail_key:'synthetic-mail-key'};
  const env={
    SECRET_KEY:fixture.session_key,BREVO_API_KEY:fixture.mail_key,
    AUTH_RATE:{limit:async()=>({success:allowed})},
    ASSETS:{fetch:async()=>new Response('asset')},
    APP_COMPUTE:{getByName(name){
      assert.match(name,/^app-\d+$/);
      return {dispatch:async(req,settings)=>{
        hits++;
        assert.equal(req.redirect,'manual');
        assert.deepEqual(settings,fixture);
        assert.equal(req.headers.get('secret-key'),null);
        assert.equal(req.headers.get('brevo-api-key'),null);
        if(fail)throw Error("fixture");
        return new Response(await req.text(),{status:302,headers:{location:'/settings','set-cookie':'session=fixture; Secure; HttpOnly'}});
      }};
    }}
  };return {env,hits:()=>hits};
}
test('assets are direct',async()=>{const {env,hits}=config();assert.equal(await (await gateway.fetch(new Request('https://fixture.invalid/static/style.css'),env)).text(),'asset');assert.equal(hits(),0)});
test('session config stays private and redirect is not followed',async()=>{const {env,hits}=config();let r=await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env);assert.equal(r.status,302);assert.equal(r.headers.get('location'),'/settings');assert.match(r.headers.get('set-cookie'),/HttpOnly/);assert.equal(await r.text(),'fixture');assert.equal(hits(),1)});
test('rate-limited login never invokes backend',async()=>{const {env,hits}=config({allowed:false});assert.equal((await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env)).status,429);assert.equal(hits(),0)});
test('missing secret fails closed',async()=>{const {env,hits}=config();delete env.BREVO_API_KEY;assert.equal((await gateway.fetch(new Request('https://fixture.invalid/login'),env)).status,503);assert.equal(hits(),0)});
test('no replay after backend error',async()=>{const {env,hits}=config({fail:true});assert.equal((await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env)).status,503);assert.equal(hits(),1)});
test('admin sign-in returns to the workspace rather than customer homepage',async()=>{
  const {env}=config();
  env.APP_COMPUTE.getByName=()=>({dispatch:async()=>new Response(null,{status:302,headers:{location:'/','set-cookie':'session=fixture; Secure; HttpOnly'}})});
  const result=await gateway.fetch(new Request('https://fixture.invalid/login?next=%2Fadmin%2F',{method:'POST',body:'fixture'}),env);
  assert.equal(result.status,302); assert.equal(result.headers.get('location'),'/admin/'); assert.match(result.headers.get('set-cookie'),/HttpOnly/);
});
test('admin sign-in never forwards unverified, failed, or external redirects',async()=>{
  const {env}=config();
  env.APP_COMPUTE.getByName=()=>({dispatch:async()=>new Response('not verified',{status:302,headers:{location:'/login'}})});
  let r=await gateway.fetch(new Request('https://fixture.invalid/login?next=%2Fadmin%2F',{method:'POST',body:'fixture'}),env);
  assert.equal(r.headers.get('location'),'/login');
  env.APP_COMPUTE.getByName=()=>({dispatch:async()=>new Response(null,{status:302,headers:{location:'/'}})});
  r=await gateway.fetch(new Request('https://fixture.invalid/login?next=https%3A%2F%2Fevil.invalid',{method:'POST',body:'fixture'}),env);
  assert.equal(r.headers.get('location'),'/');
});
test('public catalog lookup fails closed when rate limiting is unavailable',async()=>{
  const {env,hits}=config();
  const response=await gateway.fetch(new Request('https://fixture.invalid/analyzer/barcode',{method:'POST',body:'fixture'}),env);
  assert.equal(response.status,429);assert.equal(hits(),0);
});
