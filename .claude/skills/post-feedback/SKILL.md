---
name: post-feedback
description: Feedback loop after posts go live. Compares each post's reach and retention with that account's own median, then updates the brand's memory (past winners/failures) and performance log. Use when the owner says posts are live, pastes metrics, or asks how posts performed. One brand at a time.
---

# Post feedback loop

Model: Sonnet (this is data handling; use `ops-clerk`/Haiku only for CSV cleanup).

1. **Brand first.** Identify exactly one brand. Never combine data from two brands (client folders under one brand stay separate too).
2. **Get data.** From the owner's pasted numbers, a Sheet/CSV they points to, or read-only Meta insights (`get_insights`, `get_instagram_posts`, `get_facebook_posts`) if connected. Required per post: date, platform, account, URL, format, topic, reach, retention % (or average watch time ÷ length). Missing → ask one question. Never estimate numbers.
3. **Append** rows to `brands/<brand>/performance-log.csv` (create with header `post_date,platform,account,post_url,format,topic,reach,retention_pct,notes` if absent). Never overwrite existing rows.
4. **Compare:** `python3 scripts/median_compare.py brands/<brand>/performance-log.csv [--platform X]`. Baseline = the account's own median (needs ≥5 other posts; otherwise say the baseline is too small and don't call winners/failures).
5. **Explain** each WIN (≥1.5×) and FAIL (<0.5×): name the specific hook, format, length, posting time or topic that likely drove it, citing the post. Say "cause unclear" when it is. Check against the platform Hack doc and label (Confirmed / Consensus / Myth / Changed / Agency rule).
6. **Update brand memory:** Drive `profile` doc first, then the local `brands/<brand>/profile.md` (CLAUDE.md memory rule; if Drive is unreachable, write locally and mark `NOT YET IN DRIVE`) → "Past winners" and "Past failures" with: date, URL, metric vs median, the one-line reason, and "what to repeat / avoid". Show the owner the diff summary; keep entries short.
7. Report: one-screen summary (table: post, reach×median, retention×median, verdict), then details.

Never publish or send anything. No vanity metrics (likes/followers) as success evidence.
