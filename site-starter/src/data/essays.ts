export type EssayBlock =
  | { kind: "p"; text: string }
  | { kind: "h2"; text: string }
  | { kind: "pull"; text: string }
  | { kind: "list"; items: string[] }
  | { kind: "figure"; src: string; alt: string; caption: string; width?: number; height?: number }
  | { kind: "video"; src: string; poster: string; alt: string; caption: string; width: number; height: number }
  | { kind: "table"; headers: string[]; rows: string[][] }
  | { kind: "faq"; items: { q: string; a: string }[] }
  | { kind: "references"; title: string; items: { label: string; source: string; url: string }[] };

export type Essay = {
  slug: string;
  kicker: string;
  title: string;
  dek: string;
  dateDisplay: string;
  dateISO: string;
  readingTime: string;
  caseStudy?: { label: string; href: string };
  related?: { label: string; href: string }[];
  blocks: EssayBlock[];
  closing: { title: string; body: string; cta: string; href: string };
  seo: { title: string; description: string; keywords: string[]; ogImage: string };
  schema: { headline: string; description: string };
};

// A golden fixture: one real essay that passes every gate in scripts/preflight.py
// (depth, references, animated figure, reading time, structure, no invented numbers).
// Keep it as the first essay. It is the proof that the checker chain works on a new
// machine, and the shape to copy for the next one.
export const essays: Essay[] = [
  {
    slug: "read-the-paper-first",
    kicker: "Essay 1 · Working notes",
    title: "Read the paper before you write the post",
    dek: "Four habits that stop a confident summary from turning into a confident mistake.",
    dateDisplay: "15 December 2026",
    dateISO: "2026-12-15",
    readingTime: "6 min read",
    caseStudy: { label: "How this site is written", href: "/about" },
    related: [
      { label: "All writing", href: "/writing" },
      { label: "Working notes", href: "/notes" },
    ],
    blocks: [
      {
        kind: "pull",
        text: "The summary said the model had solved it. The paper said four people had been trained, one at a time.",
      },
      {
        kind: "p",
        text: "A research summary lands in your feed at breakfast. By lunch there are twenty posts about it, and most of them repeat the same three numbers. By the time you sit down to write, those numbers feel true because you have seen them so often. That is the moment to slow down. Nothing in this essay is clever. It is a checklist I use whenever a claim is about to go out under my name, and it has saved me from more mistakes than any writing tip I have picked up.",
      },
      { kind: "h2", text: "Why does a summary feel complete?" },
      {
        kind: "p",
        text: "A summary is written to be shared, and sharing rewards certainty. The careful sentences, the ones that start with \"in our sample\" or \"under these conditions\", are the first to go. What remains is a claim with smooth edges. It reads well. It is also the version the authors would be least likely to sign. When I read only the summary, I inherit somebody else's choice about what mattered, and I never see what they dropped.",
      },
      {
        kind: "p",
        text: "The fix isn't to distrust summaries. They are useful maps. The fix is to treat a map as a map, and to open the terrain before I describe it to somebody else. A reader who trusts me does not care how I formed my impression. They care whether it holds, and so should I.",
      },
      { kind: "h2", text: "What are the four habits?" },
      {
        kind: "list",
        items: [
          "Open the primary source. The paper, the filing, the documentation page. Not a post about it.",
          "Find the denominator. Every impressive number is a share of something. Find the something.",
          "Separate what was measured from what was claimed. They are rarely in the same sentence.",
          "Write down what would change your mind, before you have a stake in the answer.",
        ],
      },
      {
        kind: "figure",
        src: "/images/diagrams/source-chain-v1.svg?v=20261215",
        alt: "Four boxes in a row: the paper, a summary, a post, your post. Each arrow between them is labelled with the qualifier that was dropped on that hop.",
        caption: "Every link in the chain drops a qualifier. Your post is the last link, so it inherits every drop.",
        width: 1030,
        height: 300,
      },
      {
        kind: "p",
        text: "The first habit does most of the work. Papers have a limitations section, and almost nobody quotes it. It is usually two paragraphs of plain language that tell you exactly how narrow the result is. On [arXiv](https://arxiv.org/) the full text sits next to the abstract, and [PubMed Central](https://pmc.ncbi.nlm.nih.gov/) does the same for the life sciences. If I read only one section, I read the limitations, because it is the section the summary was written to get past.",
      },
      {
        kind: "p",
        text: "The second habit catches the number that impressed you. \"It works\" is not a result. \"It worked for the four people it was tuned for\" is a result. The denominator is the difference between a headline and a fact, and it is almost always sitting one paragraph below the headline number.",
      },
      {
        kind: "table",
        headers: ["The summary says", "The paper says"],
        rows: [
          ["It works.", "It worked on the examples tested, under the conditions listed."],
          ["It generalises.", "Performance fell on cases the model had not seen."],
          ["Anyone can use it.", "Each new person needs their own tuning data."],
        ],
      },
      {
        kind: "p",
        text: "The third habit is about verbs. A paper measures something. A press release claims something about the world. The gap between \"measured\" and \"claimed\" is where most errors live, and it is a gap of one verb. Read the sentence back with the other verb and see if it still stands. If it doesn't, you have found the soft spot.",
      },
      {
        kind: "p",
        text: "The fourth habit protects the first three. Once I have drafted a post, I want it to be right, and that want is enough to make me skim. So I write the disconfirming sentence first: what result would make me drop this story? If I can't name one, I'm not holding a claim, I'm holding a preference, and a preference should not be published as a finding.",
      },
      { kind: "h2", text: "How long does this take?" },
      {
        kind: "p",
        text: "Longer than writing from the summary, and shorter than a correction. The check that matters most is the one that opens the source and reads the number aloud next to the sentence that quotes it. That takes minutes. [Crossref](https://www.crossref.org/) can tell me in seconds who published a paper and under what terms, and [Retraction Watch](https://retractionwatch.com/) lists the papers that were later withdrawn and why. A retraction takes a week and a piece of the reader's trust that does not come back.",
      },
      {
        kind: "pull",
        text: "A correction costs a week. The check costs minutes. The reader's trust does not come back.",
      },
      {
        kind: "faq",
        items: [
          {
            q: "What is a primary source?",
            a: "The original document: the paper, the filing, the transcript or the documentation page. Anything that describes it is a secondary source, including the summary the authors wrote themselves.",
          },
          {
            q: "Why do summaries drop the limitations?",
            a: "Because limitations make a weaker story and summaries are written to travel. The information is rarely hidden. It sits in a section that is easy to skip.",
          },
          {
            q: "Can I cite a source I have only skimmed?",
            a: "You can, and you will be wrong sometimes. If the claim matters, read the passage that carries it and nothing else. That is the smallest honest version of the first habit.",
          },
        ],
      },
      {
        kind: "references",
        title: "References",
        // one item per line: the freshness gate in preflight.py splits on "{ label:"
        items: [
          { label: "arXiv, the open preprint server where research papers appear with their full text (accessed 2026)", source: "arXiv", url: "https://arxiv.org/" },
          { label: "PubMed Central, the free full-text archive for papers in the life sciences (accessed 2026)", source: "PubMed Central", url: "https://pmc.ncbi.nlm.nih.gov/" },
          { label: "Crossref, the registry that records who published a paper, where and under what terms (accessed 2026)", source: "Crossref", url: "https://www.crossref.org/" },
          { label: "Retraction Watch, which records papers that have been withdrawn and the reasons given (accessed 2026)", source: "Retraction Watch", url: "https://retractionwatch.com/" },
          { label: "Hugging Face Papers, a daily feed of machine learning papers with public discussion (accessed 2026)", source: "Hugging Face", url: "https://huggingface.co/papers" },
        ],
      },
    ],
    closing: {
      title: "Bring me the claim you are about to repeat",
      body: "If a number is about to go into a deck, a post or a proposal, I will read the source behind it and tell you what it does and does not say.",
      cta: "Message me",
      href: "{{OWNER_LINKEDIN_URL}}",
    },
    seo: {
      title: "Read the paper before you write the post",
      description:
        "Four habits that stop a confident summary from turning into a confident mistake: open the source, find the denominator, separate measured from claimed, name what would change your mind.",
      keywords: ["check a source", "read the paper", "verify a claim before publishing"],
      ogImage: "/images/og-essay-read-the-paper.png",
    },
    schema: {
      headline: "Read the paper before you write the post",
      description: "Four habits that stop a confident summary from turning into a confident mistake.",
    },
  },
];

export function getEssay(slug: string) {
  return essays.find((essay) => essay.slug === slug);
}

export function getNextEssay(slug: string) {
  const index = essays.findIndex((essay) => essay.slug === slug);
  if (index === -1 || essays.length === 0) return undefined;
  return essays[(index + 1) % essays.length];
}
