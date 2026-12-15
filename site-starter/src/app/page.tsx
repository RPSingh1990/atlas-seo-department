import Link from "next/link";
import { SiteFooter, SiteHeader } from "./site-chrome";
import { defaultSeoDescription, pageMetadata, siteName } from "@/data/seo";

export const metadata = pageMetadata({
  title: siteName,
  description: defaultSeoDescription,
  path: "/",
});

export default function HomePage() {
  return (
    <main className="site-shell">
      <SiteHeader />

      <section className="page-hero narrow" aria-labelledby="home-title">
        <p className="section-label">Home</p>
        <h1 id="home-title">Proof before claims.</h1>
        <p className="section-intro">
          Short essays on checking a source before repeating it. Start with{" "}
          <Link className="text-link" href="/writing">
            the writing
          </Link>
          .
        </p>
      </section>

      <SiteFooter />
    </main>
  );
}
