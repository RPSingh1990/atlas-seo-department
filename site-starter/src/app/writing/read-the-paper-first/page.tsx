import { EssayPage } from "../essay-page";
import { getEssay } from "@/data/essays";
import { pageMetadata } from "@/data/seo";

// One folder per essay, exactly as the reference site does it. A new essay means
// a new folder like this one plus a line in siteRoutes (src/data/seo.ts).
const essay = getEssay("read-the-paper-first")!;

export const metadata = pageMetadata({
  title: essay.seo.title,
  description: essay.seo.description,
  path: "/writing/read-the-paper-first",
  keywords: essay.seo.keywords,
  image: essay.seo.ogImage,
  imageAlt: essay.seo.title,
});

export default function Page() {
  return <EssayPage essay={essay} />;
}
