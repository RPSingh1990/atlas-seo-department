/**
 * site-visitor-log: which organisations read {{SITE_HOST}}.
 *
 * ENDPOINTS (both GET, read by the site's beacon / by the daily brief)
 *   /log?path=/writing/...     record one pageview
 *   /report?token=...          counts only
 *
 * PRIVACY MODEL (owner-approved 2026-11-29)
 *   - Raw IP is hashed (HMAC-SHA256, Worker secret) and discarded. Never stored or logged.
 *   - Each pageview makes ONE lookup to ipapi.is with the visitor's IP, using the owner's
 *     free API key. That is the only third party that sees it, and only to name the network.
 *   - No cookies. No identifier in the browser. No names of people, ever.
 *   - Rows deleted after RETENTION_DAYS by the daily cron.
 *
 * WHAT A "COMPANY" MEANS HERE: the organisation an IP block is REGISTERED to. For an
 * enterprise's own network that is the company. For most visitors it is their internet
 * provider. This cannot tell you a person's title or seniority.
 */

export const RETENTION_DAYS = 183; // about six months, per owner
const MAX_PAGEVIEWS_PER_VISITOR_PER_DAY = 200; // a cap so one client cannot burn the API quota
const LOOKUP_TIMEOUT_MS = 4000;

const JSON_HEADERS = { "content-type": "application/json; charset=utf-8" };

function json(body, status = 200, extra = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...JSON_HEADERS, "cache-control": "no-store", ...extra },
  });
}

function timingSafeEqual(a, b) {
  const ea = new TextEncoder().encode(String(a));
  const eb = new TextEncoder().encode(String(b));
  if (ea.length !== eb.length) return false;
  let diff = 0;
  for (let i = 0; i < ea.length; i++) diff |= ea[i] ^ eb[i];
  return diff === 0;
}

