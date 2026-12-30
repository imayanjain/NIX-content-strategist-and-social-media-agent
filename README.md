# NIX by AJ28

A content strategist and social media agent for Claude Code. It researches trends, breaks down posts, plans calendars, writes and designs content, builds proposals and checks everything before you see it. Platform rules come from the built-in Hack docs by Ayan Jain.

**New here? Read the guide: [docs/how-to-use.pdf](docs/how-to-use.pdf).**

Orchestrator (`CLAUDE.md`) + six sub-agents + one cheap helper, as Claude Code agents/skills. Drafts only: nothing is published, scheduled, sent or shared without your explicit approval.

## Install
You need [Claude Code](https://claude.com/claude-code) and Python 3.
```
git clone https://github.com/imayanjain/NIX-content-strategist-and-social-media-agent NIX
cd NIX && claude
```
Then just give a brief naming the brand. The orchestrator routes and chains (Creator → QA, Strategist → QA, etc.).

| Want | Say | Agent (model) |
|---|---|---|
| Trends | "Trends for [brand] on Instagram + LinkedIn, FREE mode" / "…SCRAPE mode" | `trend-scout` (Sonnet) |
| Break down | "Break down <link>" / "Rebuild that DNA for [brand]" | `content-dna-analyst` (Sonnet; Opus for rebuild) |
| Plan | "Full 3-month plan for [brand], organic + paid module" | `strategist` (Opus) |
| Create | "Carousel for [brand] on <topic>" | `creator` (Sonnet) → `qa-reviewer` |
| QA | "QA this asset" / "Final QA before client submission" | `qa-reviewer` (Sonnet; Opus for final) |
| Proposal | "Build a proposal for <prospect>" | `proposal-builder` (Opus) |
| Look, watch, listen | "Watch this Reel: <file>" / "What is said in this video?" | skill `watch-listen` |
| YouTube data | "Pull my channel numbers" / "Where do people stop watching <video>?" | `scripts/youtube_readonly.py` (read-only) |
| Setup check | "Run the setup check" | skill `setup-check` |
| Mechanical | "Rename these files / clean this CSV" | `ops-clerk` (Haiku) |
| Feedback | "Posts are live: here are the numbers" | skill `post-feedback` |

Model rules are in `CLAUDE.md` (Sonnet default; the orchestrator announces any switch to Opus in one line, and you can say no).

## Structure
```
workspace.md             who the owner and company are (fill this in first)
CLAUDE.md                orchestrator + hard terms + MODEL RULES
.claude/agents/          trend-scout, content-dna-analyst, strategist, creator, qa-reviewer, proposal-builder, ops-clerk
.claude/skills/          post-feedback, watch-listen, setup-check
.claude/hooks/guard.py   safety block: stops send, share, publish, delete and ad changes on any account
.claude/hooks/route.py   reminds the agent to use its specialists on every request
.claude/settings.json    default model + deny list (blocks Meta Ads writes, Gmail send/forward/reply, Drive share/trash, Canva publish)
knowledge/               Hack docs for 8 platforms, cross-platform rules, mind maps (Dec 2026) + README
  core/                  short rule sheet per platform, loads by itself; sources.md = official pages
  checks/ archive/       monthly check files; old versions of changed docs
brands/                  _template-brand.md, prospects/_template-prospect.md; your brand folders go here and git ignores them
scripts/                 setup_check.py, tools_path.py, scrape_creators.py, median_compare.py, watch_listen.py, youtube_readonly.py, pdf_to_png.swift
proposals/_*.md          lessons, standard terms, deck playbook, onboarding kit (read by proposal-builder)
proposals/<brand>/       client proposal files (stay on your machine and Drive, git-ignored)
docs/                    how-to-use guide
.env.example  .gitignore
```

## Setup
Start with `python3 scripts/setup_check.py`, or tell the agent "Run the setup check". It shows what is ready, what is missing and how to fix it.

1. `cp .env.example .env` and set `SCRAPE_CREATORS_API_KEY` (only needed for SCRAPE mode; `.env` is git-ignored; agents are blocked from reading it).
2. Hack docs are already in `knowledge/`. To replace one with a newer edition, see `knowledge/README.md`. Every month: "Run the monthly rules check" (to run it by itself on the 1st, see `knowledge/README.md`). It reports what the platforms changed; nothing goes in until you say yes.
3. Fill `workspace.md` and `proposals/_standard-terms.md`. Add brands by saying "New brand: [name], here is their website", then fill each `brands/<brand>/profile.md`. New pitch: copy `brands/prospects/_template-prospect.md`.

4. `watch-listen` needs its programs installed once per computer: see the Install section in `.claude/skills/watch-listen/SKILL.md`.
5. YouTube data needs a one-time Google sign-in per computer: `python3 scripts/youtube_readonly.py auth`. The key and token live in `~/.config/social-agent/youtube/`, never in this repo.

## Connections needed
Used by the agents: Google Drive, Sheets, Slides, Docs, Canva, Meta Ads Pro, Gmail (blocked for sending).
- **Google Drive**: used to create new Sheets/Decks (Sheets and Slides connectors appear to edit existing files only, so agents create the empty file through Drive `create_file` then fill it) and to save assets. Unconfirmed: this creation flow was read from tool descriptions, not tested.
- **Google Sheets / Slides**: calendar and decks.
- **Canva**: with a brand kit per brand.
- **Meta Ads Pro**: read-only insights (writes are denied).
- Optional per your plan: nothing for X/TikTok/Threads/Pinterest in FREE mode beyond web search.
If something is not connected, agents write markdown to `outputs/<brand>/` and say what to connect.

## Scrape Creators
`python3 scripts/scrape_creators.py --list` shows endpoints. Base URL and `x-api-key` header were verified from their docs; **parameters for Instagram, Facebook, LinkedIn company, X, Pinterest and TikTok trending/popular are unverified**: check docs.scrapecreators.com before first use. Calls cost credits; agents use it only when you ask for SCRAPE mode.

## Limits to know
- Subagents can't ask you questions or call each other; the orchestrator relays and chains.
- A subagent's model is fixed in its frontmatter. Opus for DNA rebuild and final QA works through a model override by the orchestrator, after its one-line notice.
- Compliance and market ad-rule specifics are marked `verify`: they are not sourced from memory.
- Tested from a fresh copy on 29 Dec 2026: every specialist and skill on one real request, the safety block on a dummy connector, and refusals. **Not tested:** Canva, Sheets, Slides, Meta Ads, YouTube sign-in, paid scraping, Chrome, speech accuracy, and Windows.
- The safety block needs `python3`. Without it every tool call is stopped, on purpose. It cannot see clicks inside a browser.

## Licence
MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Ayan Jain. It covers the agent and the Hack docs.
