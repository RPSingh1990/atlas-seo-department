-- Adds the network type that ipapi.is itself reports (isp, hosting, business, ...).
-- Stored so the classification can be audited later without re-querying.
ALTER TABLE pageviews ADD COLUMN company_type TEXT;