async function hmacHex(secret, message) {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", enc.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** Label a network from its owner name. Conservative: only names we are sure of. */
export function classifyOwner(owner) {
  const n = String(owner || "").toLowerCase();
  if (!n.trim()) return "unknown";
  if (/(cloudflare|amazon|aws|google|microsoft|azure|digitalocean|hetzner|alibaba|oracle|ovh|linode|akamai|leaseweb|vultr|m247|data ?camp|hosting)/.test(n)) return "hosting";
  if (/(airtel|bharti|jio|reliance|vodafone|idea|bsnl|vi\b|tata communications|act fibernet|comcast|deutsche telekom|china unicom|china telecom|china mobile|sky broadband|hathway|excitel|you broadband)/.test(n)) return "isp";
  return "other"; // a named organisation that is neither a known host nor a known ISP
}

const BOT_RE = /bot|crawl|spider|slurp|bingpreview|facebookexternalhit|python-requests|curl\/|wget|headless|phantom|lighthouse|preview|monitor|uptime|scanner|fetcher|http-client|axios|go-http|java\/|okhttp/i;

/**
 * Network kind from a successful lookup.
 *
 * When ipapi.is sends its own `type` for the network, that is the authority:
 *   isp, hosting        -> as-is (hosting also covers datacentre / VPN / proxy flags)
 *   anything else       -> "other": a business, university or government body that
 *                          runs its own network. These are the rows worth showing.
 * The keyless response has no type, so the owner name is matched instead.
 */
export function kindFromLookup(d) {
  if (d.isDatacenter) return "hosting";
  if (d.isVpn || d.isProxy) return "vpn";
  const t = String(d.companyType || "").toLowerCase();
  if (t === "isp" || t === "hosting") return t;
  if (t) return "other";
  return classifyOwner(d.asnText || d.company);
}

export function isLikelyBot(userAgent) {
  return BOT_RE.test(String(userAgent || ""));
}

/** Same-origin paths only; strips query strings; caps length. */
export function sanitizePath(raw) {
  if (typeof raw !== "string" || !raw.startsWith("/") || raw.startsWith("//")) return "/";
  return raw.split("?")[0].split("#")[0].slice(0, 200);
}

/**
 * Read one ipapi.is response into plain values.
 *
 * The shape depends on whether a key was sent:
 *   no key  -> company: "Name", asn: "AS123 Org"            (strings)
 *   with key -> company: {name, domain, type, ...}, asn: {asn, org, type, ...}  (objects)
 * The first version of this parser handled only the string shape, because it was
 * written against the keyless response and the tests used a hand-typed fixture.
 * In production every visitor then came out as "unknown". Handle both.
 */
export function parseIpapi(data) {
  if (!data || typeof data !== "object" || data.is_bogon) return null;
  const pick = (v, field) => (v && typeof v === "object" ? v[field] : v);
  const str = (v, max) => (typeof v === "string" && v.trim() ? v.trim().slice(0, max) : null);

  const company = pick(data.company, "name");
  const asnOrg = pick(data.asn, "org");
  const asnNumber = pick(data.asn, "asn");
  let asnText = null;
  if (asnOrg) asnText = (typeof asnNumber === "number" ? "AS" + asnNumber + " " : "") + asnOrg;
  else asnText = data.asn;

  // ipapi's own classification of the network, when it sends one. Values seen:
  // isp, hosting, business, education, government, military, organization.
  const rawType = (data.company && typeof data.company === "object" && data.company.type) || null;
  return {
    company: str(company, 120),
    asnText: str(asnText, 160),
    companyDomain: str(pick(data.company, "domain"), 120),
    companyType: str(rawType, 40),
    country: str(data.country, 2),
    city: str(data.city, 80),
    isDatacenter: data.is_datacenter === true,
    isVpn: data.is_vpn === true,
    isProxy: data.is_proxy === true,
  };
}

async function lookupIpapi(ip, apiKey) {
  const url = new URL("https://api.ipapi.is/");
  url.searchParams.set("q", ip);
  url.searchParams.set("api_key", apiKey);
  let res;
  try {
    res = await fetch(url.toString(), { headers: { accept: "application/json" }, signal: AbortSignal.timeout(LOOKUP_TIMEOUT_MS) });
  } catch {
    return { ok: false, reason: "unreachable" };
  }
  if (!res.ok) return { ok: false, reason: "http " + res.status };
  try {
    return { ok: true, data: parseIpapi(await res.json()) };
  } catch {
    return { ok: false, reason: "non-json" };
  }
}

function referrerHost(referrer) {
  try {
    return referrer ? new URL(referrer).hostname.slice(0, 120) : null;
  } catch {
    return null;
  }
}

async function handleLog(request, env) {
  const origin = request.headers.get("origin");
  if (!env.SITE_ORIGIN || origin !== env.SITE_ORIGIN) return json({ ok: false, error: "forbidden" }, 403);
  if (!env.VISITOR_HASH_KEY) return json({ ok: false, error: "not configured" }, 503);

  const ip = request.headers.get("cf-connecting-ip") || "";
  if (!ip) return json({ ok: false, error: "no ip" }, 204);

  let params;
  try {
    params = new URL(request.url).searchParams;
  } catch {
    return json({ ok: false, error: "bad url" }, 400);
  }
  const path = sanitizePath(params.get("path"));
  const visitor = await hmacHex(env.VISITOR_HASH_KEY, ip);
  const today = new Date().toISOString().slice(0, 10);
  const bot = isLikelyBot(request.headers.get("user-agent")) ? 1 : 0;

  // Rate cap per hashed visitor per day, before any external lookup.
  const recent = await env.DB.prepare("SELECT COUNT(*) AS n FROM pageviews WHERE visitor = ?1 AND ts >= ?2").bind(visitor, today).first();
  if ((recent?.n || 0) >= MAX_PAGEVIEWS_PER_VISITOR_PER_DAY) {
    return json({ ok: true, recorded: false, reason: "capped" }, 200, cors(env));
  }

  // Layer 1: Cloudflare's own view of the connection. No external call.
  const cf = request.cf || {};
  const localOwner = typeof cf.asOrganization === "string" ? cf.asOrganization.slice(0, 160) : null;
  const localKind = classifyOwner(localOwner);
  const localCountry = typeof cf.country === "string" ? cf.country.slice(0, 2) : null;
  const localCity = typeof cf.city === "string" ? cf.city.slice(0, 80) : null;

  // Layer 2: ipapi.is. Bots and known hosting networks are not worth an external lookup.
  let ext = { ok: false };
  let lookupError = null;
  if (env.IPAPI_KEY && !bot && localKind !== "hosting") {
    ext = await lookupIpapi(ip, env.IPAPI_KEY);
    if (!ext.ok) lookupError = ext.reason || "failed";
  }
  const d = ext.ok ? ext.data : null;

  // Owner: the network's organisation if ipapi names one, else the company it names,
  // else Cloudflare's view. (ipapi's asn object can exist with no org — seen live.)
  const owner = (d && (d.asnText || d.company)) || localOwner;
  // Prefer ipapi's own network type; fall back to matching the name (keyless shape
  // and lookup failures), then to Cloudflare's view.
  const kind = d ? kindFromLookup(d) : localKind;
  await env.DB.prepare(
    "INSERT INTO pageviews (ts, visitor, path, referrer, country, city, network_owner, network_kind, company, company_type, source, is_bot, lookup_error) " +
      "VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13)",
  )
    .bind(
      new Date().toISOString(), visitor, path, referrerHost(request.headers.get("referer")),
      (d && d.country) || localCountry, (d && d.city) || localCity,
      owner, kind, d ? d.company : null, d ? d.companyType : null,
      d ? "ipapi" : localKind === "unknown" ? "none" : "local",
      bot, lookupError,
    )
    .run();

  return json({ ok: true, recorded: true }, 200, cors(env));
}

function cors(env) {
  return { "access-control-allow-origin": env.SITE_ORIGIN || "", "access-control-allow-methods": "GET", "access-control-max-age": "86400" };
}

async function handleReport(request, env) {
  const token = new URL(request.url).searchParams.get("token");
  if (!env.REPORT_TOKEN || !token || !timingSafeEqual(token, env.REPORT_TOKEN)) {
    return json({ ok: false, error: "forbidden" }, 403);
  }
  const since = "-" + RETENTION_DAYS + " days";
  const human = "ts > datetime('now', ?1) AND is_bot = 0";
  const [totals, byKind, orgs, pages, errors] = await Promise.all([
    env.DB.prepare(`SELECT COUNT(*) AS pageviews, COUNT(DISTINCT visitor) AS visitors FROM pageviews WHERE ${human}`).bind(since).first(),
    env.DB.prepare(`SELECT network_kind AS kind, COUNT(*) AS pageviews, COUNT(DISTINCT visitor) AS visitors FROM pageviews WHERE ${human} GROUP BY network_kind ORDER BY pageviews DESC`).bind(since).all(),
    env.DB.prepare(`SELECT COALESCE(company, network_owner) AS organisation, network_kind AS kind, COUNT(*) AS pageviews, COUNT(DISTINCT visitor) AS visitors FROM pageviews WHERE ${human} AND network_kind = 'other' GROUP BY 1, 2 ORDER BY pageviews DESC LIMIT 40`).bind(since).all(),
    env.DB.prepare(`SELECT path, COUNT(*) AS pageviews FROM pageviews WHERE ${human} GROUP BY path ORDER BY pageviews DESC LIMIT 15`).bind(since).all(),
    env.DB.prepare(`SELECT COUNT(*) AS n FROM pageviews WHERE ${human} AND lookup_error IS NOT NULL`).bind(since).first(),
  ]);
  const bots = await env.DB.prepare("SELECT COUNT(*) AS n FROM pageviews WHERE ts > datetime('now', ?1) AND is_bot = 1").bind(since).first();
  return json({
    ok: true, retentionDays: RETENTION_DAYS,
    totals: totals || { pageviews: 0, visitors: 0 },
    botPageviews: bots?.n || 0,
    byNetworkKind: byKind.results || [],
    organisations: orgs.results || [],
    topPages: pages.results || [],
    failedLookups: errors?.n || 0,
  });
}

const worker = {
  async fetch(request, env) {
    if (!env.DB) return json({ ok: false, error: "no database bound" }, 503);
    if (request.method !== "GET") return json({ ok: false, error: "method" }, 405);
    const url = new URL(request.url);
    if (url.pathname === "/log") return handleLog(request, env);
    if (url.pathname === "/report") return handleReport(request, env);
    if (url.pathname === "/health") return json({ ok: true });
    return json({ ok: false, error: "not found" }, 404);
  },

  async scheduled(_event, env, ctx) {
    ctx.waitUntil(env.DB.prepare("DELETE FROM pageviews WHERE ts < datetime('now', '-' || ?1 || ' days')").bind(RETENTION_DAYS).run());
  },
};

export default worker;
