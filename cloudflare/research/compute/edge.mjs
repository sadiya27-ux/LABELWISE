// Public gateway candidate. The private Flask compute Worker needs its own
// configured secret bindings. Never forward secret values in HTTP headers.
const limitedPaths = new Set(['/login','/register','/forgot-password','/reset-password','/verify-email/confirm']);
const reply = (message,status,wait) => new Response(message,{status,headers:{
  'content-type':'text/plain; charset=utf-8','cache-control':'no-store',
  'retry-after':String(wait),'x-content-type-options':'nosniff'
}});
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname.startsWith('/static/')) return env.ASSETS.fetch(request);
    try {
      if (request.method === 'POST' && limitedPaths.has(url.pathname.replace(/\/$/,''))) {
        const key = request.headers.get('CF-Connecting-IP') || 'unknown';
        if (!(await env.AUTH_RATE.limit({key})).success) {
          return reply('Too many requests. Please wait a minute.',429,60);
        }
      }
      const shard = crypto.getRandomValues(new Uint8Array(1))[0] % 32;
      const compute = env.APP_COMPUTE.getByName('app-'+shard);
      return await compute.fetch(new Request(request,{redirect:'manual'}));
    } catch {
      // Do not automatically retry a mutation that might have committed.
      return reply('LabelWise is temporarily busy. Please try again.',503,5);
    }
  }
};
