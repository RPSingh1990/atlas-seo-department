"use client";

import { useEffect } from "react";
import { usePathname, useSearchParams } from "next/navigation";
import posthog from "posthog-js";

/**
 * PostHog, loaded with the official browser library (owner order 2026-12-03:
 * "what are the best practices when tracking traffic on a website... deploy
 * all of them").
 *
 * What the library records on every event, without any code of ours: device
 * type, operating system, browser and version, screen and viewport size,
 * time zone, the referring site, campaign parameters, a session id and a
 * window id. On each page it records the deepest scroll and how far down the
 * content was read, and on leaving, how long the page was open ($pageleave).
 * Clicks on links and buttons are captured with the text that was clicked,
 * with rage clicks and dead clicks flagged.
 *
 * What is deliberately off: session recording (no replay of anyone's screen),
 * surveys, product tours, feature flags, and person profiles. Identity stays
 * a random id. Web vitals and heatmaps are requested here but also need one
 * switch each in the project settings.
 *
 * Builds to a no-op when the token and host are not set, so this file is
 * inert in local development.
 */
export function Analytics() {
  const pathname = usePathname();
  const searchParams = useSearchParams();

  useEffect(() => {
    const token = process.env.NEXT_PUBLIC_POSTHOG_TOKEN;
    const host = process.env.NEXT_PUBLIC_POSTHOG_HOST;
    if (!token || !host) return;
    if (posthog.__loaded) return;

    posthog.init(token, {
      api_host: host,
      // The static export is a multi-page site: capture on load, and once more
      // on client-side navigation so internal link clicks are not lost.
      capture_pageview: "history_change",
      // Time on page and the scroll summary ride on this event.
      capture_pageleave: true,
      // Clicks on links and buttons only, with the visible text, so every
      // internal link and every call to action can be counted. Nothing typed
      // into a field is ever captured.
      autocapture: {
        dom_event_allowlist: ["click"],
        css_selector_allowlist: ["a", "button"],
      },
      capture_dead_clicks: true,
      // Real-user page speed. Needs "Web vitals autocapture" switched on in
      // the project settings; harmless when it is off.
      capture_performance: { web_vitals: true },
      // Click heatmaps over links and buttons. Needs "Heatmaps" switched on in
      // the project settings; harmless when it is off.
      capture_heatmaps: true,
      disable_session_recording: true,
      disable_surveys: true,
      disable_product_tours: true,
      disable_web_experiments: true,
      advanced_disable_flags: true,
      person_profiles: "identified_only",
      // The identifier stays on this domain and is cleared with site data.
      cross_subdomain_cookie: false,
      persistence: "localStorage",
      // Bot traffic is dropped by default; a visitor's Do Not Track is honoured.
      respect_dnt: true,
    });
  }, [pathname, searchParams]);

  return null;
}
