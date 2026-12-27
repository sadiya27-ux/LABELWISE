// Keep the existing encrypted session and mail bindings on the public gateway.
const limited = new Set(['/login','/register','/forgot-password','/reset-password','/verify-email/confirm']);
const reply=(body,status,wait)=>new Response(body,{status,headers:{"cache-control":"no-store","content-type":"text/plain;charset=utf-8","retry-after":String(wait)}});
export default {
  async fetch(request,env) {
    const url = new URL(request.url);
    const path = url.pathname;
    if(path.startsWith('/static/')) return env.ASSETS.fetch(request);
    try {
      if(request.method==='POST'&&(limited.has(path.replace(/\/$/,''))||path.startsWith('/reset-password/'))) {
        const key=request.headers.get('CF-Connecting-IP')||'unknown';
        if(!(await env.AUTH_RATE.limit({key})).success) return reply('Too many requests. Please wait a minute.',429,60);
      }
      if(request.method==='POST'&&path==='/analyzer/barcode') {
        if(!env.BARCODE_RATE||!(await env.BARCODE_RATE.limit({key:'catalog-lookups'})).success) return reply('Catalog is busy. Please wait a minute.',429,60);
      }
      if(typeof env.SECRET_KEY!=='string'||env.SECRET_KEY.length<32||!env.BREVO_API_KEY) return reply('Service temporarily unavailable.',503,5);
      // RPC keeps the configuration out of HTTP headers and URLs. Never log it.
      const shard=crypto.getRandomValues(new Uint8Array(1))[0]%32;
      const stub=env.APP_COMPUTE.getByName('app-'+shard);
      const response=await stub.dispatch(new Request(request,{redirect:'manual'}),{session_key:env.SECRET_KEY,mail_key:env.BREVO_API_KEY});
      // The admin entry already redirects to /login?next=/admin/. Only honor
      // that exact internal destination, and leave role authorization to Flask.
      if(path==='/login'&&url.searchParams.get('next')==='/admin/'&&
          response.status===302&&response.headers.get('location')==='/') {
        const headers=new Headers(response.headers);
        headers.set('location','/admin/');
        return new Response(response.body,{status:302,headers});
      }
      return response;
    } catch {
      // No mutation replay. The first request could have committed.
      return reply('LabelWise is temporarily busy. Please try again.',503,5);
    }
  }
}
