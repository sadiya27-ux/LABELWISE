import assert from "node:assert/strict";
import test from "node:test";
import { anonymousHome, route } from "./anonymous-home-router.mjs";

const origin = "https://labelwise.example.invalid";
function fixture() {
  const calls = [];
  return { calls, env: {
    ASSETS: { fetch(request) {
      calls.push({ target: "asset", request });
      return new Response(request.method === "HEAD" ? null : "<h1>LabelWise</h1>", {
        headers: { "content-type": "text/html; charset=utf-8" },
      });
    } },
    PYTHON: { fetch(request) {
      calls.push({ target: "python", request });
      return new Response("Python handles original request", {
        headers: { "cache-control": "private, no-store" },
      });
    } },
  } };
}
test("anonymous exact GET and HEAD bypass Python with no request headers", async () => {
  for (const method of ["GET", "HEAD"]) {
    const { calls, env } = fixture();
    const request = new Request(origin, { method, headers: { accept: "text/html" } });
    assert.equal(anonymousHome(request), true);
    const response = await route(request, env);
    assert.equal(response.status, 200);
    assert.equal(response.headers.has("set-cookie"), false);
    assert.equal(await response.text(), method === "GET" ? "<h1>LabelWise</h1>" : "");
    assert.equal(calls.length, 1);
    assert.equal(calls[0].target, "asset");
    assert.equal(new URL(calls[0].request.url).pathname, "/_guest-home.html");
    assert.equal(calls[0].request.headers.has("accept"), false);
  }
});
test("any cookies, credentials, query, method or non-home path stay on Python", async () => {
  for (const [path, init] of [
    ["/", { headers: { cookie: "session=synthetic" } }],
    ["/", { headers: { cookie: "remember_token=synthetic" } }],
    ["/", { headers: { cookie: "unrelated=synthetic" } }],
    ["/", { headers: { authorization: "Bearer synthetic" } }],
    ["/?next=login", {}],
    ["/", { method: "POST", body: "synthetic" }],
    ["/login", {}], ["/register", {}], ["/admin", {}], ["/verify-email/example", {}],
  ]) {
    const { calls, env } = fixture();
    const request = new Request(origin + path, init);
    assert.equal(anonymousHome(request), false);
    const response = await route(request, env);
    assert.equal(response.headers.get("cache-control"), "private, no-store");
    assert.equal(calls.length, 1);
    assert.equal(calls[0].target, "python");
    assert.equal(calls[0].request, request);
  }
});
