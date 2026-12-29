"""First-run setup for the Windows distribution."""
from languages import tr
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
import zipfile

BASE = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TwitchDownloader"
URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
TOOLS = ("ffmpeg.exe", "ffprobe.exe")


def works(args):
    try:
        return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), timeout=30).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def fetch(url, path, report=print, stopped=lambda: False):
    with urlopen(url, timeout=60) as response, path.open("wb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("HTTPS required")
        digest = hashlib.sha256()
        size = 0
        while block := response.read(512 * 1024):
            if stopped():
                raise InterruptedError()
            digest.update(block)
            out.write(block)
            size += len(block)
            if size % (10 * 1024**2) == 0:
                report(f"{path.name} — {size // 1024**2} MB")
        return digest.hexdigest()


def ffmpeg_folder(report=print, stopped=lambda: False):
    dest = CACHE / "bin"
    found = shutil.which("ffmpeg.exe")
    for folder in [BASE, BASE / "bin", dest] + ([Path(found).parent] if found else []):
        if all((folder / name).is_file() and works([folder / name, "-version"]) for name in TOOLS):
            return folder
    dest.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            if stopped():
                raise InterruptedError()
            report(tr("Загрузка FFmpeg и FFprobe") + f" ({attempt + 1}/3)…")
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                stage = Path(tmp)
                archive = stage / "ffmpeg.zip"
                checksum = stage / "sha256"
                fetch(URL + ".sha256", checksum)
                expected = re.search(rb"\b[a-fA-F0-9]{64}\b", checksum.read_bytes())
                if not expected or fetch(URL, archive, report, stopped) != expected[0].decode().lower():
                    raise ValueError("FFmpeg SHA-256 mismatch")
                with zipfile.ZipFile(archive) as z:
                    for name in TOOLS:
                        member, = [m for m in z.namelist() if m.endswith("/bin/" + name)]
                        with z.open(member) as src, (stage / name).open("wb") as out:
                            shutil.copyfileobj(src, out)
                for name in TOOLS:
                    if not works([stage / name, "-version"]):
                        raise RuntimeError(f"Cannot run {name}")
                for name in TOOLS:
                    os.replace(stage / name, dest / name)
            return dest
        except InterruptedError:
            raise
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
            if attempt == 2:
                raise RuntimeError(f"FFmpeg — {exc}") from exc
            time.sleep(2)


def prepare(report=print, stopped=lambda: False):
    dest = CACHE / "bin"
    dest.mkdir(parents=True, exist_ok=True)
    exe = dest / "yt-dlp.exe"
    if not exe.is_file() or not works([exe, "--version"]):
        report(tr("Установка yt-dlp…"))
        url = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/"
        with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
            candidate = Path(tmp) / exe.name
            sums = Path(tmp) / "SHA2-256SUMS"
            fetch(url + sums.name, sums, report, stopped)
            expected = re.search(rb"(?m)^([a-fA-F0-9]{64})[ \t]+\*?yt-dlp\.exe\r?$", sums.read_bytes())
            if not expected or fetch(url + exe.name, candidate, report, stopped) != expected[1].decode().lower():
                raise ValueError("yt-dlp SHA-256 mismatch")
            if not works([candidate, "--version"]):
                raise RuntimeError("Cannot run yt-dlp.exe")
            os.replace(candidate, exe)
    return [str(exe), "--ignore-config", "--ffmpeg-location", str(ffmpeg_folder(report, stopped))]
