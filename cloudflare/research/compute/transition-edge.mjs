// Temporary cutover entry: keep the existing customer release while the
// independently routed console is smoke-tested. Do not leave this live.
import { WorkerEntrypoint } from 'cloudflare:workers';
import existingCustomer from './rpc-edge.mjs';
import { portalFetch } from './portal-gateway.mjs';
export class AdminGateway extends WorkerEntrypoint {
  async fetch(request) {
    const env={...this.env,APP_COMPUTE:this.env.ADMIN_COMPUTE};
    return portalFetch(request,env,'admin');
  }
}
export default existingCustomer;
