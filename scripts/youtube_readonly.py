#!/usr/bin/env python3
"""Read-only YouTube pull for one channel. Standard library only.

The channel is set in config/youtube.json. If it is blank, the first sign-in decides it.

Credentials live outside the repo in ~/.config/social-agent/youtube/ and are never printed.
Commands: auth | channel | videos | traffic | retention VIDEO_ID
"""
import argparse, base64, glob, hashlib, json, os, secrets, shutil, sys, webbrowser
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlencode, urlparse
from urllib.request import Request, urlopen

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "config", "youtube.json"), encoding="utf-8") as _f:
    SET = json.load(_f)
CHANNEL_ID = SET.get("channel_id", "").strip()
SCOPES = ("https://www.googleapis.com/auth/youtube.readonly "
          "https://www.googleapis.com/auth/yt-analytics.readonly")
CONF = os.path.expanduser("~/.config/social-agent/youtube")
CLIENT, TOKEN = os.path.join(CONF, "client_secret.json"), os.path.join(CONF, "token.json")
DATA = "https://www.googleapis.com/youtube/v3/"
ANALYTICS = "https://youtubeanalytics.googleapis.com/v2/reports"


def fetch(url, params=None, form=None, token=None):
    if params:
        url += "?" + urlencode(params)
    req = Request(url, data=urlencode(form).encode() if form else None)
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urlopen(req, timeout=60) as r:
            return json.load(r)
    except HTTPError as e:
        body = e.read().decode(errors="replace")[:600]
        hint = "\nSign in again: python3 scripts/youtube_readonly.py auth" if "invalid_grant" in body else ""
        sys.exit(f"Google returned {e.code}: {body}{hint}")
    except URLError as e:
        sys.exit(f"Could not reach Google: {e.reason}")


def client():
    if not os.path.exists(CLIENT):
        found = glob.glob(os.path.expanduser("~/Downloads/client_secret*.json"))
        if len(found) != 1:
            sys.exit(f"Need one client file. Found {len(found)} in ~/Downloads.\nPut it at {CLIENT}")
        os.makedirs(CONF, mode=0o700, exist_ok=True)
        shutil.move(found[0], CLIENT)
        os.chmod(CLIENT, 0o600)
        print("Moved your client file out of Downloads to", CONF)
    with open(CLIENT) as f:
        c = json.load(f).get("installed")
    if not c:
        sys.exit("That file is not a 'Desktop app' client. Create a Desktop app client and download it again.")
    return c


def auth():
    c = client()
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    state, got = secrets.token_urlsafe(16), {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
            if q.get("state") == state:
                got.update(q)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Done. You can close this tab and go back to the terminal.")

        def log_message(self, *a):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    server.timeout = 300
    redirect = f"http://127.0.0.1:{server.server_port}"
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode({
        "client_id": c["client_id"], "redirect_uri": redirect, "response_type": "code",
        "scope": SCOPES, "access_type": "offline", "prompt": "consent select_account",
        "state": state, "code_challenge": challenge, "code_challenge_method": "S256"})
    print("Opening your browser. If nothing opens, paste this link:\n" + url)
    webbrowser.open(url)
    server.handle_timeout = lambda: got.setdefault("error", "timed out")
    while not got:
        server.handle_request()
    if "code" not in got:
        sys.exit("No approval received (" + got.get("error", "timed out") + "). Run auth again.")
    t = fetch("https://oauth2.googleapis.com/token", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"], "code": got["code"],
        "code_verifier": verifier, "grant_type": "authorization_code", "redirect_uri": redirect})
    mine = fetch(DATA + "channels", {"part": "snippet", "mine": "true"}, token=t["access_token"]).get("items", [])
    if len(mine) != 1 or (CHANNEL_ID and mine[0]["id"] != CHANNEL_ID):
        names = ", ".join(i["snippet"]["title"] for i in mine) or "no channel"
        sys.exit(f"Wrong channel picked ({names}). Nothing saved. Run auth again and pick {SET.get('handle') or 'the right channel'}.")
    fd = os.open(TOKEN, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump({"refresh_token": t["refresh_token"], "channel_id": mine[0]["id"]}, f)
    print("Connected (read-only) to", mine[0]["snippet"]["title"])


def access_token():
    if not os.path.exists(TOKEN):
        sys.exit("Not connected yet. Run: python3 scripts/youtube_readonly.py auth")
    c = client()
    with open(TOKEN) as f:
        refresh = json.load(f)["refresh_token"]
    return fetch("https://oauth2.googleapis.com/token", form={
        "client_id": c["client_id"], "client_secret": c["client_secret"],
        "refresh_token": refresh, "grant_type": "refresh_token"})["access_token"]


def report(token, start, **params):
    r = fetch(ANALYTICS, {"ids": "channel==MINE", "startDate": start,
                          "endDate": date.today().isoformat(), **params}, token=token)
    head = [h["name"] for h in r.get("columnHeaders", [])]
    return [dict(zip(head, row)) for row in r.get("rows", [])]


def videos(token):
    ch = fetch(DATA + "channels", {"part": "contentDetails", "mine": "true"}, token=token)
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, page = [], ""
    while True:
        r = fetch(DATA + "playlistItems", {"part": "contentDetails", "playlistId": uploads,
                                           "maxResults": 50, "pageToken": page}, token=token)
        ids += [i["contentDetails"]["videoId"] for i in r["items"]]
        page = r.get("nextPageToken")
        if not page:
            break
    out = []
    for n in range(0, len(ids), 50):
        r = fetch(DATA + "videos", {"part": "snippet,contentDetails,statistics,status",
                                    "id": ",".join(ids[n:n + 50])}, token=token)
        for v in r["items"]:
            s = v["snippet"]
            out.append({"id": v["id"], "published": s["publishedAt"][:10],
                        "privacy": v["status"]["privacyStatus"], "length": v["contentDetails"]["duration"],
                        "title": s["title"], "tags": s.get("tags", []),
                        "description": s.get("description", "")[:200],
                        **{k: int(x) for k, x in v["statistics"].items()}})
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["auth", "channel", "videos", "traffic", "retention"])
    p.add_argument("video_id", nargs="?")
    p.add_argument("--start", default="2015-01-01", help="YYYY-MM-DD, default all time")
    a = p.parse_args()
    if a.command == "retention" and not a.video_id:
        p.error("retention needs a VIDEO_ID")
    if a.command == "auth":
        return auth()
    t = access_token()
    basic = "views,estimatedMinutesWatched,averageViewDuration,averageViewPercentage,subscribersGained"
    if a.command == "channel":
        out = report(t, a.start, metrics=basic)
    elif a.command == "videos":
        out = videos(t)
    elif a.command == "traffic":
        out = report(t, a.start, metrics="views,estimatedMinutesWatched",
                     dimensions="insightTrafficSourceType", sort="-views")
    else:
        out = report(t, a.start, metrics="audienceWatchRatio,relativeRetentionPerformance",
                     dimensions="elapsedVideoTimeRatio", filters="video==" + a.video_id)
    json.dump(out, sys.stdout, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
