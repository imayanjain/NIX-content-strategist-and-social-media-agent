#!/usr/bin/env python3
"""Loads, checks and updates the platform rules in knowledge/core/.

  status                    every rule, how old it is, what is broken
  load "<text>"             the rules for the platforms named in the text
  todo                      what the monthly check has to open and compare
  verify <check file>       is this month's check file filled in properly? changes nothing
  stamp <check file>        new "checked" date for rules the official page still confirms
  apply <check file> IDs    put approved changes in (only after the owner's yes; the safety block asks)
"""
import datetime, json, os, re, shutil, sys
from pathlib import Path
from urllib.parse import urlparse

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path(os.environ.get("HACK_DOCS_ROOT") or Path(__file__).resolve().parent.parent)
K = ROOT / "knowledge"
MAX_AGE = 35
NAMES = {
    "youtube": r"youtube|\byt\b|\bshorts?\b(?! (on|of) )",
    "instagram": r"instagram|\binsta\b|\big\b|\breels?\b",
    "facebook": r"facebook|\bfb\b",
    "tiktok": r"tik ?tok",
    "linkedin": r"linked ?in",
    "x": r"twitter|\btweets?\b|\bx\.com\b|(?-i:(?<![\w.×*-])X(?![\w×*'-]))",
    "threads": r"(?-i:\bThreads\b)|threads (app|post|account)|(on|for) threads\b",
    "pinterest": r"pinterest|\bpins?\b",
}
ALL = re.compile(r"\b(all|every|each|8|eight) (the )?(social )?(platforms?|channels?)\b", re.I)
PREFIX = {"YT": "youtube", "IG": "instagram", "FB": "facebook", "TT": "tiktok", "LI": "linkedin", "X": "x", "TH": "threads", "PN": "pinterest"}
META = ["facebook.com", "fb.com", "instagram.com", "meta.com", "threads.com", "threads.net"]
SITES = {"youtube": ["support.google.com", "blog.youtube", "developers.google.com", "blog.google"], "instagram": META, "facebook": META,
         "threads": META, "tiktok": ["tiktok.com"], "linkedin": ["linkedin.com"], "pinterest": ["pinterest.com"],
         "x": ["x.com", "raw.githubusercontent.com/xai-org", "github.com/xai-org"]}
LABELS = ["Confirmed", "Consensus", "Myth", "Changed", "Agency rule", "UNLABELLED - verify"]
RESULTS = ["SAME", "CHANGED", "NEW", "NOT PROVEN", "NOT OPENED"]
ID = re.compile(r"^(YT|IG|FB|TT|LI|X|TH|PN)-(\d\d|NEW)$")


def today():
    return datetime.date.fromisoformat(os.environ.get("HACK_DOCS_TODAY") or datetime.date.today().isoformat())


def table(path, start):
    """Rows of a Markdown table as lists of cells. start: does this first cell begin a data row?"""
    for line in path.read_text(encoding="utf-8").splitlines():
        c = [x.strip().replace("\\|", "|") for x in re.split(r"(?<!\\)\|", line)[1:-1]]
        if c and start.match(c[0]):
            yield c


def rules(p):
    f = K / "core" / f"{p}.md"
    return [dict(zip(["id", "topic", "rule", "label", "section", "source", "checked"], c)) for c in table(f, ID)] if f.exists() else []


def pages():
    return {c[0]: c[1] for c in table(K / "core/sources.md", re.compile(r"^[A-Z]+(\d+|-NEWS)$"))}


def doc(p):
    found = sorted(K.glob(f"{p}-hack-*.md"))
    return found[-1] if found else None


def age(r):
    return (today() - datetime.date.fromisoformat(r["checked"])).days


def named(text):
    return list(NAMES) if ALL.search(text) else [p for p, rx in NAMES.items() if re.search(rx, text, re.I)]


