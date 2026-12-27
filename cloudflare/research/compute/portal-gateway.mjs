// Public and private-console routes are separate. Flask also enforces host,
// session audience and role independently of this routing layer.
export const CUSTOMER_HOST='labelwise.foodlabel-app.workers.dev';
export const ADMIN_HOST='labelwise-console.foodlabel-app.workers.dev';
const authPaths=new Set(['/login','/register','/forgot-password','/reset-password','/verify-email/confirm']);
const consoleAuth=new Set(['/login','/logout','/forgot-password','/reset-password']);
const notFound=()=>new Response('Not found',{status:404,headers:{'cache-control':'no-store','x-robots-tag':'noindex, nofollow'}});
const reply=(message,status,wait)=>new Response(message,{status,headers:{'cache-control':'no-store','content-type':'text/plain;charset=utf-8','retry-after':String(wait),'x-robots-tag':'noindex, nofollow'}});
function isAdminPath(path){return path==='/admin'||path.startsWith('/admin/')}
function shardFor(request,mode){
  // Stable session routing keeps Flask templates and compiled routes warm.
  // Never use a raw identifier as the object name or record it.
  const cookie=request.headers.get('cookie')||'';
  const session=cookie.match(/(?:^|;\s*)session=([^;]*)/)?.[1]||'';
  const key=mode+':'+(session||request.headers.get('CF-Connecting-IP')||'guest').slice(0,512);
  let hash=2166136261;for(let i=0;i<key.length;i++){hash^=key.charCodeAt(i);hash=Math.imul(hash,16777619)}
  return (hash>>>0)%32;
}
function anonymousHome(request,url){
  return (request.method==='GET'||request.method==='HEAD')&&url.pathname==='/'&&!url.search&&!request.headers.has('cookie')&&!request.headers.has('authorization');
}
export async function portalFetch(request,env,mode) {
  const url=new URL(request.url);
  const consoleMode=mode==='admin';
  if(url.hostname!==(consoleMode?ADMIN_HOST:CUSTOMER_HOST)) return notFound();
  let path;
  try{path=decodeURIComponent(url.pathname)}catch{return notFound()}
  // Reject encoded path separators, alternate slashes and traversal before WSGI.
  if(path.includes('\\')||path.split('/').some(s=>s==='..'||s==='.'))return notFound();
  if(path==='/_labelwise-guest.html')return notFound();
  if(path.startsWith('/static/'))return env.ASSETS.fetch(request);
  if(!consoleMode&&anonymousHome(request,url)){
    const response=await env.ASSETS.fetch(new Request(new URL('/_labelwise-guest.html',url),{method:request.method}));
    if(response.ok){
      const headers=new Headers(response.headers);headers.set('cache-control','no-cache');headers.set('x-content-type-options','nosniff');headers.set('x-frame-options','DENY');headers.set('referrer-policy','same-origin');
      return new Response(response.body,{status:response.status,headers});
    }
  }
  if(consoleMode){
    if(path==='/'&&(request.method==='GET'||request.method==='HEAD'))return new Response(null,{status:302,headers:{location:'/admin/','cache-control':'no-store','x-robots-tag':'noindex, nofollow'}});
    if(!isAdminPath(path)&&!consoleAuth.has(path))return notFound();
  }else if(isAdminPath(path)||path==='/admin-login'){
    return notFound();
  }
  try{
    if(request.method==='POST'&&(authPaths.has(path.replace(/\/$/,''))||path.startsWith('/reset-password/'))){
      const key=request.headers.get('CF-Connecting-IP')||'unknown';
      if(!(await env.AUTH_RATE.limit({key})).success)return reply('Too many requests. Please wait a minute.',429,60);
    }
    if(request.method==='POST'&&path==='/analyzer/barcode'){
      if(!env.BARCODE_RATE||!(await env.BARCODE_RATE.limit({key:'catalog-lookups'})).success)return reply('Catalog is busy. Please wait a minute.',429,60);
    }
    if(typeof env.SECRET_KEY!=='string'||env.SECRET_KEY.length<32||!env.BREVO_API_KEY)return reply('Service temporarily unavailable.',503,5);
    const shard=shardFor(request,mode);
    const stub=env.APP_COMPUTE.getByName('app-'+shard);
    return await stub.dispatch(new Request(request,{redirect:'manual'}),{session_key:env.SECRET_KEY,mail_key:env.BREVO_API_KEY});
  }catch{
    return reply('LabelWise is temporarily busy. Please try again.',503,5);
  }
}
