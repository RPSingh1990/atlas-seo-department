/**
 * End-to-end: runs the real Worker against a real SQLite database, with the
 * external lookup stubbed so no IP ever leaves this machine during a test.
 * Run: node --test test/e2e.test.mjs
 */
import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { DatabaseSync } from "node:sqlite";
import { readFileSync, readdirSync } from "node:fs";
import worker, { RETENTION_DAYS } from "../worker.js";

// Node's fetch: replace the ipapi.is call with a scripted responder.
// `body` is normally a REAL captured response (see ./fixtures). Hand-typed bodies
// are what let the keyed-shape bug through the first time.
const ipapiResponses = new Map();
let ipapiCalls = [];
const fixture = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), "utf8"));
globalThis.fetch = async (url) => {
  const u = new URL(url);
  if (u.hostname !== "api.ipapi.is") throw new Error("test blocked an unexpected external call to " + u.hostname);
  ipapiCalls.push({ ip: u.searchParams.get("q"), hasKey: u.searchParams.has("api_key") });
  const ip = u.searchParams.get("q");
  if (!ipapiResponses.has(ip)) return new Response("{}", { status: 500 });
  const r = ipapiResponses.get(ip);
  if (r.throw) throw new Error("network down");
  return new Response(JSON.stringify(r.body), { status: r.status || 200 });
};

// Minimal D1-shaped adapter over real SQLite, running the real migrations in order.
function makeDb() {
  const db = new DatabaseSync(":memory:");
  const dir = new URL("../migrations/", import.meta.url);
  const files = readdirSync(dir).map(String).sort();
  for (const f of files) db.exec(readFileSync(new URL(f, dir), "utf8"));
  return {
    prepare(sql) {
      let args = [];
      return {
        bind(...a) { args = a; return this; },
        async run() { db.prepare(sql).run(...args); return { success: true }; },
        async first() { return db.prepare(sql).get(...args) || null; },
        async all() { return { results: db.prepare(sql).all(...args) }; },
      };
    },
    raw: db,
  };
}

const ENV = {
  SITE_ORIGIN: "{{SITE_URL}}",
  VISITOR_HASH_KEY: "test-hash-secret",
  IPAPI_KEY: "test-ipapi-key",
  REPORT_TOKEN: "report-token",
};

// Node's Request drops unknown init keys, so `cf` cannot be passed through the constructor.
// Define it on the request object instead, which is where the Worker reads it.
function req(pathname, { ip = "203.0.113.10", origin = "{{SITE_URL}}", ua = "Mozilla/5.0 (Macintosh) Chrome/130", referer = "https://www.linkedin.com/feed/", cf = {} } = {}) {
  const headers = new Headers({ origin, "user-agent": ua, referer });
  if (ip) headers.set("cf-connecting-ip", ip);
  const r = new Request("https://x.workers.dev" + pathname, { headers });
  Object.defineProperty(r, "cf", { value: cf, enumerable: false });
  return r;
}

function ctx() {
  return { waitUntil() {}, passThroughOnException() {} };
}

let db;
beforeEach(() => { db = makeDb(); ipapiCalls = []; ipapiResponses.clear(); });

test("records a pageview and hashes the IP; raw IP never reaches storage", async () => {
  ipapiResponses.set("203.0.113.10", { body: { company: "Infosys Limited", asn: "AS16509 Infosys Limited", country: "India", city: "Bengaluru" } });  const res = await worker.fetch(req("/log?path=/writing/agent-registry-what-it-is?utm=x", { cf: { asOrganization: "Infosys Limited", country: "IN", city: "Bengaluru" } }), { ...ENV, DB: db }, ctx());
  assert.equal(res.status, 200);
  assert.deepEqual(await res.json(), { ok: true, recorded: true });
  const row = db.raw.prepare("SELECT * FROM pageviews").get();
  assert.equal(row.path, "/writing/agent-registry-what-it-is");
  assert.equal(row.visitor.length, 64);
  assert.ok(!JSON.stringify(row).includes("203.0.113.10"), "raw IP must not be stored");
  assert.equal(row.company, "Infosys Limited");
  assert.equal(row.network_kind, "other");
  assert.equal(row.source, "ipapi");
  assert.equal(row.referrer, "www.linkedin.com");
});

