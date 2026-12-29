#!/usr/bin/env python3
"""Thin Scrape Creators client (stdlib only).

Usage:
  python3 scripts/scrape_creators.py /v1/youtube/channel-videos --param handle=SomeChannel --param sort=popular
  python3 scripts/scrape_creators.py --list          # show known endpoint paths

Reads SCRAPE_CREATORS_API_KEY from ./.env (or the environment). Never prints the key.
Run ONLY when the owner has asked for SCRAPE mode in the current request: each call spends credits.
Base URL and auth header (x-api-key) verified from docs.scrapecreators.com.
Paths marked UNVERIFIED below were not param-checked: confirm at the docs page before relying on params.
"""
import argparse, json, os, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = "https://api.scrapecreators.com"
ROOT = Path(__file__).resolve().parent.parent

KNOWN = {
    "youtube": ["/v1/youtube/channel-videos (verified: channelId|handle, sort=latest|popular)",
                "/v1/youtube/search (query; other params UNVERIFIED)", "/v1/youtube/video", "/v1/youtube/channel"],
    "instagram": ["/v1/instagram/profile (UNVERIFIED params)", "/v2/instagram/user/posts (UNVERIFIED params)",
                  "/v1/instagram/user/reels (handle|user_id; summary-level)", "/v1/instagram/post (UNVERIFIED)"],
    "facebook": ["/v1/facebook/profile/posts (UNVERIFIED params)", "/v1/facebook/post", "/v1/facebook/profile"],
    "linkedin": ["/v1/linkedin/post (verified: url)", "/v1/linkedin/company (UNVERIFIED)", "/v1/linkedin/company/posts (UNVERIFIED)"],
    "tiktok": ["/v3/tiktok/profile/videos (verified: handle, sort_by)", "/v1/tiktok/profile", "/v2/tiktok/video (url)",
               "/v1/tiktok/get-trending-feed (UNVERIFIED)", "/v1/tiktok/songs/popular (UNVERIFIED)",
               "/v1/tiktok/videos/popular (UNVERIFIED)", "/v1/tiktok/search/hashtag", "/v1/tiktok/search/keyword"],
    "twitter": ["/v1/twitter/user-tweets (UNVERIFIED)", "/v1/twitter/search/posts (UNVERIFIED)", "/v1/twitter/tweet"],
    "threads": ["/v1/threads/user/posts (handle)", "/v1/threads/search (UNVERIFIED)", "/v1/threads/post"],
    "pinterest": ["/v1/pinterest/search (UNVERIFIED)", "/v1/pinterest/user/pins", "/v1/pinterest/pin", "/v1/pinterest/topic"],
}


def load_key():
    key = os.environ.get("SCRAPE_CREATORS_API_KEY", "").strip()
    env = ROOT / ".env"
    if not key and env.exists():
        for line in env.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("SCRAPE_CREATORS_API_KEY="):
                key = line.split("=", 1)[1].strip().strip('"').strip("'")
    return key


def main():
    p = argparse.ArgumentParser()
    p.add_argument("path", nargs="?", help="endpoint path, e.g. /v1/youtube/channel-videos")
    p.add_argument("--param", action="append", default=[], help="key=value (repeatable)")
    p.add_argument("--list", action="store_true")
    p.add_argument("--out", help="save JSON to this file instead of printing")
    a = p.parse_args()
    if a.list or not a.path:
        for k, v in KNOWN.items():
            print(k + ":\n  " + "\n  ".join(v))
        return 0
    key = load_key()
    if not key:
        print("ERROR: SCRAPE_CREATORS_API_KEY is not set (add it to .env). Stopping.", file=sys.stderr)
        return 2
    params = dict(kv.split("=", 1) for kv in a.param if "=" in kv)
    url = BASE + a.path + ("?" + urllib.parse.urlencode(params) if params else "")
    req = urllib.request.Request(url, headers={"x-api-key": key, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        print(f"HTTP {e.code} from {a.path}: {e.read().decode('utf-8', 'replace')[:500]}", file=sys.stderr)
        return 1
    except Exception as e:  # network etc.
        print(f"ERROR: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    try:
        body = json.dumps(json.loads(body), indent=2, ensure_ascii=False)
    except ValueError:
        pass
    if a.out:
        Path(a.out).write_text(body, encoding="utf-8")
        print(f"saved {len(body)} chars to {a.out}")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    sys.exit(main())
