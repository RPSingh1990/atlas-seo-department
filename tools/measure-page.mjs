#!/usr/bin/env node
// measure-page.mjs — measure one page.
// 1. Lab load in headless Chrome with mobile throttling (always runs).
// 2. PageSpeed Insights lookup (only when a key file exists; optional, free tier).
// Read-only: loads the URL, reads the browser's timing APIs, prints JSON. No installs.
// The lab load is ONE simulated load. INP is not measured locally.
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

// Only these hosts may be measured. Anything else (localhost, private IPs, other sites) is refused.
const ALLOWED_HOSTS = new Set(["{{SITE_HOST}}", "www.{{SITE_HOST}}"]);
const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
// Optional. Put one line in this file to enable the PageSpeed lookup: PAGESPEED_API_KEY=<key>
// The key is never printed and never written anywhere.
const KEY_FILE = process.env.PAGESPEED_KEY_FILE || join(homedir(), ".config/{{SITE_SLUG}}/pagespeed.env");
const PAGESPEED_HOST = "www.googleapis.com";
const PAGESPEED_URL = "https://" + PAGESPEED_HOST + "/pagespeedonline/v5/runPagespeed";

function checkUrl(raw) {
  let u;
  try {
    u = new URL(raw);
  } catch {
    throw new Error("not a valid URL: " + raw);
  }
  if (u.protocol !== "https:" && u.protocol !== "http:") {
    throw new Error("only http and https URLs are allowed");
  }
  if (!ALLOWED_HOSTS.has(u.hostname)) {
    throw new Error("host not on the allowlist: " + u.hostname);
  }
  return u.toString();
}

function findPlaywright() {
  const root = join(homedir(), ".npm/_npx");
  if (!existsSync(root)) return null;
  for (const dir of readdirSync(root)) {
    const entry = join(root, dir, "node_modules/playwright-core/index.mjs");
    if (existsSync(entry)) return pathToFileURL(entry).href;
  }
  return null;
}

function verdict(name, value, good, poor, unit) {
  if (value === null) return name + ": not measured";
  const state = value <= good ? "GOOD" : value <= poor ? "NEEDS WORK" : "POOR";
  return `${name}: ${Math.round(value * 100) / 100}${unit} (${state}; good is <= ${good}${unit}, poor above ${poor}${unit})`;
}

function ttfbVerdict(value) {
  if (value === null) return "TTFB: not measured";
  const state = value < 800 ? "GOOD" : "OVER TARGET";
  return `TTFB: ${Math.round(value)} ms (${state}; target is under 800 ms)`;
}

function readKey() {
  if (!existsSync(KEY_FILE)) return { key: null, reason: "no PageSpeed key file at " + KEY_FILE };
  const line = readFileSync(KEY_FILE, "utf8")
    .split("\n")
    .find((l) => l.startsWith("PAGESPEED_API_KEY="));
  const key = line ? line.slice("PAGESPEED_API_KEY=".length).trim() : "";
  if (key.length < 10) return { key: null, reason: "the key file has no usable PAGESPEED_API_KEY line" };
  return { key, reason: null };
}

function roundOrNull(v) {
  return typeof v === "number" ? Math.round(v) : null;
}

function summarise(body) {
  const metrics = (body.loadingExperience && body.loadingExperience.metrics) || {};
  const lcp = metrics.LARGEST_CONTENTFUL_PAINT_MS;
  const inp = metrics.INTERACTION_TO_NEXT_PAINT_MS;
  const cls = metrics.CUMULATIVE_LAYOUT_SHIFT_SCORE;
  const audits = (body.lighthouseResult && body.lighthouseResult.audits) || {};
  const categories = (body.lighthouseResult && body.lighthouseResult.categories) || {};
  const auditValue = (id) => {
    const a = audits[id];
    return a && typeof a.numericValue === "number" ? a.numericValue : null;
  };
  const categoryScore = (id) => {
    const c = categories[id];
    return c && typeof c.score === "number" ? Math.round(c.score * 100) : null;
  };
  const hasField = Object.keys(metrics).length > 0;
  return {
    field: hasField
      ? {
          overall: body.loadingExperience.overall_category || null,
          LCP_ms: lcp ? roundOrNull(lcp.percentile) : null,
          INP_ms: inp ? roundOrNull(inp.percentile) : null,
          // PageSpeed reports CLS multiplied by 100.
          CLS: cls && typeof cls.percentile === "number" ? Math.round(cls.percentile) / 100 : null,
        }
      : null,
    lab: {
      LCP_ms: roundOrNull(auditValue("largest-contentful-paint")),
      blocking_ms: roundOrNull(auditValue("total-blocking-time")),
      CLS: auditValue("cumulative-layout-shift"),
    },
    scores: {
      performance: categoryScore("performance"),
      accessibility: categoryScore("accessibility"),
      seo: categoryScore("seo"),
      bestPractices: categoryScore("best-practices"),
    },
  };
}

