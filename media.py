"""Segment transfer, local frame trimming, muxing and transparent chat export."""

import json
import re
import shutil
import subprocess
import workfiles
import os
import threading
import time
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import urlopen
from concurrent.futures import ThreadPoolExecutor
import source
from languages import tr
from features import stamp


class Limit:
    def __init__(self):
        self.rate = self.next = 0
        self.lock = threading.Lock()

    def charge(self, size, stop):
        if not self.rate:
            return
        with self.lock:
            self.next = max(self.next, time.monotonic()) + size / max(1, self.rate)
            deadline = self.next
        while self.rate and time.monotonic() < deadline and not stop():
            time.sleep(0.04)


limit = Limit()


def playlist(url):
    with urlopen(url, timeout=22) as r:
        base = r.geturl()
        data = r.read(20 * 1024**2).decode("utf8")
    seq = 0
    init = None
    start = 0.0
    duration = None
    chunks = []
    for row in data.splitlines():
        if row.startswith("#EXT-X-MEDIA-SEQUENCE:"):
            seq = int(row.split(":")[1])
        elif row.startswith("#EXT-X-MAP:"):
            init = urljoin(base, re.search('URI="([^"]+)"', row)[1])
        elif row.startswith("#EXTINF:"):
            duration = float(row.split(":")[1].split(",")[0])
        elif row.startswith("#EXT-X-KEY:") and "METHOD=NONE" not in row:
            raise ValueError(tr("Видео недоступно"))
        elif row.startswith("#EXT-X-BYTERANGE:"):
            raise ValueError(tr("Видео недоступно"))
        elif row and not row.startswith("#") and duration is not None:
            chunks.append((seq, start, start + duration, init, urljoin(base, row)))
            duration = None
            seq += 1
            start = chunks[-1][2]
    if not chunks:
        raise ValueError(tr("Видео недоступно"))
    return chunks, "#EXT-X-ENDLIST" in data


def transfer(url, out, stop, update):
    if not url.startswith(("https://", "http://127.0.0.1:")):
        raise ValueError("URL")
    offset = out.tell()
    for attempt in range(3):
        try:
            with urlopen(url, timeout=25) as r:
                length = int(r.headers.get("Content-Length", 0))
                size = 0
                while data := r.read(65536):
                    if stop():
                        raise InterruptedError()
                    limit.charge(len(data), stop)
                    out.write(data)
                    size += len(data)
                    update(size / length if length else 0)
                if length and size != length:
                    raise OSError("Incomplete transfer")
                if not size:
                    raise OSError("Empty transfer")
                return
        except InterruptedError:
            out.seek(offset)
            out.truncate()
            raise
        except OSError:
            out.seek(offset)
            out.truncate()
            if attempt == 2 or stop():
                raise
            time.sleep(attempt + 1)


def capture(f, dest, pair, live, stop, update):
    url = f["url"]
    with dest.open("wb") as out:
        if "m3u8" not in f.get("protocol", "") and ".m3u8" not in url.split("?")[0]:
            transfer(url, out, stop, lambda n: update(n, out.tell()))
            return pair[0] if pair else 0
        last = init = None
        skip = 0.0
        idle = time.monotonic()
        while True:
            if stop():
                break
            chunks, finished = playlist(url)
            if live and last is None:
                chunks = chunks[-2:]
            if pair:
                chunks = [c for c in chunks if c[2] > pair[0] and c[1] < pair[1]]
                if not chunks:
                    raise ValueError(tr("Видео недоступно"))
                skip = max(0, pair[0] - chunks[0][1])
            for i, (seq, a, b, header, link) in enumerate(chunks):
                if last is not None and seq <= last:
                    continue
                if stop():
                    break
                if header and header != init:
                    transfer(header, out, stop, lambda n: None)
                    init = header
                try:
                    transfer(
                        link,
                        out,
                        stop,
                        lambda n: update(
                            (i + n) / len(chunks) if not live else 0, out.tell()
                        ),
                    )
                except InterruptedError:
                    if live and last is not None:
                        break
                    raise
                last = seq
                idle = time.monotonic()
                update((i + 1) / len(chunks) if not live else 0, out.tell())
            if not live or finished or stop() or time.monotonic() - idle > 65:
                break
            for _ in range(20):
                if stop():
                    break
                time.sleep(0.1)
        if last is None or (not live and stop()):
            raise InterruptedError()
    return skip


def encode(args, folder, stop, progress, duration):
    ff = source.tools()[1]
    cmd = [
        ff,
        "-nostdin",
        "-hide_banner",
        "-y",
        "-loglevel",
        "error",
        "-progress",
        "pipe:1",
        *map(str, args),
    ]
    with subprocess.Popen(
        cmd,
        cwd=folder,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        creationflags=source.FLAGS,
        encoding="utf8",
        errors="replace",
    ) as p:
        errors = []
        try:
            for line in p.stdout:
                if stop():
                    raise InterruptedError()
                if line.startswith("out_time_us=") and duration:
                    v = line.split("=")[1].strip()
                    if v.isdigit():
                        progress(min(0.999, int(v) / 1e6 / duration))
                elif "=" not in line:
                    errors.append(line)
            if p.wait():
                raise RuntimeError("FFmpeg: " + "".join(errors)[-350:])
        finally:
            if p.poll() is None:
                p.kill()


