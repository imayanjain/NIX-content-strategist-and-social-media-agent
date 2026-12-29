#!/usr/bin/env python3
"""Safety block. Runs before every tool call and stops anything that sends, shares,
publishes, deletes or changes ads, whatever the connector is called on this Claude.

It matches the ACTION, not the connector's name, so it works on any account.
Exit 2 = blocked. If this file cannot run, settings.json blocks the call.
It cannot see what a click in a browser does: those still need the owner's yes.
"""
import json, re, sys

READ = {"get", "list", "read", "search", "fetch", "query", "find", "check", "compute",
        "estimate", "resolve", "preview", "describe", "download", "export", "suggest"}
STOP = {"send", "forward", "reply", "share", "sharing", "publish", "unpublish", "trash", "delete",
        "schedule", "post", "comment", "invite", "permission", "permissions", "deploy", "email",
        "broadcast", "transfer", "purchase", "buy", "filter", "respond"}
# Connectors where only reading is allowed, because almost any change reaches people or money.
READ_ONLY = re.compile(r"(^|[^a-z])(ads?|facebook|instagram|tiktok|linkedin|twitter|threads|pinterest|"
                       r"whatsapp|slack|calendar|zapier|pipedream|buffer|hootsuite|manychat|inr)([^a-z]|$)", re.I)
# These specialists review or research; they never change anything in a connector.
READ_ONLY_AGENTS = {"qa-reviewer", "trend-scout", "content-dna-analyst"}
SECRET = re.compile(r"(?<![\w.])\.env(?!\.example)(?![\w-])|SCRAPE_CREATORS_API_KEY|client_secret|social-agent/youtube/token")

# Platform rules change only through hack_docs.py apply, and that asks the owner every time.
RULES = re.compile(r"knowledge/(core/(?!sources\.md)|CHANGES\.md|[\w-]+-hack-|cross-platform-rules)")
WRITES = re.compile(r">|\btee\b|\bsed\b[^|;&]*\s-\w*i|\b(mv|rm|cp|truncate|dd|patch|perl|install|rsync)\b|git\s+(checkout|restore|rm)|write|unlink|replace|open\(")
APPLY = re.compile(r"hack_docs\.py['\"]?\s+apply\b")


def words(s):
    return [w.lower() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", s)]


def is_read(w):
    w = w[1:] if w[:1] == ["bulk"] else w
    return bool(w) and w[0] in READ and "send" not in w


def reason(call):
    tool, args = call.get("tool_name", ""), call.get("tool_input") or {}
    if not tool.startswith("mcp__"):
        keys = {"Bash": ["command"], "Read": ["file_path"], "Edit": ["file_path"], "Write": ["file_path"],
                "Grep": ["path", "glob", "pattern"], "Glob": ["pattern", "path"]}.get(tool, [])
        if any(SECRET.search(str(args.get(k, ""))) for k in keys):
            return "it touches a private key or sign-in file. The owner sets those up personally."
        if tool in ("Edit", "Write") and RULES.search(str(args.get("file_path", "")).replace("\\", "/")):
            return "platform rules are not edited by hand. Put the change in the month's check file and use scripts/hack_docs.py apply after the owner's yes."
        cmd = str(args.get("command", ""))
        if tool == "Bash" and RULES.search(cmd) and WRITES.search(re.sub(r"\d?>\s*(/dev/null|&\d)", "", cmd)):
            return "platform rules are not edited by hand. Use scripts/hack_docs.py apply after the owner's yes."
        return None
    server, _, action = tool[5:].rpartition("__")
    w = words(action)
    if server == "memory":
        return None
    if server == "claude-artifacts":  # private drafts are fine; changing one that others can see is not
        if "delete" in w:
            return "it deletes something."
        if args.get("shared_live") not in (None, "", "owner"):
            return "this page is already shared, so the change would reach other people."
        return None
    if is_read(w):
        return None
    if READ_ONLY.search(server.replace("_", " ")) or READ_ONLY.search(action.replace("_", " ").replace("-", " ")):
        if not (set(w) & READ) or set(w) & (STOP | {"write", "create", "update"}):
            return "this connector is read-only for the agent."
    if set(w) & STOP or {"request", "access"} <= set(w):
        return "it can send, share, publish or delete."
    if call.get("agent_type") in READ_ONLY_AGENTS:
        return f"{call['agent_type']} may only read."
    return None


def main():
    try:
        call = json.load(sys.stdin)
        why = reason(call)
    except Exception as e:
        print(f"BLOCKED: the safety check failed ({type(e).__name__}).", file=sys.stderr)
        return 2
    if why:
        print(f"BLOCKED by the safety rules: {call['tool_name']}: {why} Do not try another route. "
              "Give the owner the draft and tell them which step they need to do themselves.", file=sys.stderr)
        return 2
    if call.get("tool_name") == "Bash" and APPLY.search(str((call.get("tool_input") or {}).get("command", ""))):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
              "permissionDecisionReason": "This changes platform rules. Allow it only if you have seen the change report and agree."}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
