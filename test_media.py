"""Offline media integration checks using a generated HLS fixture."""

from functools import partial
from pathlib import Path
from unittest.mock import patch
import tempfile
import http.server
import threading
import subprocess
import json
import media
import source


def ff(*args):
    return subprocess.check_output(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", *map(str, args)]
    )


def probe(path):
    return json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_format",
                "-show_streams",
                "-of",
                "json",
                str(path),
            ]
        )
    )


def test(root):
    ff(
        "-f",
        "lavfi",
        "-i",
        "testsrc2=s=320x180:r=30",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=700:sample_rate=48000",
        "-t",
        "8",
        "-c:v",
        "libx264",
        "-preset",
        "ultrafast",
        "-g",
        "30",
        "-c:a",
        "aac",
        "-f",
        "hls",
        "-hls_time",
        "1",
        "-hls_list_size",
        "0",
        root / "x.m3u8",
    )
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0),
        partial(http.server.SimpleHTTPRequestHandler, directory=str(root)),
    )
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/x.m3u8"
    source._tools = ([], "ffmpeg")
    info = {
        "title": "Fixture",
        "duration": 8,
        "choices": {"180p": dict(url=url, protocol="m3u8_native", fps=30, height=180)},
    }
    job = dict(
        id="test",
        parallel=2,
        format="MP4",
        quality="180p",
        url="https://www.twitch.tv/videos/1",
        folder=str(root),
        merge=True,
        ranges=[[1.5, 2.5], [5, 7]],
    )

    def run():
        return Path(media.run(job, lambda: False, lambda *_: None, info))

    dest = run()
    assert len(list(dest.glob("*.mp4"))) == 3
    assert abs(float(probe(dest / "Merged.mp4")["format"]["duration"]) - 3) < 0.1
    assert int(probe(next(dest.glob("01*.mp4")))["streams"][0]["nb_frames"]) == 30
    assert media.frame_at(info["choices"]["180p"], 1.5, 8, lambda: False).startswith(
        b"\x89PNG"
    )
    job.update(id="joined", only_merged=True)
    joined = run()
    assert list(joined.iterdir()) == [joined / "Merged.mp4"]
    assert abs(float(probe(joined / "Merged.mp4")["format"]["duration"]) - 3) < 0.1
    assert len(list(dest.glob("*.mp4"))) == 3
    job.update(merge=False, ranges=[[0.5, 2]])
    for fmt in ["MP3", "M4A", "WAV"]:
        job.update(id=fmt, format=fmt)
        out = next(run().glob("*." + fmt.lower()))
        assert probe(out)["streams"][0]["codec_type"] == "audio"
        assert abs(float(probe(out)["format"]["duration"]) - 1.5) < 0.1
    with patch.object(
        source,
        "chat",
        return_value=[dict(user="Chat", text="Hello", seconds=0, vod_seconds=0.5)],
    ):
        job.update(id="chat", format="MOV")
        out = next(run().glob("*.mov"))
        assert out.with_suffix(".json").is_file()
        plane = ff(
            "-i", out, "-vframes", "1", "-vf", "alphaextract", "-f", "rawvideo", "-"
        )
        assert min(plane) == 0 and max(plane) == 255
    job.update(ranges=[[1, 9]])
    try:
        run()
    except ValueError:
        pass
    else:
        raise AssertionError("out of bounds")
    server.shutdown()
    server.server_close()
    print("HLS ranges, join, WAV, MP3, M4A, JSON and alpha MOV passed")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        test(Path(d))
