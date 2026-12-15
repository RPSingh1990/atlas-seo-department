-- One row per pageview. No raw IP is ever stored: `visitor` is an HMAC of the IP
-- (keyed with a Worker secret) so a repeat visitor can be counted without holding
-- a personal identifier.
-- Retention: rows older than 183 days are deleted by the daily cron.
CREATE TABLE IF NOT EXISTS pageviews (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  ts TEXT NOT NULL,              -- ISO 8601 UTC
  visitor TEXT NOT NULL,         -- HMAC-SHA256(ip, secret), hex
  path TEXT NOT NULL,
  referrer TEXT,                 -- hostname only
  country TEXT,
  city TEXT,
  network_owner TEXT,            -- organisation the IP block is registered to
  network_kind TEXT,             -- hosting | isp | other | unknown
  company TEXT,                  -- ipapi.is company name, when the lookup ran
  source TEXT NOT NULL,          -- ipapi | local | none
  is_bot INTEGER NOT NULL DEFAULT 0,
  lookup_error TEXT              -- why the external lookup did not produce a result
);
CREATE INDEX IF NOT EXISTS idx_pageviews_ts ON pageviews (ts);
CREATE INDEX IF NOT EXISTS idx_pageviews_visitor_ts ON pageviews (visitor, ts);
CREATE INDEX IF NOT EXISTS idx_pageviews_kind ON pageviews (network_kind);
