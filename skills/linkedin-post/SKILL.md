---
name: linkedin-post
description: Draft the owner's LinkedIn post kit for a published {{SITE_HOST}} essay or a standalone take. Post in one of two shapes that performed for accounts he admires, first-comment link line, WhatsApp one-liner, GIF check, scored by the recalibrated hook checker, outcome logged later. Use whenever a LinkedIn post is drafted, re-drafted or scored. Drafts only; the owner posts himself.
---

# LinkedIn post kit, the calibrated way ({{SITE_HOST}})

Owner's order (2026-12-03), after the analysis of eight posts by two writers he named as
his favourites (Guillermo Flor, 293k followers; Vaibhav Sisinty, 620k): "deploy them in
your LinkedIn post creator or whatever skills or agents or things that you may have that
are tracking it." And on method: "don't care about topics, we need to get better."

**Budget: about 15k tokens. No subagents.** Write, score with one command, fix, deliver.

## 0. The brief this skill writes to

Stated by the agent on 2026-12-03 from the standing orders; the owner may correct any line.

- **Reader:** the person who must decide build versus buy for data, AI and agent work.
  CIO, CTO, VP Engineering, CISO. India and the GCC offices of global enterprises first.
- **Job of one post:** stop the scroll in line one, earn trust with a checkable fact and
  an honest limit, send the reader to the essay, and start a conversation.
  Post, then the essay link in the first comment, then a profile view, then a message.
- **Proof:** his running systems and what he read or measured himself. Humour and a
  personal story are welcome.
- **Never:** client names, employer-internal material, prospect data, investment or
  returns talk, any mention of an agent in public copy, a number that is not in the essay.

## 1. Numbers come from one place

A number may enter a post only if it is in the published essay (`src/data/essays.ts`),
one of its references, or a LEDGER row. Before scoring, grep every digit string in the
draft against the essay source. Two near misses from 2026-12-03, both caught at this step:

- "18,911 stars in five weeks": the repository was created on 27 April.
- "NVIDIA's own test": the 0.49 and 0.74 evaluation was posted by a project collaborator
  (his public profile lists another company). The essay said "a project collaborator".

Credit a finding to who made it, in the words the essay uses.

## 2. Two shapes, and when each fits

### Shape A, "the free tool" (default)

Sisinty's utility post. Four of the eight reference posts, 178 to 1,013 reactions, and a
floor of 178 across the nine of his that were read. The most repeatable shape found.

```
Line one: the finished promise, with a name or a number. 44 to 87 characters.
Line two: confirmation and name. "It is called X." Then the two facts that make it
          checkable (licence, stars, date).
Four to six lines, one sentence each, of what it does. No adjectives.
One concrete example with a number in it.
One line on what you did that the reader did not (read it, ran it, measured it).
The catch: the real limit, with its number, credited to who found it.
One short line that turns the post into a decision.
[One question the reader can answer from their own job.]
Link line: "... in the first comment."
```

88 to 178 words. Links never in the body.

### Shape B, "The X playbook" (only when the subject is hot this week)

Flor's franchise. 407 reactions for ElevenLabs at a $33B round; 119, 69, 3 and 1 for
his other playbooks. High variance: it depends on the company being in the
news and on an audience that wants a teardown. Use it second, never instead of A.

```
Title line with an arc: "The CIO's X playbook: from A to B" (61 to 80 characters)
One line: the news that makes it hot now, with the number.
Four bullets, each led by a number, each with a colon and its meaning.
"Inside the essay:" then a numbered list of the essay's real sections (he lists 10).
"Full breakdown in the first comment."
```

About 180 words. No catch, no question: the list is the promise. Every listed section
must exist in the essay; count them before writing the digits.

### Shapes that did not perform (do not use)

