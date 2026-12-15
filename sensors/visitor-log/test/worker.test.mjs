/**
 * Unit tests for the pure helpers.
 *
 * The ipapi.is fixtures in ./fixtures are REAL responses captured from the API
 * (with and without a key). The first version of this file tested only a
 * hand-typed string shape, the keyed shape was never exercised, and every real
 * visitor came out as "unknown" in production. Fixtures over memory.
 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { classifyOwner, isLikelyBot, sanitizePath, parseIpapi, kindFromLookup } from "../worker.js";

const fixture = (name) => JSON.parse(readFileSync(new URL(`./fixtures/${name}`, import.meta.url), "utf8"));

// ── ipapi.is response shapes ────────────────────────────────────────────────

test("parseIpapi: WITH key, consumer ISP (real response)", () => {
  const d = parseIpapi(fixture("with-key-isp.json"));
  assert.equal(d.company, "Example Telecom Ltd.");
  assert.equal(d.companyType, "isp");
  assert.equal(d.companyDomain, "example-isp.test");
  assert.match(d.asnText, /^AS\d+ Example Telecom Limited$/);
  assert.equal(d.isDatacenter, false);
});

test("parseIpapi: WITH key, hosting network (real response)", () => {
  const d = parseIpapi(fixture("with-key-hosting.json"));
  assert.equal(d.companyType, "hosting");
  assert.equal(d.isDatacenter, true);
  // Read the expected AS number from the fixture itself: the value is a fact about
  // this address, not something to type from memory.
  const raw = fixture("with-key-hosting.json");
  assert.equal(d.asnText, "AS" + raw.asn.asn + " " + raw.asn.org);
});

test("parseIpapi: WITH key, a company network whose asn object has no org (real response)", () => {
  const d = parseIpapi(fixture("with-key-corporate.json"));
  assert.equal(d.company, "Example Business Corp");
  assert.equal(d.companyType, "business");
  assert.equal(d.asnText, null, "no org and no AS number means no asn text");
});

test("parseIpapi: WITHOUT key, strings (real response)", () => {
  const d = parseIpapi(fixture("no-key-carrier.json"));
  assert.equal(d.company, "Example Carrier Limited");
  assert.equal(d.asnText, "AS64512 Example Carrier Limited");
  assert.equal(d.companyType, null, "the keyless response carries no type");
});

test("parseIpapi: never turns an object into the text 'object'", () => {
  const d = parseIpapi({ company: { name: "X" }, asn: { asn: 1, org: "Y" } });
  assert.equal(d.company, "X");
  assert.equal(d.asnText, "AS1 Y");
  assert.ok(!JSON.stringify(d).includes("[object"));
});

test("parseIpapi: rejects bogons and junk", () => {
  assert.equal(parseIpapi({ is_bogon: true }), null);
  assert.equal(parseIpapi(null), null);
  assert.equal(parseIpapi("nope"), null);
});

// ── network kind ────────────────────────────────────────────────────────────

test("kindFromLookup: ipapi's own type wins", () => {
  assert.equal(kindFromLookup({ companyType: "isp" }), "isp");
  assert.equal(kindFromLookup({ companyType: "hosting" }), "hosting");
  assert.equal(kindFromLookup({ companyType: "business", company: "Kakao Corp" }), "other");
  assert.equal(kindFromLookup({ companyType: "education" }), "other");
});

test("kindFromLookup: datacentre and VPN flags override the type", () => {
  assert.equal(kindFromLookup({ companyType: "isp", isDatacenter: true }), "hosting");
  assert.equal(kindFromLookup({ companyType: "isp", isVpn: true }), "vpn");
  assert.equal(kindFromLookup({ companyType: "isp", isProxy: true }), "vpn");
});

test("kindFromLookup: with no type (keyless), falls back to the owner name", () => {
  assert.equal(kindFromLookup({ asnText: "AS4755 Tata Communications Limited" }), "isp");
  assert.equal(kindFromLookup({ asnText: "AS1 Infosys Limited" }), "other");
  assert.equal(kindFromLookup({}), "unknown");
});

test("the real fixtures classify correctly end to end", () => {
  assert.equal(kindFromLookup(parseIpapi(fixture("with-key-isp.json"))), "isp");
  assert.equal(kindFromLookup(parseIpapi(fixture("with-key-hosting.json"))), "hosting");
  assert.equal(kindFromLookup(parseIpapi(fixture("with-key-corporate.json"))), "other");
});

// ── name matching (fallback and the local layer) ────────────────────────────

test("classifyOwner: known hosting networks", () => {
  assert.equal(classifyOwner("CLOUDFLARENET"), "hosting");
  assert.equal(classifyOwner("Amazon.com Inc."), "hosting");
  assert.equal(classifyOwner("Google LLC"), "hosting");
});

test("classifyOwner: Indian and other consumer ISPs", () => {
  assert.equal(classifyOwner("Bharti Airtel Limited"), "isp");
  assert.equal(classifyOwner("Reliance Jio Infocomm Limited"), "isp");
  assert.equal(classifyOwner("Vodafone Idea Ltd. (VIL)"), "isp");
});

test("classifyOwner: a company that runs its own network is 'other' (worth showing)", () => {
  assert.equal(classifyOwner("Tata Consultancy Services Limited"), "other");
  assert.equal(classifyOwner("Infosys Limited"), "other");
});

test("classifyOwner: empty is unknown", () => {
  assert.equal(classifyOwner(""), "unknown");
  assert.equal(classifyOwner(null), "unknown");
});

// ── request hygiene ─────────────────────────────────────────────────────────

test("isLikelyBot", () => {
  assert.equal(isLikelyBot("Mozilla/5.0 (compatible; Googlebot/2.1)"), true);
  assert.equal(isLikelyBot("curl/8.4.0"), true);
  assert.equal(isLikelyBot("Mozilla/5.0 (Macintosh) Chrome/130 Safari/537.36"), false);
});

test("sanitizePath strips queries, rejects off-site and protocol-relative paths", () => {
  assert.equal(sanitizePath("/writing/agent-registry-what-it-is?utm=x"), "/writing/agent-registry-what-it-is");
  assert.equal(sanitizePath("//evil.com"), "/");
  assert.equal(sanitizePath("https://evil.com"), "/");
  assert.equal(sanitizePath(""), "/");
  assert.equal(sanitizePath("/" + "a".repeat(500)).length, 200);
});