def ass_time(t):
    x = round(t * 100)
    return f"{x // 360000}:{x // 6000 % 60:02}:{x // 100 % 60:02}.{x % 100:02}"


def overlay(messages, duration, folder, path, stop, progress):
    # Bound event density for large channels. Keep the unabridged JSON alongside.
    with (folder / "chat.ass").open("w", encoding="utf-8-sig") as file:
        file.write("""[Script Info]
ScriptType: v4.00+
PlayResX: 640
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Chat,Arial,27,&H00FFFFFF,&H00FFFFFF,&H00130F10,&H90000000,0,0,0,0,100,100,0,0,1,2,0,1,15,15,16,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""")

        def clean(t):
            return re.sub(r"[{}\\\r\n]", " ", t)

        import textwrap

        lines = []
        for i, m in enumerate(messages):
            a = m["seconds"]
            b = messages[i + 1]["seconds"] if i + 1 < len(messages) else duration
            lines.append(
                r"{\b1\c&HFFB58D&}" + clean(m["user"])[:28] + r"{\b0\c&HFFFFFF&}"
            )
            lines.extend(textwrap.wrap(clean(m["text"]), 32)[:5])
            lines = lines[-28:]
            if int(a * 10) == int(b * 10):
                continue
            text = r"\N".join(lines)
            file.write(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Chat,,0,0,0,,{text}\n")
    encode(
        [
            "-f",
            "lavfi",
            "-i",
            "color=black@0.0:s=640x1080:r=10,format=rgba",
            "-t",
            duration,
            "-vf",
            "ass=chat.ass:alpha=1,format=argb",
            "-c:v",
            "qtrle",
            "-pix_fmt",
            "argb",
            path,
        ],
        folder,
        stop,
        progress,
        duration,
    )


def run(job, stop, report, info=None):
    url = job["url"]
    if info is None:
        info = source.metadata(
            url, lambda msg: report(0, msg), stop, job.get("rewind", False)
        )
    f = source.select(info, job["quality"])
    fmt = job["format"]
    live = bool(info.get("is_live")) and not source.vod(url)
    duration = info.get("duration") or 0
    ranges = job["ranges"] or [None]
    for pair in ranges:
        if pair and not (duration and 0 <= pair[0] < pair[1] <= duration + 0.00001):
            raise ValueError(
                tr(
                    "Выбранный интервал выходит за пределы VOD. Длительность записи — {0}."
                ).format(stamp(duration))
            )
    total = sum(b - a for a, b in job["ranges"]) if job["ranges"] else duration
    stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", info.get("title") or "Twitch")[
        :65
    ].strip(". ")
    dest = Path(job["folder"]).expanduser().resolve() / (job["id"] + " " + stem)
    dest.mkdir(parents=True, exist_ok=True)
    if fmt not in ("JSON", "MOV") and shutil.disk_usage(dest).free < source.estimate(
        f, total, fmt
    ):
        raise OSError(tr("Недостаточно места"))
    start = time.monotonic()
    stats = [[0.0, 0] for _ in ranges]
    guard = threading.Lock()
    last = [0.0]

    def meter(i, n, size=None):
        with guard:
            stats[i][0] = n
            if size is not None:
                stats[i][1] = size
            now = time.monotonic()
            if now - last[0] < 0.16 and n < 1:
                return
            last[0] = now
            elapsed = max(0.01, now - start)
            frac = sum(x[0] for x in stats) / len(stats)
            speed = sum(x[1] for x in stats) / elapsed / 1e6
            label = f"{speed:.2f} MB/s" if speed else ""
            if frac > 0 and not live:
                label += (
                    "   " + tr("Осталось") + " ≈ " + stamp(elapsed * (1 - frac) / frac)
                )
            report(frac * (90 if job["merge"] else 99), label)

    failed = threading.Event()

    def halted():
        return failed.is_set() or stop()

    merge = job["merge"] and len(ranges) > 1 and fmt == "MP4"
    only_merged = merge and job.get("only_merged", False)
    with workfiles.workspace(dir=dest) as tmp:
        base = Path(tmp)

        def one(item):
            i, pair = item
            if halted():
                raise InterruptedError()
            local = base / str(i)
            local.mkdir()
            length = pair[1] - pair[0] if pair else duration
            filename = f"{i + 1:02d}" + (
                " " + stamp(pair[0]).replace(":", "-") if pair else " " + stem[:35]
            )
            out = (
                (base / f"{i}.mp4")
                if only_merged
                else dest / (filename + "." + fmt.lower())
            )
            part = local / ("out." + fmt.lower())
            if fmt in ("JSON", "MOV"):
                if not source.vod(url) or not length:
                    raise ValueError(tr("Нет доступных сообщений"))
                a, b = pair or (0, duration)
                msgs = list(
                    source.chat(
                        source.vod(url),
                        a,
                        b,
                        halted,
                        lambda n: meter(i, n * (0.4 if fmt == "MOV" else 1)),
                    )
                )
                if not msgs:
                    raise ValueError(tr("Нет доступных сообщений"))
                out.with_suffix(".json").write_text(
                    json.dumps(msgs, ensure_ascii=False, indent=1), encoding="utf8"
                )
                if fmt == "MOV":
                    overlay(
                        msgs,
                        length,
                        local,
                        part,
                        halted,
                        lambda n: meter(i, 0.4 + n * 0.6),
                    )
                    part.replace(out)
                meter(i, 1)
                return out
            raw = local / "input.bin"
            try:
                offset = capture(
                    f, raw, pair, live, halted, lambda n, size: meter(i, n * 0.80, size)
                )
            except Exception:
                if not live or not raw.exists() or raw.stat().st_size < 2048:
                    raise
                offset = 0
            args = ["-i", raw]
            if pair:
                args += ["-ss", f"{offset:.8f}", "-t", f"{length:.8f}"]
            if fmt == "MP4":
                args += ["-map", "0:v:0", "-map", "0:a:0?"]
                if pair:
                    args += [
                        "-c:v",
                        "libx264",
                        "-preset",
                        "veryfast",
                        "-threads",
                        "4",
                        "-crf",
                        "18",
                        "-pix_fmt",
                        "yuv420p",
                        "-c:a",
                        "aac",
                        "-b:a",
                        "192k",
                    ]
                else:
                    args += ["-c", "copy"]
                args += ["-movflags", "+faststart"]
            else:
                args += [
                    "-vn",
                    "-map",
                    "0:a:0",
                    "-ac",
                    "2",
                    "-ar",
                    "48000",
                    "-c:a",
                    {"MP3": "libmp3lame", "M4A": "aac", "WAV": "pcm_s16le"}[fmt],
                ]
                if fmt != "WAV":
                    args += ["-b:a", "192k"]
            try:
                encode(
                    args + [part],
                    local,
                    failed.is_set if live else halted,
                    lambda n: meter(i, 0.80 + 0.2 * n),
                    length,
                )
                part.replace(out)
            except Exception:
                if live:
                    raw.replace(dest / "recovery.ts")
                raise
            raw.unlink()
            meter(i, 1)
            return out

        with ThreadPoolExecutor(max_workers=job["parallel"]) as pool:
            from concurrent.futures import as_completed

            futures = [pool.submit(one, item) for item in enumerate(ranges)]
            try:
                for future in as_completed(futures):
                    future.result()
            except Exception:
                failed.set()
                raise
        outputs = [future.result() for future in futures]
        if merge:
            if not only_merged:
                for i, file in enumerate(outputs):
                    try:
                        os.link(file, base / f"{i}.mp4")
                    except OSError:
                        shutil.copyfile(file, base / f"{i}.mp4")
            (base / "list.txt").write_text(
                "".join(f"file '{i}.mp4'\n" for i in range(len(outputs)))
            )
            encode(
                [
                    "-f",
                    "concat",
                    "-safe",
                    "1",
                    "-i",
                    "list.txt",
                    "-c",
                    "copy",
                    "-movflags",
                    "+faststart",
                    "joined.mp4",
                ],
                base,
                stop,
                lambda n: report(90 + n * 10, "MP4"),
                total,
            )
            (base / "joined.mp4").replace(dest / "Merged.mp4")
    return str(dest)


def frame_at(f, second, duration, stop):
    """Decode a paused frame from the nearest HLS fragment, even if Qt seeks to a keyframe."""
    second = max(0, min(second, duration - 1 / (f.get("fps") or 30)))
    with workfiles.workspace() as d:
        path = Path(d) / "frame.bin"
        if "m3u8" in f.get("protocol", ""):
            offset = capture(
                f,
                path,
                (second, min(duration, second + 0.3)),
                False,
                stop,
                lambda *_: None,
            )
            inp = ["-i", str(path), "-ss", str(offset)]
        else:
            inp = ["-ss", str(second), "-i", f["url"]]
        if stop():
            raise InterruptedError()
        cmd = [
            source.tools()[1],
            "-v",
            "error",
            "-nostdin",
            *inp,
            "-frames:v",
            "1",
            "-vf",
            "scale=960:-2",
            "-f",
            "image2pipe",
            "-c:v",
            "png",
            "-",
        ]
        result = subprocess.run(
            cmd, capture_output=True, timeout=35, creationflags=source.FLAGS
        )
        if not result.stdout:
            raise RuntimeError(tr("Предпросмотр недоступен для этого качества."))
        return result.stdout