def official(p, url):
    u = urlparse(url)
    host = (u.hostname or "").lower()
    for s in SITES[p]:
        h, _, path = s.partition("/")
        if (host == h or host.endswith("." + h)) and u.path.startswith("/" + path):
            return u.scheme == "https"
    return False


def sheet(p):
    rs = rules(p)
    d = doc(p)
    out = [f"{p.upper()} (full doc: {d.relative_to(ROOT) if d else 'MISSING'})"]
    out += [f"{r['id']} {r['topic']}: {r['rule']} [{r['label']}, {r['section']}, checked {r['checked']}]" for r in rs]
    old = [r["id"] for r in rs if age(r) > MAX_AGE]
    if old:
        out.append(f"WARNING: {len(old)} of these rules were not checked in the last {MAX_AGE} days ({', '.join(old)}). Say so in one line and suggest: \"Run the monthly rules check\".")
    return "\n".join(out)


def load(text, limit=None):
    """The rules block that goes into a chat. Past the limit it names the files to read instead."""
    ps = named(text)
    if not ps:
        return ""
    head = ("PLATFORM RULES (from knowledge/core/, the only source for platform numbers and rules; never use memory):\n")
    tail = ("\nUse these. Open the full doc for anything not listed. End every deliverable with a short \"Rules used\" list, kept apart from client-facing copy: "
            "rule ID, doc section, label, last-checked date. An Agency rule is our choice, never the platform's.")
    cross = sorted(K.glob("cross-platform-rules-*.md"))
    c = "\nThe 10 rules for every platform: " + str(cross[-1].relative_to(ROOT)) if cross else ""
    body = "\n\n".join(sheet(p) for p in ps)
    if limit and len(head + body + tail + c) > limit:
        body = "Read these files now, before you answer: " + ", ".join(f"knowledge/core/{p}.md" for p in ps)
        old = [p for p in ps if any(age(r) > MAX_AGE for r in rules(p))]
        if old:
            body += f"\nWARNING: rules for {', '.join(old)} were not checked in the last {MAX_AGE} days. Say so in one line."
    return head + body + c + tail


def problems():
    bad, pg = [], pages()
    for p in NAMES:
        rs = rules(p)
        if not rs:
            bad.append(f"{p}: no core sheet")
        if not doc(p):
            bad.append(f"{p}: no Hack doc")
        if len({r["id"] for r in rs}) != len(rs):
            bad.append(f"{p}: the same ID twice")
        for r in rs:
            if r["label"] not in LABELS:
                bad.append(f"{r['id']}: label \"{r['label']}\"")
            if not re.match(r"^\d{4}-\d\d-\d\d$", r.get("checked", "")):
                bad.append(f"{r['id']}: no checked date")
            codes = re.findall(r"\b(?:YT|IG|FB|TT|LI|X|TH|PN)\d+\b", r["source"])
            bad += [f"{r['id']}: page {c} is not in sources.md" for c in codes if c not in pg]
            if r["label"] == "Confirmed" and not codes:
                bad.append(f"{r['id']}: Confirmed without an official page")
    for c, u in pg.items():
        if not official(PREFIX[re.match(r"[A-Z]+?(?=\d|-)", c)[0]], u):
            bad.append(f"{c}: {u} is not an official site")
    return bad


def status():
    for p in NAMES:
        rs = rules(p)
        old = [r["id"] for r in rs if age(r) > MAX_AGE]
        print(f"{p:10} {len(rs):3} rules, oldest check {max(map(age, rs), default=0)} days ago{', TOO OLD: ' + ' '.join(old) if old else ''}")
    bad = problems()
    print("\n".join(["BROKEN:"] + bad) if bad else "All sheets are in order.")
    return 1 if bad else 0


