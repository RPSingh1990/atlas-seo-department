import Link from "next/link";
import { SiteFooter, SiteHeader } from "../site-chrome";
import { essays } from "@/data/essays";
import { pageMetadata } from "@/data/seo";

export const metadata = pageMetadata({
  title: "Writing",
  description: "Essays, each one sourced and checked before it ships.",
  path: "/writing",
});

export default function WritingPage() {
  return (
    <main className="site-shell">
      <SiteHeader />

      <section className="page-hero narrow" aria-labelledby="writing-title">
        <p className="section-label">Writing</p>
        <h1 id="writing-title">Essays</h1>
      </section>

      <div className="section narrow">
        <ul className="essay-index">
          {essays.map((essay) => (
            <li key={essay.slug}>
              <Link href={`/writing/${essay.slug}`}>{essay.title}</Link>
              <p>{essay.dek}</p>
            </li>
          ))}
        </ul>
      </div>

      <SiteFooter />
    </main>
  );
}
