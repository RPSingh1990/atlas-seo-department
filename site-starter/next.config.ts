import type { NextConfig } from "next";

// A static export: every page becomes a flat HTML file under out/, which is what
// Cloudflare Pages (or any static host) serves, and what published_check.py --local reads.
const nextConfig: NextConfig = {
  output: "export",
  devIndicators: false,
  images: {
    unoptimized: true,
  },
};

export default nextConfig;