def todo():
    pg = pages()
    print(f"Check file to fill: knowledge/checks/{today():%Y-%m}.md")
    for p in NAMES:
        print(f"\n== {p}\nAlways open: {pg.get({v: k for k, v in PREFIX.items()}[p] + '-NEWS', '')} and look for new, changed or removed formats, sizes, lengths, limits, labels and ranking rules")
        for r in rules(p):
            codes = re.findall(r"\b(?:YT|IG|FB|TT|LI|X|TH|PN)\d+\b", r["source"])
            print(f"{r['id']} [{r['label']}] {r['topic']}: {r['rule']}  -> {' '.join(pg[c] for c in codes if c in pg) or 'no own page: read the pages above for anything that contradicts it'}")


def check(path):
    """Reads a check file. Returns rows and what is wrong with them."""
    rows, bad = [], []
    for c in table(Path(path), ID):
        if len(c) != 8:
            bad.append(f"{c[0]}: {len(c)} columns, needs 8"); continue
        r = dict(zip(["id", "result", "page", "quote", "topic", "new", "label", "affects"], c))
        p = PREFIX[r["id"].split("-")[0]]
        r["platform"] = p
        if r["result"] not in RESULTS:
            bad.append(f"{r['id']}: result \"{r['result']}\", use one of {RESULTS}")
        elif not r["result"].startswith("NOT"):
            if not official(p, r["page"]):
                bad.append(f"{r['id']}: \"{r['page']}\" is not an official {p} page")
            if len(r["quote"]) < 8:
                bad.append(f"{r['id']}: no quote from the page")
        if r["result"] in ("CHANGED", "NEW"):
            if not r["new"] or r["label"] not in ("Confirmed", "Changed"):
                bad.append(f"{r['id']}: needs the new rule and the label Confirmed or Changed")
            if r["result"] == "NEW" and not r["topic"]:
                bad.append(f"{r['id']}: needs a topic")
        if (r["result"] == "NEW") != r["id"].endswith("NEW"):
            bad.append(f"{r['id']}: NEW rows use the ID <prefix>-NEW, other rows use the rule's own ID")
        elif r["result"] != "NEW" and r["id"] not in {x["id"] for x in rules(p)}:
            bad.append(f"{r['id']}: no such rule")
        rows.append(r)
    missing = {r["id"] for p in NAMES for r in rules(p)} - {r["id"] for r in rows}
    return rows, bad, sorted(missing)


def verify(path):
    rows, bad, missing = check(path)
    for x in RESULTS:
        print(f"{x:10} {sum(r['result'] == x for r in rows)}")
    print("\n".join(["Fix these first:"] + bad) if bad else "Rows are filled in properly.")
    if missing:
        print(f"Not in the file, so they count as not rechecked: {' '.join(missing)}")
    return 1 if bad else 0


def line(r):
    return "| " + " | ".join(r[k].replace("|", "\\|") for k in ["id", "topic", "rule", "label", "section", "source", "checked"]) + " |"


def save(p, new):
    f = K / "core" / f"{p}.md"
    out, seen = [], set()
    for l in f.read_text(encoding="utf-8").splitlines():
        i = l.split("|")[1].strip() if l.startswith("|") else ""
        if i in new:
            l = line(new[i]); seen.add(i)
        out.append(l)
    out += [line(r) for i, r in new.items() if i not in seen]
    f.write_text("\n".join(out) + "\n", encoding="utf-8")


def code_for(p, url):
    """The page code for this address; adds a row to sources.md if it is a new page."""
    pre = next(k for k, v in PREFIX.items() if v == p)
    pg = pages()
    for c, u in pg.items():
        if c.startswith(pre) and u.rstrip("/") == url.rstrip("/"):
            return c
    code = f"{pre}{max([int(c[len(pre):]) for c in pg if re.fullmatch(pre + r'[0-9]+', c)] + [0]) + 1}"
    f = K / "core/sources.md"
    L = f.read_text(encoding="utf-8").splitlines()
    at = max(i for i, l in enumerate(L) if re.match(rf"\| {pre}(\d+|-NEWS) ", l))
    L.insert(at, f"| {code} | {url} | Added with an approved change | check {today()} |")
    f.write_text("\n".join(L) + "\n", encoding="utf-8")
    return code


