import json
import re
from urllib.request import Request, urlopen
from languages import tr

VERSION = "2.3.1"
REPO = "nnik2170-stack/twitch-downloader"
RELEASES = "https://github.com/" + REPO + "/releases/tag/"


def version_tuple(tag):
    if not isinstance(tag, str) or not re.fullmatch(r"v?\d+\.\d+\.\d+", tag):
        raise ValueError("Invalid version")
    return tuple(map(int, tag.lstrip("v").split(".")))


def latest_version():
    req = Request("https://api.github.com/repos/" + REPO + "/releases/latest",
                  headers={"User-Agent": "TwitchDownloader/" + VERSION, "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=12) as response:
        release = json.loads(response.read(1024 * 1024))
    tag = release["tag_name"]
    version_tuple(tag)
    if release.get("draft") or release.get("prerelease"):
        raise ValueError("Not a stable release")
    return tag


def stamp(t):
    t = max(0, int(t))
    return f"{t//3600:02}:{t//60%60:02}:{t%60:02}"


def validate_vod(span, output, code):
    value = re.search(r"(?m)^TD_LENGTH=(\d+(?:\.\d+)?)\s*$", output)
    if code or not value or not (0 < float(value[1]) < 1e10):
        raise ValueError(tr("Не удалось определить длительность VOD. Проверьте ссылку и доступ к записи."))
    length = float(value[1])
    if span[0] >= length or span[1] > length:
        raise ValueError(tr("Выбранный интервал выходит за пределы VOD. Длительность записи — {0}.").format(stamp(length)))
    return length


class Segment:
    def __init__(self, duration):
        self.duration = duration
        self.fields = {}
        self.position = 0

    def feed(self, line):
        key, sep, value = line.strip().partition("=")
        if not sep or not re.fullmatch(r"frame|fps|stream_\d+_\d+_q|bitrate|total_size|out_time(_us|_ms)?|dup_frames|drop_frames|speed|progress", key):
            return False
        self.fields[key] = value.strip()
        if key != "progress":
            return None
        d, self.fields = self.fields, {}
        raw = d.get("out_time_us", d.get("out_time_ms", ""))
        if raw.isdigit():
            self.position = max(self.position, min(self.duration, int(raw) / 1000000))
        speed = d.get("speed","").rstrip("x")
        rate = float(speed) if re.fullmatch(r"\d+(\.\d+)?", speed) else 0
        size = d.get("total_size","")
        mbps = int(size) / 1e6 * rate / self.position if size.isdigit() and self.position and rate else 0
        remaining = int((self.duration - self.position) / rate + .999) if rate else None
        return min(99.9,100*self.position/self.duration), rate, mbps, remaining, value == "end"
