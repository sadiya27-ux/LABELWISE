import { DurableObject } from 'cloudflare:workers';
import passwordHandler from './worker.js';

// An internal service binding is the only entry to this Worker. Passwords and
// hashes are processed in memory only, never stored in Durable Object storage.
export class PasswordCompute extends DurableObject {
  async fetch(request) {
    return passwordHandler.fetch(request);
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.hostname !== 'auth.internal' || url.pathname !== '/password' || request.method !== 'POST') {
      return new Response('Not found', { status: 404 });
    }
    try {
      const shard = crypto.getRandomValues(new Uint8Array(1))[0] % 32;
      const stub = env.PASSWORD_COMPUTE.getByName('password-' + shard);
      const response = await stub.fetch(new Request(request, { redirect: 'manual' }));
      return response;
    } catch {
      return Response.json({ ok: false }, { status: 503, headers: { 'Cache-Control': 'no-store' } });
    }
  }
};
