# site-visitor-log

Which organisations' networks read {{SITE_HOST}}. Company-level only; it never
identifies a person, a title or a seniority.

Owner approval 2026-11-29. Two layers, six-month retention, small footer link.

## How it works

1. `src/app/visitor-log.tsx` on the site sends one request per page view to the Worker.
2. The Worker hashes the visitor's IP with a secret (HMAC) and discards the address.
3. **Local layer.** Cloudflare's own view of the connection names the network owner.
4. **ipapi.is layer.** One lookup per page view, with the owner's free API key. Skipped
   for crawlers and known hosting networks. If it fails, the row is still recorded and
   labelled with the reason.
5. One row goes into a D1 database. The daily cron deletes rows older than 183 days.

Raw IPs are never written. See `/privacy` on the site for the visitor-facing wording.

## Network kind

With a key, ipapi.is reports its own type for the network, and that is what is stored:

| kind    | meaning                                                        |
|---------|----------------------------------------------------------------|
| `isp`   | consumer internet provider (home broadband, mobile)            |
| `hosting`| cloud or datacentre, nearly always crawlers                   |
| `vpn`   | VPN or proxy                                                   |
| `other` | a business, university or government body on its own network. These are the rows the report lists. |
| `unknown` | nothing could be determined                                  |

Without a key the response has no type, so the organisation name is matched instead.

## Before the first deploy

- [ ] `wrangler login`
- [ ] Check there is a free cron slot: `wrangler triggers deploy` / the dashboard. The
      free plan allows a small number of cron triggers per account and Dex uses one.
- [ ] Create a free ipapi.is account and an API key. Without a key the API allows
      only 30 lookups a day per client address, then blocks for 24 hours.
      **The keyed response has a different shape from the keyless one** (`company` and
      `asn` are objects, not strings). The parser handles both; do not test against a
      hand-typed response.

## Deploy

Run from this directory.

```sh
npx wrangler d1 create site-visitor-log
# put the printed database_id into wrangler.toml under [[d1_databases]], binding = "DB"

for f in migrations/*.sql; do
  npx wrangler d1 execute site-visitor-log --remote --file="$f"
done

npx wrangler secret put VISITOR_HASH_KEY    # any long random string: openssl rand -hex 32
npx wrangler secret put IPAPI_KEY           # the free ipapi.is key
npx wrangler secret put REPORT_TOKEN        # another long random string, for reading the report

npx wrangler deploy
```

`wrangler secret put` reads the value from stdin. If the value is empty it still
prints "Success", so pass a non-empty value and then confirm with a real request.

## Switching the beacon on (read this: it is where the first deploy went wrong)

**{{SITE_HOST}} is a GitHub-connected Cloudflare Pages project.** Every push to
`main` makes Cloudflare rebuild the site on its own servers. A `NEXT_PUBLIC_*`
variable is baked in at build time, so it must be set **in the Pages project's build
environment**, not only in a shell.

Setting it only in the shell works for one manual deploy and is silently undone by
the next push: the beacon then no-ops on every page.

Set it in the dashboard (Workers & Pages → {{SITE_SLUG}} → Settings → Variables) for
both Production and Preview, or through the API:

```
NEXT_PUBLIC_VISITOR_LOG_URL = {{VISITOR_LOG_URL}}
```

The address is public and contains nothing secret. The Worker only accepts requests
whose `Origin` is `{{SITE_URL}}`.

## Verifying it works

Do not treat "the page returns 200" or "a request was seen leaving the page" as proof.
The effect to check is a row in the database, from a real browser visit, on a build
that a push produced.

```sh
# 1. the live bundle carries the address as a literal, with no env lookup left
curl -s {{SITE_URL}}/ | grep -o '/_next/static/chunks/[A-Za-z0-9_.~-]*\.js' | sort -u \
  | while read c; do curl -s "{{SITE_URL}}$c" | grep -l 'workers.dev/log' && echo "$c"; done

# 2. after visiting the site in a browser:
npx wrangler d1 execute site-visitor-log --remote \
  --command "SELECT ts, path, network_kind, company, source FROM pageviews ORDER BY ts DESC LIMIT 5"
```

Resource timing in the page does not reliably show the beacon's request, so do not
use it to decide whether the beacon fired.

## Reading the report

```sh
python3 ../seo/visitor_report.py
```

It reads `VISITOR_REPORT_URL` and `VISITOR_LOG_TOKEN` from
`{{CONFIG_DIR}}/analytics.env`. Counts only. When the Worker is unreachable,
blocked by Cloudflare's edge, refuses the token, or returns an incomplete report, it
prints "unknown" and never "zero". Cloudflare's edge rejects Python's default
user-agent (403, error 1010), so the reader sends an identified one.

## Tests

```sh
node --test test/worker.test.mjs test/e2e.test.mjs
```

The end-to-end tests run the real Worker against a real SQLite database with the
external lookup stubbed, so no IP leaves this machine during a test.

The responses in `test/fixtures/` are real ipapi.is replies, captured with and
without a key, with the `ip` and `hostname` fields removed. Capture fixtures only
from public infrastructure addresses, never from a personal connection: this is a
public repository.

## Known limits

- A company name means someone on that organisation's network read a page. It is not a
  lead, and not evidence of a buying decision.
- Home broadband and mobile visitors resolve to their internet provider. Expect most
  traffic to fall here.
- At roughly 40 to 50 page views a week the results will be sparse for weeks.
- A large organisation sharing one network cannot be broken down further.
