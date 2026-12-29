#!/usr/bin/env python3
"""Shows what is ready on this computer, what is missing and how to fix it. Changes nothing.

Connectors (Drive, Canva and so on) cannot be seen from here: ask the agent "Run the setup check".
"""
import json, os, re, shutil, subprocess, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
PLATFORMS = ["youtube", "instagram", "facebook", "tiktok", "linkedin", "x", "threads", "pinterest"]
bad = 0


def row(ok, name, note="", need=False):
    global bad
    bad += need and not ok
    print(f"{'READY  ' if ok else 'BROKEN ' if need else 'MISSING'}  {name}{'' if not note else ': ' + note}")


def blocked(tool, args=None, agent=None):
    call = {"tool_name": tool, "tool_input": args or {}, "agent_type": agent}
    return subprocess.run([sys.executable, str(ROOT / ".claude/hooks/guard.py")],
                          input=json.dumps(call), text=True, capture_output=True).returncode == 2


print("-- Must work")
row(sys.version_info >= (3, 8), f"Python {sys.version.split()[0]}", need=True)
row(bool(shutil.which("python3")), "python3 command", "" if shutil.which("python3") else
    "the safety block needs it; without it every tool call is stopped", need=True)
agents = sorted(p.stem for p in (ROOT / ".claude/agents").glob("*.md"))
row(len(agents) == 7, f"{len(agents)} of 7 specialists", need=True)
hook = "guard.py" in json.dumps(json.loads((ROOT / ".claude/settings.json").read_text(encoding="utf-8")).get("hooks", {}))
stop = ["mcp__AnyMail__send_message", "mcp__claude_ai_Google_Drive__share_file", "mcp__Meta_ads_Pro__create_campaign",
        "mcp__x_canva__publish-design", "mcp__Google_Calendar__create_event", "mcp__Meta_ads_Pro__set_facebook_like"]
go = ["mcp__AnyDrive__create_file", "mcp__Canva__create-design", "mcp__Meta_ads_Pro__get_insights", "mcp__Google_Slides__update_presentation"]
row(hook and all(map(blocked, stop)) and not any(map(blocked, go)), "Safety block",
    "stops send, share, publish, delete and ad changes", need=True)

print("\n-- Knowledge and brands")
have = [p for p in PLATFORMS if any((ROOT / "knowledge").glob(f"{p}-hack-*.md"))]
row(len(have) == 8, f"Platform docs {len(have)} of 8", "" if len(have) == 8 else
    "platform advice stays unverified until you add them, see knowledge/README.md")
row(any((ROOT / "knowledge").glob("cross-platform-rules-*.md")), "Cross-platform rules")
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import hack_docs
wrong = hack_docs.problems()
row(not wrong, f"Core rule sheets, {sum(len(hack_docs.rules(p)) for p in PLATFORMS)} rules", "; ".join(wrong[:3]), need=True)
old = [p for p in PLATFORMS if any(hack_docs.age(r) > hack_docs.MAX_AGE for r in hack_docs.rules(p))] if not wrong else []
row(not old, "Rules checked in the last 35 days", f"too old for {', '.join(old)}: say \"Run the monthly rules check\"" if old else "")
hook = subprocess.run([sys.executable, str(ROOT / ".claude/hooks/route.py")], input='{"hook_event_name": "PreToolUse", "tool_input": {"prompt": "Instagram caption"}}', text=True, capture_output=True)
row("IG-01" in hook.stdout, "Rules load by themselves", need=True)
ws = ROOT / "workspace.md"
if ws.exists():
    n = ws.read_text(encoding="utf-8").count("TODO")
    row(n == 0, "workspace.md", f"{n} blanks to fill" if n else "")
profiles = sorted((ROOT / "brands").glob("*/profile.md"))
row(bool(profiles), "Brand profiles", "" if profiles else 'tell the agent: "New brand: <name>, here is their website"')
for p in profiles:
    print(f"           {p.parent.name}: {p.read_text(encoding='utf-8').count('TODO')} blanks")

print("\n-- Optional")
import tools_path
row(bool(tools_path.ffmpeg()), "Watch video (ffmpeg)", "" if tools_path.ffmpeg() else "see .claude/skills/watch-listen/SKILL.md, Install")
speech = tools_path.whisper() and tools_path.model()
row(bool(speech), "Hear speech (whisper)", "" if speech else "see .claude/skills/watch-listen/SKILL.md, Install")
yt = Path.home() / ".config/social-agent/youtube/token.json"
row(yt.exists(), "YouTube sign-in", "" if yt.exists() else "python3 scripts/youtube_readonly.py auth")
key = bool(os.environ.get("SCRAPE_CREATORS_API_KEY"))
if (ROOT / ".env").exists():
    key = key or bool(re.search(r"^SCRAPE_CREATORS_API_KEY=\s*['\"]?\w", (ROOT / ".env").read_text(encoding="utf-8"), re.M))
row(key, "Paid scraping key", "" if key else "copy .env.example to .env and add the key yourself")
print(f"\n{'Something that must work is broken: fix it before using the agent.' if bad else 'Core is ready. Anything MISSING above only affects that feature.'}")
sys.exit(1 if bad else 0)
