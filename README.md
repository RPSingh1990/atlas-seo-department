# Atlas — an SEO department run by one agent

Atlas publishes essays for a one-person site, checks them with code instead of opinions, measures what search and LinkedIn give back, and writes every result into a ledger so the next decision uses evidence. It has run on the reference site since October 2026: one wake every morning, a weekly independent audit, twenty-one essays, at a cost under three dollars a month.

**Start with [ATLAS.md](ATLAS.md).** It is the whole system in one file: how Atlas works, the goals, the growth levers, the checkers, the skills, the sources, and the path to set it up from scratch.

## Set it up in four commands

```bash
git clone <this repository>
cd <the repository>
bash bootstrap.sh        # fills the packet with your paths and domain, creates the running copy
bash install-tools.sh    # the pinned open-source tools and skills Atlas calls by name
```

Then follow "Prove it works" in ATLAS.md. The bundle includes a starter site with one essay that passes every gate, so the proof runs before you have a site of your own.

## What is in the box

| Folder | What it holds |
|---|---|
| `law/` | The constitution, playbook, metrics, wake specs, writing checklist, editorial protocol |
| `personas/` | The three critics every essay must survive |
| `prompts/` | The morning wake, the evening wake, the weekly governor |
| `memory-templates/` | Ledger, plan, topics, experiments, queue, post kits, voice, heartbeat |
| `skills/` | Three skills built for Atlas: publish an essay, draft a LinkedIn kit, request indexing |
| `site-scripts/` | The deterministic gates and the image, GIF and video makers |
| `reports/` | Search, analytics, visitor and bridge reports |
| `tools/` | Bootstrap, render, secret scan, the LinkedIn hook checker, page speed, the cost guard |
| `sensors/visitor-log/` | The company-level visitor log (a Cloudflare Worker) |
| `bridge/` | The file contract between Atlas and a second agent |
| `site-starter/` | A minimal site in the shape the checkers expect |
| `config/` | The values file (paths and public values) and the empty secrets template |

No secret is in this repository. `config/atlas.env` is ignored by git, and so is every file that can hold a key.
