# knowledge/: Hack docs and platform rules

Hack docs by Ayan Jain, December 2026.

| What | Where | Who changes it |
|---|---|---|
| Core rules, one short sheet per platform. Load by themselves in every task that names the platform | `core/<platform>.md` | Only `scripts/hack_docs.py apply`, after the owner's yes |
| Official pages the monthly check opens | `core/sources.md` | The check, when a page moves |
| Full Hack docs, mind maps, 10 cross-platform rules | `*-2026-12.md` | The owner |
| Monthly check files | `checks/YYYY-MM.md` | The check |
| Every approved change, old and new | `CHANGES.md` | The script |
| Old versions | `archive/` | The script |

## Every month
The `rules-check` skill runs on the 1st once you switch it on below. By hand: "Run the monthly rules check". It opens the official pages, reports what changed and waits. If a rule was not checked for 35 days, the agent warns you while you work.

Official pages only open where these addresses are allowed: `scripts/hosts.txt` (add them as shown below).

`python3 scripts/hack_docs.py status` shows how old every rule is.

## Switch on the monthly check (once, about five minutes)
1. Put this folder in a private GitHub repository your company owns.
2. At claude.ai/code, make a cloud environment for that repository with limited network access and allow the hosts below. Without them the official pages will not open.
3. Ask Claude there: "Create a scheduled task for the 1st of every month that starts a new session in this environment on this repository with this prompt: Run the monthly rules check. This is a scheduled run: follow the rules-check skill, save the report on its own branch, change no rules, and stop after the report."
4. Open that task at claude.ai/code/routines and add your repository to it. Without this step the run cannot reach the files.
5. Run it once by hand to see that the repository and the pages open.

No GitHub or cloud? Put a monthly reminder in your calendar and say "Run the monthly rules check" yourself. The 35-day warning works either way.

Hosts to allow:
```
support.google.com
blog.youtube
help.instagram.com
creators.instagram.com
about.instagram.com
static.xx.fbcdn.net
about.fb.com
engineering.fb.com
transparency.meta.com
creators.facebook.com
www.meta.com
developers.facebook.com
www.tiktok.com
support.tiktok.com
newsroom.tiktok.com
ads.tiktok.com
lf16-tiktok-web.tiktokcdn-us.com
lf16-cdn-tos.tiktokcdn-us.com
www.linkedin.com
news.linkedin.com
help.x.com
docs.x.com
business.x.com
raw.githubusercontent.com
help.pinterest.com
create.pinterest.com
business.pinterest.com
policy.pinterest.com
newsroom.pinterest.com
```

## Replacing a whole Hack doc yourself
1. Name it `<platform>-hack-YYYY-MM.md`, `mind-maps-YYYY-MM.md` or `cross-platform-rules-YYYY-MM.md` and move the old one to `archive/YYYY-MM/`. The newest file is used.
2. Keep the labels: Confirmed, Consensus, Myth, Changed, Agency rule.
3. Update that platform's core sheet to match, then run `python3 scripts/hack_docs.py status`.

## Known limits
Loaded 2026-12-15 from PDF text exports. Tables are flattened (TikTok's were rebuilt; check the PDF before quoting a single cell) and the mind maps are out of order, so take numbers from the platform docs. The 10 cross-platform rules are copied word for word from the first page of the mind maps.
