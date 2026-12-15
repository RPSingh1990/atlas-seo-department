import { SiteFooter, SiteHeader } from "../site-chrome";
import { pageMetadata } from "@/data/seo";

export const metadata = pageMetadata({
  title: "About",
  description: "Who writes this site and how each essay is checked.",
  path: "/about",
});

export default function AboutPage() {
  return (
    <main className="site-shell">
      <SiteHeader />

      <section className="page-hero narrow" aria-labelledby="about-title">
        <p className="section-label">About</p>
        <h1 id="about-title">How this site is written</h1>
        <div className="section essay-body">
          <p>
            Every essay here opens the primary source behind its claims, names that
            source in a references block, and passes a set of mechanical checks before it
            is published. The essay page carries the checklist result with it: a figure
            that moves, references dated inside the last two years, and a reading time
            that matches the word count.
          </p>
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
