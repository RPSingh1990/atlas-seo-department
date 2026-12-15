import type { Metadata } from "next";

// The two values in double braces are filled in by bootstrap.sh. The rest is the
// same SEO helper the reference site uses: one canonical, one share image,
// one robots policy for every page.
export const siteUrl = "{{SITE_URL}}";
export const siteName = "{{OWNER_NAME}}";
export const defaultSeoDescription =
  "Essays on checking a source before repeating it, written first person and sourced line by line.";
export const ogImage = "/images/og-default.png";

// Every page that exists must be listed here: published_check.py fails a page
// that is live but missing from the sitemap.
export const siteRoutes = [
  { path: "/", changeFrequency: "weekly", priority: 1 },
  { path: "/writing", changeFrequency: "weekly", priority: 0.7 },
  { path: "/writing/read-the-paper-first", changeFrequency: "monthly", priority: 0.8 },
  { path: "/notes", changeFrequency: "monthly", priority: 0.5 },
  { path: "/about", changeFrequency: "yearly", priority: 0.4 },
] as const;

type PageSeo = {
  title: string;
  description: string;
  path?: string;
  noIndex?: boolean;
  keywords?: string[];
  image?: string;
  imageAlt?: string;
};

export function pageMetadata({
  title,
  description,
  path = "/",
  noIndex = false,
  keywords,
  image = ogImage,
  imageAlt,
}: PageSeo): Metadata {
  const canonical = new URL(path, siteUrl).toString();
  const fullTitle = title === siteName ? title : `${title} | ${siteName}`;

  return {
    title,
    description,
    keywords,
    alternates: {
      canonical,
    },
    robots: noIndex
      ? {
          index: false,
          follow: false,
          googleBot: {
            index: false,
            follow: false,
          },
        }
      : {
          index: true,
          follow: true,
          googleBot: {
            index: true,
            follow: true,
            "max-image-preview": "large",
            "max-snippet": -1,
            "max-video-preview": -1,
          },
        },
    openGraph: {
      title: fullTitle,
      description,
      url: canonical,
      siteName,
      type: "website",
      images: [
        {
          url: image,
          width: 1200,
          height: 630,
          alt: imageAlt ?? title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title: fullTitle,
      description,
      images: [image],
    },
  };
}