// ── Regression tests for the production bug of 2026-11-29 ──────────────────
// The keyed ipapi.is response has OBJECTS for company and asn. The parser handled
// only strings, so in production every visitor was stored as network_kind
// "unknown" with no company. These run the REAL captured responses.

// SQLite rows have a null prototype, so deepStrictEqual rejects them against plain
// objects even when every value matches. Spread into a plain object first.
const plain = (row) => ({ ...row });

test("REGRESSION: a real keyed consumer-ISP response is stored as isp, not unknown", async () => {
  const raw = fixture("with-key-isp.json");
  ipapiResponses.set("203.0.113.10", { body: raw });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  const row = plain(db.raw.prepare("SELECT network_kind, company, company_type, network_owner, source FROM pageviews").get());
  // Expectations are read from the fixture, never typed by hand: the keyed shape was
  // wrong in production precisely because hand-typed expectations matched hand-typed data.
  assert.deepEqual(row, {
    network_kind: "isp",
    company: raw.company.name,
    company_type: raw.company.type,
    network_owner: "AS" + raw.asn.asn + " " + raw.asn.org,
    source: "ipapi",
  });
  assert.equal(raw.company.type, "isp", "fixture must be an ISP for this test to mean anything");
});

test("REGRESSION: a real keyed hosting response is stored as hosting", async () => {
  ipapiResponses.set("203.0.113.10", { body: fixture("with-key-hosting.json") });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  const row = plain(db.raw.prepare("SELECT network_kind, company, company_type FROM pageviews").get());
  assert.deepEqual(row, { network_kind: "hosting", company: "Example Hosting Inc", company_type: "hosting" });
});

test("REGRESSION: a real keyed business network is stored as other and shows in the report", async () => {
  ipapiResponses.set("203.0.113.10", { body: fixture("with-key-corporate.json") });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  const row = db.raw.prepare("SELECT network_kind, company, company_type, network_owner FROM pageviews").get();
  assert.equal(row.network_kind, "other");
  assert.equal(row.company, "Example Business Corp");
  assert.equal(row.company_type, "business");
  assert.equal(row.network_owner, "Example Business Corp", "owner falls back to the company when the asn has no org");
  const ok = await (await worker.fetch(req("/report?token=report-token"), { ...ENV, DB: db }, ctx())).json();
  assert.equal(ok.organisations[0].organisation, "Example Business Corp");
});

test("REGRESSION: a consumer ISP never appears in the organisations list", async () => {
  ipapiResponses.set("203.0.113.10", { body: fixture("with-key-isp.json") });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  const ok = await (await worker.fetch(req("/report?token=report-token"), { ...ENV, DB: db }, ctx())).json();
  assert.deepEqual(ok.organisations, []);
});

