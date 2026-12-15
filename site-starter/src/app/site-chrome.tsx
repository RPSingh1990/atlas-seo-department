import Link from "next/link";
import { siteName } from "@/data/seo";

// Same two exports the reference site's chrome has, so writing/essay-page.tsx
// works here unchanged. Replace the links with your own sections.
export function SiteHeader() {
  return (
    <header className="site-header">
      <Link className="brand" href="/" aria-label={`${siteName} home`}>
        {siteName}
      </Link>
      <nav className="primary-nav" aria-label="Primary navigation">
        <Link href="/writing">Writing</Link>
        <Link href="/notes">Notes</Link>
        <Link href="/about">About</Link>
      </nav>
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="site-footer">
      <span>{siteName}. Every essay names its sources.</span>
    </footer>
  );
}
