import Link from "next/link";
import { SiteFooter, SiteHeader } from "../site-chrome";
import { TrackedLink } from "../tracked-link";
import type { Essay, EssayBlock } from "@/data/essays";
import { getNextEssay } from "@/data/essays";
import { siteUrl } from "@/data/seo";

function renderInline(text: string) {
  // supports [label](url) inline links inside essay prose
  const parts: React.ReactNode[] = [];
  let last = 0;
  let k = 0;
  for (const m of text.matchAll(/\[([^\]]+)\]\(([^)]+)\)/g)) {
    const idx = m.index ?? 0;
    if (idx > last) parts.push(text.slice(last, idx));
    parts.push(
      <a key={`lnk-${k++}`} href={m[2]} target={m[2].startsWith("/") ? undefined : "_blank"} rel="noreferrer" className="essay-inline-link">
        {m[1]}
      </a>
    );
    last = idx + m[0].length;
  }
  if (last < text.length) parts.push(text.slice(last));
  return parts;
}

function Block({ block }: { block: EssayBlock }) {
  switch (block.kind) {
    case "p":
      return <p>{renderInline(block.text)}</p>;
    case "h2":
      return <h2>{block.text}</h2>;
    case "pull":
      return (
        <aside className="essay-pull">
          <p>{renderInline(block.text)}</p>
        </aside>
      );
    case "list":
      return (
        <ul className="essay-list">
          {block.items.map((item) => (
            <li key={item.slice(0, 40)}>{renderInline(item)}</li>
          ))}
        </ul>
      );
    case "figure":
      return (
        <figure className="essay-figure">
          {/* eslint-disable-next-line @next/next/no-img-element */}
          <img
            src={block.src}
            alt={block.alt}
            width={block.width}
            height={block.height}
            loading="lazy"
          />
          <figcaption>{renderInline(block.caption)}</figcaption>
        </figure>
      );
    case "video":
      return (
        <figure className="essay-figure">
          <video
            src={block.src}
            poster={block.poster}
            width={block.width}
            height={block.height}
            controls
            loop
            playsInline
            preload="metadata"
            aria-label={block.alt}
          />
          <figcaption>{renderInline(block.caption)}</figcaption>
        </figure>
      );
    case "table":
      return (
        <div className="essay-table-wrap">
          <table className="essay-table">
            <thead>
              <tr>
                {block.headers.map((h) => (
                  <th key={h.slice(0, 30)}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {block.rows.map((row) => (
                <tr key={row[0].slice(0, 30)}>
                  {row.map((cell, columnIndex) => (
                    <td key={cell.slice(0, 30)} data-label={block.headers[columnIndex] ?? ""}>
                      {renderInline(cell)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      );
    case "faq":
      return (
        <div className="essay-faq">
          <h2>Frequently asked questions</h2>
          {block.items.map((item) => (
            <div key={item.q.slice(0, 40)}>
              <h3>{item.q}</h3>
              <p>{renderInline(item.a)}</p>
            </div>
          ))}
        </div>
      );
    case "references":
      return (
        <div className="essay-references">
          <p className="section-label">{block.title}</p>
          <ol>
            {block.items.map((ref) => (
              <li key={ref.url}>
                <a href={ref.url} target="_blank" rel="noreferrer">{ref.label}</a>
                <span>: {ref.source}</span>
              </li>
            ))}
          </ol>
        </div>
      );
  }
}

export function EssayPage({ essay }: { essay: Essay }) {
  const next = getNextEssay(essay.slug);

  const faqBlocks = essay.blocks.filter(
    (b): b is Extract<EssayBlock, { kind: "faq" }> => b.kind === "faq",
  );

  const structuredData = {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "BlogPosting",
        "@id": `${siteUrl}/writing/${essay.slug}#article`,
        headline: essay.schema.headline,
        description: essay.schema.description,
        datePublished: essay.dateISO,
        dateModified: essay.dateISO,
        author: {
          "@type": "Person",
          name: "{{OWNER_NAME}}",
          url: siteUrl,
        },
        publisher: { "@id": `${siteUrl}/#person` },
        mainEntityOfPage: `${siteUrl}/writing/${essay.slug}`,
      },
      {
        "@type": "BreadcrumbList",
        itemListElement: [
          { "@type": "ListItem", position: 1, name: "Home", item: siteUrl },
          { "@type": "ListItem", position: 2, name: "Writing", item: `${siteUrl}/writing` },
          {
            "@type": "ListItem",
            position: 3,
            name: essay.title,
            item: `${siteUrl}/writing/${essay.slug}`,
          },
        ],
      },
      ...(faqBlocks.length > 0
        ? [
            {
              "@type": "FAQPage",
              "@id": `${siteUrl}/writing/${essay.slug}#faq`,
              mainEntity: faqBlocks.flatMap((b) =>
                b.items.map((item) => ({
                  "@type": "Question",
                  name: item.q,
                  acceptedAnswer: { "@type": "Answer", text: item.a },
                })),
              ),
            },
          ]
        : []),
    ],
  };

  return (
    <main className="site-shell">
      <SiteHeader />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(structuredData) }}
      />

      <nav className="breadcrumb" aria-label="Breadcrumb">
        <Link href="/">Home</Link>
        <span aria-hidden="true">/</span>
        <Link href="/writing">Writing</Link>
        <span aria-hidden="true">/</span>
        <span>{essay.title}</span>
      </nav>

      <article className="page-hero narrow essay-hero" aria-labelledby="essay-title">
        <p className="section-label">{essay.kicker}</p>
        <h1 id="essay-title">{essay.title}</h1>
        <p className="essay-dek">{essay.dek}</p>
        <p className="essay-meta">
          {essay.dateDisplay} · {essay.readingTime}
        </p>
      </article>

      <div className="section essay-body">
        {essay.blocks.map((block, index) => (
          <Block block={block} key={index} />
        ))}

        {essay.caseStudy ? (
          <p className="essay-case-link">
            Go deeper:{" "}
            <Link className="text-link" href={essay.caseStudy.href}>
              {essay.caseStudy.label}
            </Link>
          </p>
        ) : null}

        {essay.related && essay.related.length > 0 ? (
          <div className="essay-related">
            <p className="section-label">Continue the series</p>
            <ul>
              {essay.related.map((item) => (
                <li key={item.href}>
                  <Link className="text-link" href={item.href}>
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </div>

      <section className="section band-sand case-closing" aria-labelledby="essay-cta">
        <div className="section-heading">
          <p className="section-label">Work with me</p>
          <h2 id="essay-cta">{essay.closing.title}</h2>
          <p className="section-intro">{essay.closing.body}</p>
        </div>
        <TrackedLink
          className="button primary"
          href={essay.closing.href}
          label={essay.closing.cta}
          group="writing"
          destination="linkedin"
          context={`essay-${essay.slug}`}
          target="_blank"
          rel="noreferrer"
        >
          {essay.closing.cta} ↗
        </TrackedLink>
      </section>

      {next ? (
        <section className="section next-strip" aria-label="Next essay">
          <p className="section-label">Next essay</p>
          <Link className="next-link" href={`/writing/${next.slug}`}>
            <span>{next.kicker}</span>
            <strong>{next.title}</strong>
          </Link>
        </section>
      ) : null}

      <SiteFooter />
    </main>
  );
}
