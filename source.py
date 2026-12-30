"""Public Twitch metadata and paginated VOD chat. No account data is stored."""

import json
import re
import sys
import os
import subprocess
import threading
import time
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.parse import urlsplit
from languages import tr

FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0)
lock = threading.Lock()
_tools = None


def tools(report=print, stopped=lambda: False):
    global _tools
    with lock:
        if not _tools:
            if os.name == "nt":
                import dependencies

                prefix = dependencies.prepare(report, stopped)
                _tools = prefix, str(Path(prefix[-1]) / "ffmpeg.exe")
            else:
                _tools = (
                    [
                        sys.executable,
                        "-m",
                        "yt_dlp",
                        "--ignore-config",
                        "--compat-options",
                        "no-certifi",
                    ],
                    "ffmpeg",
                )
        return _tools


def canonical(text):
    text = text.strip()
    if "://" not in text:
        text = "https://" + text
    u = urlsplit(text)
    if u.scheme in ("https", "http") and not u.username and not u.password:
        if u.hostname in ("www.twitch.tv", "m.twitch.tv", "twitch.tv") and re.fullmatch(
            r"/(?:videos/[0-9]+|[a-zA-Z0-9_]{1,25}(?:/clip/[a-zA-Z0-9_-]+)?)/?", u.path
        ):
            return "https://www.twitch.tv" + u.path.rstrip("/")
        if u.hostname == "clips.twitch.tv" and re.fullmatch(
            r"/[a-zA-Z0-9_-]+/?", u.path
        ):
            return "https://clips.twitch.tv" + u.path.rstrip("/")
    raise ValueError(tr("Вставьте одну ссылку Twitch."))


def vod(url):
    m = re.search(r"/videos/(\d+)$", url)
    return m[1] if m else None


def gql(payload):
    req = Request(
        "https://gql.twitch.tv/gql",
        data=json.dumps(payload).encode(),
        headers={
            "Client-ID": "ue6666qo983tsx6so1t0vnawi233wa",
            "Content-Type": "application/json",
        },
    )
    with urlopen(req, timeout=16) as r:
        result = json.load(r)
    if result.get("errors") or not result.get("data"):
        raise RuntimeError(
            "Twitch: "
            + str(result.get("errors", [{}])[0].get("message", "Unavailable"))
        )
    return result["data"]


def channel(login):
    u = gql(
        {
            "query": "query Channel($login:String!){user(login:$login){profileImageURL(width:70) stream{id title} videos(first:20,type:ARCHIVE){edges{node{id title}}}}}",
            "variables": {"login": login},
        }
    )["user"]
    if not u:
        raise ValueError("Twitch: @" + login + " ?")
    return (
        u.get("profileImageURL"),
        u.get("stream"),
        [e["node"] for e in u["videos"]["edges"]],
    )


def chat(video, start, end, stop, report):
    seen = set()
    cursor = None
    while not stop():
        variables = {"videoID": video}
        if cursor:
            variables["cursor"] = cursor
        else:
            variables["contentOffsetSeconds"] = int(start)
        q = {
            "operationName": "VideoCommentsByOffsetOrCursor",
            "variables": variables,
            "extensions": {
                "persistedQuery": {
                    "version": 1,
                    "sha256Hash": "b70a3591ff0f4e0313d126c6a1502d79a1c02baebb288227c582044aa76adf6a",
                }
            },
        }
        for attempt in range(3):
            try:
                connection = (gql(q).get("video") or {}).get("comments")
                break
            except OSError:
                if attempt == 2:
                    raise
                time.sleep(1 + attempt)
        if not connection:
            raise ValueError(tr("Нет доступных сообщений"))
        edges = connection.get("edges") or []
        if not edges:
            return
        for edge in edges:
            n = edge["node"]
            t = float(n["contentOffsetSeconds"])
            if t >= end:
                return
            if t < start or n["id"] in seen:
                continue
            seen.add(n["id"])
            author = (n.get("commenter") or {}).get("displayName") or "…"
            msg = "".join(
                f.get("text", "") for f in (n["message"].get("fragments") or [])
            )
            if msg:
                yield dict(
                    seconds=round(t - start, 3), vod_seconds=t, user=author, text=msg
                )
        report(max(0, (t - start) / (end - start)))
        if not connection["pageInfo"]["hasNextPage"]:
            return
        nxt = edges[-1].get("cursor")
        if not nxt or nxt == cursor:
            raise RuntimeError("Twitch: chat cursor")
        cursor = nxt
        time.sleep(0.25)
    raise InterruptedError()


def metadata(url, report=print, stop=lambda: False, rewind=False):
    prefix, _ = tools(report, stop)
    args = prefix + [
        "--socket-timeout",
        "15",
        "--retries",
        "2",
        "--no-playlist",
        "--no-warnings",
        "-J",
    ]
    if rewind:
        args += ["--live-from-start"]
    p = subprocess.run(
        args + ["--", canonical(url)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=90,
        creationflags=FLAGS,
    )
    if stop():
        raise InterruptedError()
    if p.returncode:
        raise RuntimeError(
            re.sub(r"https?://\S+", "…", p.stderr.decode("utf8", "replace"))[:350]
        )
    info = json.loads(p.stdout)
    formats = {}
    for f in info.get("formats") or [info]:
        if (
            "audio_only" in str(f.get("format_id", "")).lower()
            or f.get("vcodec") == "none"
            or f.get("ext") in ("mhtml", "json")
            or not f.get("url", "").startswith("https://")
        ):
            continue
        label = str(f.get("format_id", "source"))
        formats[label] = f
    if not formats:
        raise ValueError(tr("Видео недоступно"))
    info["choices"] = dict(reversed(formats.items()))
    return info


def picture(url):
    if not url or not url.startswith("https://"):
        return b""
    with urlopen(url, timeout=12) as r:
        return r.read(4 * 1024 * 1024)


def estimate(f, seconds, fmt):
    if not seconds:
        return 0
    kbps = {"MP3": 192, "M4A": 192, "WAV": 1536}.get(fmt)
    if not kbps:
        kbps = f.get("tbr") or {
            1080: 6000,
            720: 3200,
            480: 1500,
            360: 800,
            160: 300,
        }.get(f.get("height"), 4500)
    return int(kbps * 125 * seconds)


def select(info, quality):
    formats = info["choices"]
    return formats.get(quality) or next(iter(formats.values()))
