import test from 'node:test';
import assert from 'node:assert/strict';
import gateway from './edge.mjs';

function config({allowed=true, fail=false}={}) {
  let hits=0;
  const env={
    AUTH_RATE:{limit:async()=>({success:allowed})},
    ASSETS:{fetch:async()=>new Response('asset')},
    APP_COMPUTE:{getByName(name){
      assert.match(name,/^app-\d+$/);
      return {fetch:async req=>{
        hits++;
        assert.equal(req.redirect,'manual');
        if(fail) throw Error('fixture');
        return new Response(await req.text(),{status:302,headers:{
          location:'/settings','set-cookie':'session=fixture; Secure; HttpOnly'
        }});
      }};
    }}
  };
  return {env,hits:()=>hits};
}
test('assets bypass compute',async()=>{
  const {env,hits}=config();
  const res=await gateway.fetch(new Request('https://fixture.invalid/static/logo.png'),env);
  assert.equal(await res.text(),'asset');
  assert.equal(hits(),0);
});
test('manual redirect and session cookie survive',async()=>{
  const {env,hits}=config();
  const res=await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env);
  assert.equal(res.status,302);
  assert.equal(res.headers.get('location'),'/settings');
  assert.match(res.headers.get('set-cookie'),/HttpOnly/);
  assert.equal(await res.text(),'fixture');
  assert.equal(hits(),1);
});
test('rate limit blocks password work',async()=>{
  const {env,hits}=config({allowed:false});
  const res=await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env);
  assert.equal(res.status,429);
  assert.equal(hits(),0);
});
test('failed POST never gets replayed',async()=>{
  const {env,hits}=config({fail:true});
  const res=await gateway.fetch(new Request('https://fixture.invalid/login',{method:'POST',body:'fixture'}),env);
  assert.equal(res.status,503);
  assert.equal(hits(),1);
});
