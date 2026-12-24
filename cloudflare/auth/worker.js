import { randomBytes, scrypt, timingSafeEqual } from 'node:crypto';
import { Buffer } from 'node:buffer';

// Keep Werkzeug's original scrypt format and work factors. This service is
// private to the main Flask Worker and never handles public requests.
const METHOD = 'scrypt:32768:8:1';
const OPTIONS = { N: 32768, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };

function derive(password, salt) {
  return new Promise((resolve, reject) => {
    scrypt(password, salt, 64, OPTIONS, (error, result) => {
      if (error) reject(error);
      else resolve(result);
    });
  });
}

export default {
  async fetch(request) {
    const url = new URL(request.url);
    if (url.hostname !== 'auth.internal' || url.pathname !== '/password' || request.method !== 'POST') {
      return new Response('Not found', { status: 404 });
    }
    try {
      const { action, password, stored } = await request.json();
      if (typeof password !== 'string' || Buffer.byteLength(password, 'utf8') > 512) {
        return Response.json({ ok: false }, { status: 400 });
      }
      if (action === 'create') {
        const salt = randomBytes(12).toString('base64url');
        const digest = await derive(password, salt);
        return Response.json({ hash: METHOD + '$' + salt + '$' + digest.toString('hex') });
      }
      if (action !== 'verify' || typeof stored !== 'string') {
        return Response.json({ ok: false }, { status: 400 });
      }
      const [method, salt, digest, ...extra] = stored.split('$');
      if (method !== METHOD || extra.length || !/^[A-Za-z0-9_-]{1,64}$/.test(salt || '') ||
          !/^[a-f0-9]{128}$/.test(digest || '')) return Response.json({ ok: false });
      const calculated = await derive(password, salt);
      return Response.json({ ok: timingSafeEqual(calculated, Buffer.from(digest, 'hex')) });
    } catch {
      return Response.json({ ok: false }, { status: 503 });
    }
  }
};
