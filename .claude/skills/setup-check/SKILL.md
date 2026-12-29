---
name: setup-check
description: Shows what works on this computer or account, what is missing and how to fix it. Use on first run, after moving the agent to another Claude, or when a connector or script fails.
---

# Setup check

1. Run `python3 scripts/setup_check.py`.
2. Look at the tools you have in this session (use ToolSearch if they load on demand). Names differ between accounts, so match by what the tool does. Check: Google Drive, Sheets, Slides, Docs, Canva, Meta Ads insights, a browser.
3. For each connector that exists, make one harmless read (for example, list one recent file). Do not create, change or send anything.
4. Report one table: feature, READY / MISSING / NOT TESTED, what still works without it, and the exact fix. Never call something READY only because its tool is listed.

Never open `.env` or any key or sign-in file. Connectors are added by the owner in their Claude settings.
