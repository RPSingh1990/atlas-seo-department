import { SiteFooter, SiteHeader } from "../site-chrome";
import { pageMetadata } from "@/data/seo";

export const metadata = pageMetadata({
  title: "Notes",
  description: "Short working notes that are not essays yet.",
  path: "/notes",
});

export default function NotesPage() {
  return (
    <main className="site-shell">
      <SiteHeader />

      <section className="page-hero narrow" aria-labelledby="notes-title">
        <p className="section-label">Notes</p>
        <h1 id="notes-title">Notes</h1>
        <div className="section essay-body">
          <p>
            Working notes live here. When one grows a source list and a diagram it
            becomes an essay.
          </p>
        </div>
      </section>

      <SiteFooter />
    </main>
  );
}
