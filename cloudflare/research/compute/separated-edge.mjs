import { WorkerEntrypoint } from 'cloudflare:workers';
import { portalFetch } from './portal-gateway.mjs';

// Named service entrypoint is callable only through a same-account binding.
export class AdminGateway extends WorkerEntrypoint {
  async fetch(request) {return portalFetch(request,this.env,'admin')}
}

export default {
  async fetch(request,env) {return portalFetch(request,env,'customer')}
};
