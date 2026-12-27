// Console hostname has its own host-only session cookie. No credentials are
// installed here; the internal named gateway retains the encrypted bindings.
const HOST='labelwise-console.foodlabel-app.workers.dev';
export default {
  async fetch(request,env) {
    if(new URL(request.url).hostname!==HOST)return new Response('Not found',{status:404});
    try{return await env.CORE.fetch(new Request(request,{redirect:'manual'}))}
    catch{return new Response('Administration is temporarily unavailable.',{status:503,headers:{'cache-control':'no-store','retry-after':'5','x-robots-tag':'noindex, nofollow'}})}
  }
};
