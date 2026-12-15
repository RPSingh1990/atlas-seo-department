import posthog from "posthog-js";

type AnalyticsProperties = Record<string, string | number | boolean | null | undefined>;

/**
 * Send one named event to PostHog through the same library instance the page
 * loaded (see src/app/analytics.tsx). A no-op when the library is not loaded,
 * which is the case in local development.
 *
 * The library adds device, browser, session and page properties to every
 * event by itself; this only adds the ones that are ours.
 */
export function captureEvent(event: string, properties: AnalyticsProperties = {}) {
  if (!posthog.__loaded) return;
  posthog.capture(event, properties);
}