async function pagespeed(url, key) {
  // The request goes to one fixed host over https. The page URL it is given has already
  // passed checkUrl (allowlist), so nothing here can point at a local or private address.
  const target = new URL(PAGESPEED_URL);
  if (target.protocol !== "https:" || target.hostname !== PAGESPEED_HOST) {
    return { status: "unavailable", httpStatus: null, detail: "unexpected PageSpeed host" };
  }
  target.searchParams.set("url", url);
  target.searchParams.set("strategy", "mobile");
  target.searchParams.set("key", key);
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 120000);
  try {
    const res = await fetch(target, { signal: controller.signal, headers: { Accept: "application/json" } });
    const body = await res.json().catch(() => null);
    if (!res.ok) {
      // The request URL contains the key, so it is never printed. Only the API's message is.
      const detail = body && body.error && body.error.message ? body.error.message : "no detail returned";
      return { status: "unavailable", httpStatus: res.status, detail: String(detail).slice(0, 200) };
    }
    return { status: "ok", ...summarise(body) };
  } catch (err) {
    const detail = err && err.name === "AbortError" ? "timed out after 120 s" : "request failed";
    return { status: "unavailable", httpStatus: null, detail };
  } finally {
    clearTimeout(timer);
  }
}

function pagespeedLines(p) {
  if (p.status === "not measured") return ["PageSpeed Insights: not measured (" + p.reason + ")"];
  if (p.status === "unavailable") {
    return ["PageSpeed Insights: not available (" + (p.httpStatus ? "HTTP " + p.httpStatus + ": " : "") + p.detail + ")"];
  }
  const lines = [];
  if (p.field) {
    lines.push(
      `PageSpeed FIELD (real users, 28 days, p75): LCP ${p.field.LCP_ms} ms, INP ${p.field.INP_ms} ms, CLS ${p.field.CLS} (${p.field.overall || "no overall category"})`
    );
  } else {
    lines.push("PageSpeed FIELD (real users): none for this page, which is normal for a low-traffic site");
  }
  const s = p.scores;
  lines.push(
    `PageSpeed LAB scores (0-100): performance ${s.performance}, accessibility ${s.accessibility}, SEO ${s.seo}, best practices ${s.bestPractices}`
  );
  return lines;
}

async function measure(url) {
  const spec = findPlaywright();
  if (!spec) throw new Error("playwright-core not found in the npx cache");
  if (!existsSync(CHROME)) throw new Error("Chrome not found at " + CHROME);
  const { chromium } = await import(spec);
  const browser = await chromium.launch({ executablePath: CHROME, headless: true });
  try {
    const context = await browser.newContext({
      viewport: { width: 412, height: 823 },
      deviceScaleFactor: 2.625,
      isMobile: true,
      hasTouch: true,
    });
    const page = await context.newPage();
    const cdp = await context.newCDPSession(page);
    await cdp.send("Network.enable");
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 150,
      downloadThroughput: (1.6 * 1024 * 1024) / 8,
      uploadThroughput: (750 * 1024) / 8,
    });
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
    let requests = 0;
    page.on("response", () => {
      requests += 1;
    });
    const status = await page.goto(url, { waitUntil: "load", timeout: 60000 });
    await page.waitForTimeout(3000);
    const m = await page.evaluate(async () => {
      const collect = (type, pick) =>
        new Promise((resolve) => {
          const timer = setTimeout(() => resolve(null), 800);
          new PerformanceObserver((list) => {
            clearTimeout(timer);
            resolve(pick(list.getEntries()));
          }).observe({ type, buffered: true });
        });
      const last = (e) => (e.length ? e[e.length - 1].startTime : null);
      const sum = (fn) => (e) => e.reduce((s, x) => s + fn(x), 0);
      const nav = performance.getEntriesByType("navigation")[0];
      const fcp = performance.getEntriesByType("paint").find((p) => p.name === "first-contentful-paint");
      const resources = performance.getEntriesByType("resource");
      return {
        ttfbMs: nav ? nav.responseStart - nav.startTime : null,
        fcpMs: fcp ? fcp.startTime : null,
        lcpMs: await collect("largest-contentful-paint", last),
        cls: await collect("layout-shift", sum((x) => (x.hadRecentInput ? 0 : x.value))),
        longTaskMs: await collect("longtask", sum((x) => x.duration)),
        bytes: (nav ? nav.transferSize : 0) + resources.reduce((s, r) => s + (r.transferSize || 0), 0),
      };
    });
    return { httpStatus: status ? status.status() : null, requests, ...m };
  } finally {
    await browser.close();
  }
}

async function main() {
  const url = checkUrl(process.argv[2]);
  const result = await measure(url);
  const keyInfo = readKey();
  const pageSpeed = keyInfo.key ? await pagespeed(url, keyInfo.key) : { status: "not measured", reason: keyInfo.reason };
  console.log(
    JSON.stringify(
      {
        url,
        measuredAt: new Date().toISOString(),
        conditions: "one simulated mobile load, Slow 4G (150 ms, 1.6 Mbps), CPU 4x slower",
        ...result,
        pageSpeed,
        verdicts: [
          verdict("LCP", result.lcpMs, 2500, 4000, " ms"),
          verdict("CLS", result.cls, 0.1, 0.25, ""),
          ttfbVerdict(result.ttfbMs),
          "INP: not measured locally (needs a real interaction test)",
          ...pagespeedLines(pageSpeed),
        ],
      },
      null,
      2
    )
  );
}

main().catch((err) => {
  console.error("measure-page failed: " + err.message);
  process.exit(1);
});