test("no stored value is ever the text 'object' or 'undefined'", async () => {
  for (const [i, name] of ["with-key-isp.json", "with-key-hosting.json", "with-key-corporate.json", "no-key-carrier.json"].entries()) {
    ipapiResponses.set("203.0.113.1" + i, { body: fixture(name) });
    await worker.fetch(req("/log?path=/x", { ip: "203.0.113.1" + i }), { ...ENV, DB: db }, ctx());
  }
  const rows = db.raw.prepare("SELECT * FROM pageviews").all();
  assert.equal(rows.length, 4);
  for (const r of rows) {
    for (const [k, v] of Object.entries(r)) {
      // A real null (empty column) is fine. The string "null", "undefined" or "object"
      // is a value that was stringified by mistake.
      if (v === null) continue;
      assert.ok(!/^(object|undefined|null|\[object)/i.test(String(v)), `${k} holds "${v}"`);
    }
  }
});

test("same IP hashes the same; a different IP hashes differently", async () => {
  for (const p of ["/a", "/b"]) await worker.fetch(req("/log?path=" + p), { ...ENV, DB: db }, ctx());
  await worker.fetch(req("/log?path=/c", { ip: "203.0.113.11" }), { ...ENV, DB: db }, ctx());
  const visitors = new Set(db.raw.prepare("SELECT visitor FROM pageviews").all().map((r) => r.visitor));
  assert.equal(visitors.size, 2);
});

test("refuses requests not from the site's origin", async () => {
  const res = await worker.fetch(req("/log?path=/x", { origin: "https://evil.example" }), { ...ENV, DB: db }, ctx());
  assert.equal(res.status, 403);
  const none = await worker.fetch(req("/log?path=/x", { origin: "" }), { ...ENV, DB: db }, ctx());
  assert.equal(none.status, 403);
  assert.equal(ipapiCalls.length, 0, "a refused request must not trigger an external lookup");
  assert.equal(db.raw.prepare("SELECT COUNT(*) n FROM pageviews").get().n, 0);
});

test("refuses non-GET", async () => {
  const r = new Request("https://x.workers.dev/log?path=/x", { method: "POST", headers: { origin: "{{SITE_URL}}", "cf-connecting-ip": "203.0.113.10" } });
  assert.equal((await worker.fetch(r, { ...ENV, DB: db }, ctx())).status, 405);
});

test("bots are recorded without an external lookup", async () => {
  const res = await worker.fetch(req("/log?path=/x", { ua: "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)" }), { ...ENV, DB: db }, ctx());
  assert.equal(res.status, 200);
  assert.equal(ipapiCalls.length, 0);
  assert.equal(db.raw.prepare("SELECT is_bot FROM pageviews").get().is_bot, 1);
});

test("hosting networks skip the external lookup", async () => {
  await worker.fetch(req("/log?path=/x", { cf: { asOrganization: "Amazon.com Inc." } }), { ...ENV, DB: db }, ctx());
  assert.equal(ipapiCalls.length, 0);
  assert.equal(db.raw.prepare("SELECT network_kind, source FROM pageviews").get().network_kind, "hosting");
});

test("a failed lookup still records the row, labelled with why, using local data", async () => {
  ipapiResponses.set("203.0.113.10", { status: 429, body: { error: "rate limited" } });
  await worker.fetch(req("/log?path=/x", { cf: { asOrganization: "Bharti Airtel Ltd.", country: "IN" } }), { ...ENV, DB: db }, ctx());
  const row = db.raw.prepare("SELECT * FROM pageviews").get();
  assert.equal(row.source, "local");
  assert.equal(row.network_kind, "isp");
  assert.equal(row.network_owner, "Bharti Airtel Ltd.");
  assert.equal(row.lookup_error, "http 429");
  assert.equal(row.company, null);
});

test("a failed lookup with no local data is labelled 'none', never passed off as identified", async () => {
  ipapiResponses.set("203.0.113.10", { status: 429, body: {} });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  const row = db.raw.prepare("SELECT * FROM pageviews").get();
  assert.equal(row.source, "none");
  assert.equal(row.network_kind, "unknown");
  assert.equal(row.company, null);
  assert.equal(row.lookup_error, "http 429");
});

test("a network error is handled the same way", async () => {
  ipapiResponses.set("203.0.113.10", { throw: true });
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  assert.equal(db.raw.prepare("SELECT lookup_error FROM pageviews").get().lookup_error, "unreachable");
});

test("works with no IPAPI key at all (local layer only)", async () => {
  const res = await worker.fetch(req("/log?path=/x", { cf: { asOrganization: "Tata Consultancy Services Limited" } }), { ...ENV, IPAPI_KEY: undefined, DB: db }, ctx());
  assert.equal(res.status, 200);
  assert.equal(ipapiCalls.length, 0);
  const row = db.raw.prepare("SELECT network_kind, network_owner, source FROM pageviews").get();
  assert.deepEqual([row.network_kind, row.network_owner, row.source], ["other", "Tata Consultancy Services Limited", "local"]);
});

test("caps pageviews per visitor per day, and stops external lookups once capped", async () => {
  for (let i = 0; i < 205; i++) {
    const r = await worker.fetch(req("/log?path=/p" + i), { ...ENV, DB: db }, ctx());
    if (i >= 200) assert.deepEqual(await r.json(), { ok: true, recorded: false, reason: "capped" });
  }
  assert.equal(db.raw.prepare("SELECT COUNT(*) n FROM pageviews").get().n, 200);
  assert.equal(ipapiCalls.length, 200, "no external lookup after the cap");
});

test("report requires the exact token and returns counts only", async () => {
  await worker.fetch(req("/log?path=/a"), { ...ENV, DB: db }, ctx());
  await worker.fetch(req("/log?path=/b", { ip: "203.0.113.11" }), { ...ENV, DB: db }, ctx());
  assert.equal((await worker.fetch(req("/report"), { ...ENV, DB: db }, ctx())).status, 403);
  assert.equal((await worker.fetch(req("/report?token=wrong"), { ...ENV, DB: db }, ctx())).status, 403);
  const ok = await (await worker.fetch(req("/report?token=report-token"), { ...ENV, DB: db }, ctx())).json();
  assert.equal(ok.ok, true);
  assert.equal(ok.retentionDays, 183);
  assert.equal(ok.totals.pageviews, 2);
  assert.equal(ok.totals.visitors, 2);
  const text = JSON.stringify(ok);
  assert.ok(!/[0-9a-f]{64}/.test(text), "hashed visitor ids must not appear in the report");
});

test("report excludes bots from human counts", async () => {
  await worker.fetch(req("/log?path=/a", { ua: "Googlebot" }), { ...ENV, DB: db }, ctx());
  await worker.fetch(req("/log?path=/b"), { ...ENV, DB: db }, ctx());
  const ok = await (await worker.fetch(req("/report?token=report-token"), { ...ENV, DB: db }, ctx())).json();
  assert.equal(ok.totals.pageviews, 1);
  assert.equal(ok.botPageviews, 1);
});

test("the daily cron deletes only rows older than the retention window", async () => {
  await worker.fetch(req("/log?path=/fresh"), { ...ENV, DB: db }, ctx());
  const old = new Date(Date.now() - (RETENTION_DAYS + 5) * 86400000).toISOString();
  const edge = new Date(Date.now() - (RETENTION_DAYS - 5) * 86400000).toISOString();
  db.prepare("INSERT INTO pageviews (ts, visitor, path, source) VALUES (?, 'x', '/old', 'none')").bind(old).run();
  db.prepare("INSERT INTO pageviews (ts, visitor, path, source) VALUES (?, 'y', '/edge', 'none')").bind(edge).run();
  let ran = false;
  await worker.scheduled({}, { ...ENV, DB: db }, { waitUntil(p) { ran = true; return p; } });
  await new Promise((r) => setTimeout(r, 20));
  assert.equal(ran, true);
  const paths = db.raw.prepare("SELECT path FROM pageviews ORDER BY path").all().map((r) => r.path);
  assert.deepEqual(paths, ["/edge", "/fresh"]);
});

test("the API key travels only to ipapi.is, over HTTPS, in the query string", async () => {
  const seen = [];
  globalThis.fetch = async (url) => {
    const u = new URL(url);
    seen.push({ host: u.hostname, proto: u.protocol, key: u.searchParams.get("api_key"), ip: u.searchParams.get("q") });
    return new Response(JSON.stringify({ company: "X", asn: "AS1 X", country: "IN", city: "Pune" }), { status: 200 });
  };
  await worker.fetch(req("/log?path=/x"), { ...ENV, DB: db }, ctx());
  assert.deepEqual(seen, [{ host: "api.ipapi.is", proto: "https:", key: "test-ipapi-key", ip: "203.0.113.10" }]);
});

test("health and unknown routes", async () => {
  assert.equal((await (await worker.fetch(req("/health"), { ...ENV, DB: db }, ctx())).json()).ok, true);
  assert.equal((await worker.fetch(req("/nope"), { ...ENV, DB: db }, ctx())).status, 404);
});
