import type { Metadata, Viewport } from "next";
import { Suspense } from "react";
import { Analytics } from "./analytics";
import { defaultSeoDescription, pageMetadata, siteName } from "@/data/seo";
import "./globals.css";

export const metadata: Metadata = pageMetadata({
  title: siteName,
  description: defaultSeoDescription,
  path: "/",
});

export const viewport: Viewport = {
  themeColor: "#faf7f2",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        {children}
        {/* useSearchParams needs a Suspense boundary in a static export */}
        <Suspense fallback={null}>
          <Analytics />
        </Suspense>
      </body>
    </html>
  );
}
