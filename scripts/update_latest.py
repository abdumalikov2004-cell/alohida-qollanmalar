#!/usr/bin/env python3
"""Refresh latest.json with the newest full episode of the channel.

Reads the public YouTube feed and takes the newest video whose title ends
with speaker names (full episodes do; shorts and reels do not) and that is
not known to be shorter than MIN_SECONDS. Writes latest.json. On any failure
the existing file is left untouched.
"""
import html
import json
import re
import sys
import urllib.request

CHANNEL_ID = "UCoWnSup-1J9r26_E0S5nLBQ"
MIN_SECONDS = 1200
HOST = "Temurbek Adhamov"
OUT = "latest.json"
UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120 Safari/537.36",
      "Accept-Language": "en-US,en;q=0.9"}

NAME = r"[A-ZÖĞŞÇ][A-Za-zÖöĞğŞşÇç'ʼ’.\-]+(?: [A-ZÖĞŞÇ][A-Za-zÖöĞğŞşÇç'ʼ’.\-]+)+"
NAMES = re.compile(rf"^{NAME}(?:, {NAME})*$")


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", "replace")


def split_title(full):
    """Return (title, guests). Guests only when the tail is clearly a name list."""
    m = re.match(r"^(.*?)\s*\|\s*(.+)$", full)
    if not m:
        m = re.match(r"^(.*[?!])\s+(.+)$", full)
    if m and NAMES.match(m.group(2).strip()):
        return m.group(1).strip(), [n.strip() for n in m.group(2).split(",")]
    return full.strip(), []


def length_of(vid):
    """Video length in seconds, or None when YouTube does not give it (it
    sometimes blocks datacenter addresses)."""
    try:
        page = get(f"https://www.youtube.com/watch?v={vid}")
    except Exception as e:
        print("length lookup failed for", vid, e)
        return None
    m = re.search(r'"lengthSeconds":"(\d+)"', page)
    return int(m.group(1)) if m else None


def main():
    feed = get(f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}")
    entries = re.findall(r"<entry>.*?<yt:videoId>(.*?)</yt:videoId>.*?<title>(.*?)</title>", feed, re.S)
    for vid, title in entries:
        t, guests = split_title(html.unescape(title))
        # Full episodes always end their title with the speakers' names;
        # shorts and reels on this channel do not.
        if not guests:
            continue
        secs = length_of(vid)
        if secs is not None and secs < MIN_SECONDS:
            continue  # known to be short: trailer, clip or short
        new = {"id": vid, "title": t, "guests": guests, "host": HOST}
        try:
            old = json.load(open(OUT))
        except Exception:
            old = None
        if old != new:
            json.dump(new, open(OUT, "w"), ensure_ascii=False)
            open(OUT, "a").write("\n")
            print("updated:", new)
        else:
            print("no change")
        return
    print("no full episode found in feed; keeping current file")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("feed check failed, keeping current file:", e)
        sys.exit(0)
