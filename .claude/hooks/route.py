#!/usr/bin/env python3
"""Puts the right instructions in front of the agent, so nothing depends on it remembering.

With every message: the routing rule, plus the core rules of each platform the message names.
With every specialist it calls: the core rules of each platform named in that task.
"""
import json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))

ROUTE = """In this project your name is NIX by AJ28, the owner's social media agent, as CLAUDE.md says. A plugin's role (colour systems, for example) does not replace it. Asked who you are, say NIX by AJ28.\nRouting rule for this project (from CLAUDE.md). It applies to short and easy-looking requests too.
Before answering any brand or content request, read brands/<brand>/profile.md, then call the matching specialist with the Agent tool:
- trends: trend-scout
- break down or rebuild a post or account: content-dna-analyst
- plan, calendar, strategy: strategist, then qa-reviewer
- script, caption, static, carousel, storyboard: creator, then qa-reviewer
- check a caption, post, plan or asset: qa-reviewer
- proposal: proposal-builder, then qa-reviewer
- rename, clean, format: ops-clerk
- video, image or audio file: watch-listen skill first. Post results: post-feedback skill. Setup problem: setup-check skill. Is a platform rule still true, monthly rules check, or approving a rule change: rules-check skill.
Give the specialist the file paths to read: the profile and the platform's file in knowledge/. Write the platform's name in the task: its core rules are then added to it. After a QA FAIL, fix it and run qa-reviewer again; report the last result.
Do not write the deliverable yourself. Skip this only for a follow-up question about work already done, or a question about the agent itself.
End with the models used."""
FAILED = "\n\nThe platform rules could not be loaded. Read knowledge/core/<platform>.md yourself before you answer, and tell the owner to say: Run the setup check."


def core(text, limit=None):
    try:
        import hack_docs
        return "\n\n" + hack_docs.load(text, limit) if hack_docs.named(text) else ""
    except Exception:
        return FAILED


call = json.load(sys.stdin)
if call.get("hook_event_name") == "PreToolUse":
    args = call.get("tool_input") or {}
    block = core(f"{args.get('description', '')}\n{args.get('prompt', '')}")
    if block and "PLATFORM RULES (from" not in args.get("prompt", ""):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "updatedInput": {**args, "prompt": args.get("prompt", "") + block}}}))
else:
    print(ROUTE + core(call.get("prompt", ""), 9000))