- The news-jack ("BREAKING: ...", "X just replied to Y"): 9 and 16 reactions.
- The interview teaser: 2 and 183 (183 is Sisinty's floor).
- A bare announcement ("NVIDIA released a free tool that..."): the hook scorer put all
  three announcement lines tried on 2026-12-03 in its lowest class (60). Say what the
  reader gets, not what happened.

## 3. Rules, with their evidence and where they are enforced

Run `python3 {{TOOLS_DIR}}/hook-check/hook_check.py <file> --label "<slug>-<a|b>"`. Output:
FAIL, WARN and INFO lines, then one verdict line.

| # | Rule | Evidence (public counts, 2026-12-03) | Level |
|---|------|--------------------------------------|-------|
| 1 | First line under 210 characters | house constant for the phone cut | FAIL |
| 2 | No introduction (I'm excited, Let me, In today's...) | none of the 8 open that way | FAIL |
| 3 | No cliches (game-changer, unlock, delve, landscape...) | none of the 8 | FAIL |
| 4 | Hook score 65 or more | everything at 79+ drew 178+ except one; everything under 75 drew under 20 (9 posts) | FAIL |
| 5 | Hook score 75 or more | same sample, account-confounded (two low scores are Flor's weakest, one is the owner's, which did well per follower) | WARN |
| 6 | A number or a name in line one | 7 of 8 | WARN |
| 7 | First line 90 characters or fewer | the 8 run 44 to 87; the owner's asteroid post is 146 | WARN |
| 8 | 200 words or fewer | the 8 run 88 to 178; the owner's asteroid post is 275 | WARN |
| 9 | Something at stake in the first 210 characters | Bartlett's 18th law | WARN |
| 10 | No unexplained capital letters in line one | reader clarity | WARN |
| 11 | A number or a name every 60 words | house rule; the sample does not separate on it | WARN |

Not signals. Read them, then leave them alone:

| Thing | What the data says | Level |
|-------|--------------------|-------|
| "The catch:" line | Sisinty's device in his free-tool posts (2 of 8) | INFO |
| A question at the end | 4 of 8, the weakest and a strong one alike | INFO |
| Link in the body | Sisinty does both. House rule stays first comment (2026-10-10: about 60% of reach lost) | INFO |
| detect.py human score | no relationship with reactions: 60.3 for a 407 post and for a 60 post, 50.2 for a 6 post, 52.5 for a 400 post | INFO |
| A turn word (but, yet, however) early | 7 of 8 have none | INFO |
| viral-ink engagement and format | 30 to 52 and 37 to 85 for weak and strong alike (the 1,013 post scored 30 on engagement); shown for orientation only | INFO |

**PASS = no FAIL line.** Fix every FAIL. Fix a WARN when the fix costs nothing. Never
chase an INFO line. Before 2026-12-03 the PASS was "hook 65, human 70, a turn, a concrete
detail", and that definition failed 7 of the 8 proven posts while passing the owner's.

House style, from the owner's standing orders, not from the sample: one idea per line;
digits for numbers; sentence case; first person where he did something; no em-dashes; no
"isn't just X, it's Y"; English only; no agent names.

## 4. What every kit contains

1. The post, in Shape A (and Shape B as the second variant when the subject qualifies).
2. **First comment:** one sentence that adds a promise, then the URL. The post's last
   line points there. Paste it immediately after posting.
3. **WhatsApp forward line:** one sentence plus the URL, written to be forwarded.
4. **GIF:** 1080x1080, drawn at 2.6x and downsampled, 20 fps eased motion, shared
   palette. Template `scripts/make-gold-timeline-gif.py`. A copy in `~/Downloads/`.
   Read its captions against rule 1 of this skill.
5. Scores from the checker, and one line on why this shape.

## 5. Procedure

1. Collect the essay's five strongest verified facts and its one honest limit. Read them
   from the essay source or the ship row; do not re-read whole essays.
2. Write line one five ways. Put the benefit in it, and a name. The three announcement
   lines tried on 2026-12-03 scored 60. The benefit line "NVIDIA will draft your
   company's ontology for free." scored 80; the two title lines with an arc scored 76
   and 79.
3. Write Shape A. Add Shape B only if the subject is in the news this week.
4. Grep every digit string in the drafts against the essay. Cut what is not there.
5. Score: `python3 {{TOOLS_DIR}}/hook-check/hook_check.py <file> --label "<slug>-a"`.
   Target: PASS, hook 75 or more, no WARN. Three rounds at most; then ship the best and
   say what is left.
6. Write the first comment and the WhatsApp line. Check the GIF (`ls ~/Downloads/*.gif`,
   open the last frame once if the script changed).
7. Put the new kit at the top of `READY TO POST` in `seo/POSTS.md`, newest first, with
   its scores. Mark the kit it replaces as superseded and say why.
8. LEDGER row (tooling or kit), with the scores and an outcome check date 3 and 7 days
   after the owner posts.
9. Deliver in chat, in this order: the post in a code block, the first comment, the
   WhatsApp line, the image path, the scores, one line on the shape choice. The owner
   reads on his phone.

## 6. After he posts: the outcome

Three days and seven days after, read the public counts without an account:

```
python3 {{TOOLS_DIR}}/hook-check/li_counts.py <post url> --log --label "<slug>-a" --followers <n>
```

It follows the short link by hand, drops the tracking parameters so the view is not
attributed to him, and reads the page's structured data: reactions, comments, age in
days, words. `--log` appends an outcome row to `{{TOOLS_DIR}}/hook-check/log.jsonl` with
reactions per 1,000 followers per day. Compare posts at the same age. The only baseline:
his asteroid post, 9 reactions on 5,912 followers at 1.4 days, 1.1 per 1,000 per day.

What the accounts differ in, beyond craft (the agent's reading, labelled as such):
cadence (Sisinty about daily, Flor three or more a day), an owned channel every post
routes to (his WhatsApp community, a newsletter), and audience size. Nine reactions on
5,912 followers in a day and a half is 1.5 per 1,000 followers; Sisinty's four run 0.3
to 1.6 and Flor's best 1.4, on older posts, so the comparison flatters his. The gap to
those accounts is audience size and cadence, not craft per reader.

## 7. Self-check before delivering (try to disprove the kit)

- Would line one make sense to someone who has never heard of the tool?
- Is every number in the essay, and is every finding credited to who made it?
- Read it once in his voice. Plain, first person, a little dry. Would he say it?
- Does the post say one thing, and does the last line send the reader somewhere?
- Are the sections listed in a Shape B post really in the essay, at that count?

## 8. Worked example (Essay 20, scored 2026-12-03: PASS, hook 80, 165 words, no warnings)

```
NVIDIA will draft your company's ontology for free.

It is called Auto Ontology. Apache 2.0. 18,911 GitHub stars when I checked on 3 December.

It reads your table schemas, columns and query history.
It proposes the business terms and the joins.
It checks every guessed join against the actual rows.
Your experts correct the draft and certify it.

In NVIDIA's example it answers a revenue question with $588.80 from three invoice lines, and shows the six-table join.

I read the whole repository, its issues and a month of public reaction.

The catch: a collaborator on the project ran a 26-question test and posted it in the issues. An agent scored 0.49 without the business documentation. 0.74 with it. A generated ontology in place of that documentation: a gain of 0.06, inside the noise.

The tool writes the first draft. Your people still sign.

If your agent answered "revenue" today, which definition would it pick?

Build or buy guide for a CIO in the first comment.
```

First comment: "What the tool does, where it helps, where it leaves the hard part with
you, and the build-or-buy call with a 90-day plan: {{SITE_URL}}/writing/nvidia-auto-ontology"

The Shape B variant for the same essay scored PASS, hook 79, 191 words, no warnings.