def stamp(path):
    rows, bad, _ = check(path)
    if bad:
        print("\n".join(["Nothing changed. Fix these first:"] + bad)); return 1
    n = 0
    for p in NAMES:
        ok = {r["id"] for r in rows if r["platform"] == p and r["result"] == "SAME"}
        new = {r["id"]: {**r, "checked": today().isoformat()} for r in rules(p) if r["id"] in ok}
        if new:
            save(p, new); n += len(new)
    print(f"{n} rules confirmed again and dated {today()}. No rule text was changed.")
    return 0


def apply(path, ids):
    rows, bad, _ = check(path)
    ids = {i.upper().strip(",") for i in ids}
    pick = [r for r in rows if r["id"] in ids and r["result"] in ("CHANGED", "NEW")]
    lost = ids - {r["id"] for r in pick}
    if bad or lost or not ids:
        print("\n".join(["Nothing changed."] + bad + [f"{i}: no CHANGED or NEW row in this file" for i in sorted(lost)] + ([] if ids else ["Name the rule IDs that were approved."]))); return 1
    log = []
    for p in dict.fromkeys(r["platform"] for r in pick):
        d = doc(p)
        n = 1
        while (box := K / "archive" / f"{today()}{'' if n == 1 else f'-{n}'}").joinpath(f"core-{p}.md").exists():
            n += 1
        box.mkdir(parents=True, exist_ok=True)
        shutil.copy(K / "core" / f"{p}.md", box / f"core-{p}.md")
        if d:
            shutil.copy(d, box / d.name)
        have = {r["id"]: r for r in rules(p)}
        pre = next(k for k, v in PREFIX.items() if v == p)
        new, notes = {}, []
        for r in [r for r in pick if r["platform"] == p]:
            i = r["id"]
            if r["result"] == "NEW":
                i = f"{pre}-{max(int(x.split('-')[1]) for x in [*have, *new]) + 1:02}"
            old = have.get(i, {"topic": r["topic"], "rule": "(no rule before)", "label": "-", "section": "top of the doc"})
            new[i] = {"id": i, "topic": old["topic"], "rule": r["new"], "label": r["label"], "section": old["section"], "source": code_for(p, r["page"]), "checked": today().isoformat()}
            notes.append(f"> **{today()}, {i} {old['topic']}:** {r['new']} ({r['label']}, {r['page']}). This beats any older text below.")
            log.append("| " + " | ".join(str(x).replace("|", "\\|") for x in [today(), i, old["rule"], r["new"], r["label"], r["page"], box.relative_to(K)]) + " |")
        save(p, new)
        if d:
            L = d.read_text(encoding="utf-8").split("\n")
            at = 1 if L[0].startswith("<!--") else 0
            d.write_text("\n".join(L[:at] + notes + [""] + L[at:]), encoding="utf-8")
    f = K / "CHANGES.md"
    t = f.read_text(encoding="utf-8").rstrip() if f.exists() else "# Rule changes, newest last\n\n| Date | Rule | Old | New | Label | Official page | Old version kept in knowledge/ |\n|---|---|---|---|---|---|---|"
    f.write_text(t + "\n" + "\n".join(log) + "\n", encoding="utf-8")
    print(f"{len(pick)} approved change(s) saved. Old versions are in knowledge/archive/. Logged in knowledge/CHANGES.md.")
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"status": (0, status), "todo": (0, todo), "load": (1, lambda t: print(load(t) or "No platform named.")), "verify": (1, verify), "stamp": (1, stamp), "apply": (2, lambda f, *i: apply(f, i))}
    if not a or a[0] not in cmds or len(a) - 1 < cmds[a[0]][0]:
        print(__doc__); sys.exit(1)
    sys.exit(cmds[a[0]][1](*a[1:]) or 0)
