// Research fixture only. No deployment command or real bindings.
export function anonymousHome(request) {
  const url = new URL(request.url);
  return (request.method === "GET" || request.method === "HEAD") &&
    url.pathname === "/" &&
    !url.search &&
    !request.headers.has("cookie") &&
    !request.headers.has("authorization");
}

export async function route(request, env) {
  if (!anonymousHome(request)) return env.PYTHON.fetch(request);
  const asset = new URL("/_guest-home.html", request.url);
  // Never forward request headers to the static asset.
  return env.ASSETS.fetch(new Request(asset, { method: request.method }));
}
