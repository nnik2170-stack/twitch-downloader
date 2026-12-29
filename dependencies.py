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

BASE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TwitchDownloader"
URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
TOOLS = ("ffmpeg.exe", "ffprobe.exe")


def works(args):
    try:
        return subprocess.run(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              timeout=15).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def fetch(url, path):
    with urlopen(url, timeout=60) as response, path.open("wb") as out:
        if not response.geturl().startswith("https://"):
            raise ValueError("HTTPS required")
        digest = hashlib.sha256()
        size = 0
        while block := response.read(512 * 1024):
            digest.update(block)
            out.write(block)
            size += len(block)
            if size % (10 * 1024**2) == 0:
                print(f"FFmpeg — {size // 1024**2} MB", flush=True)
        return digest.hexdigest()


def ffmpeg_folder():
    dest = CACHE / "bin"
    found = shutil.which("ffmpeg.exe")
    for folder in [BASE, BASE / "bin", dest] + ([Path(found).parent] if found else []):
        if all((folder / name).is_file() and works([folder / name, "-version"]) for name in TOOLS):
            return folder
    dest.mkdir(parents=True, exist_ok=True)
    for attempt in range(3):
        try:
            print(tr("Загрузка FFmpeg и FFprobe") + f" ({attempt + 1}/3)…", flush=True)
            with tempfile.TemporaryDirectory(dir=CACHE) as tmp:
                stage = Path(tmp)
                archive = stage / "ffmpeg.zip"
                checksum = stage / "sha256"
                fetch(URL + ".sha256", checksum)
                expected = re.search(rb"\b[a-fA-F0-9]{64}\b", checksum.read_bytes())
                if not expected or fetch(URL, archive) != expected[0].decode().lower():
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
        except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as exc:
            if attempt == 2:
                raise RuntimeError(f"FFmpeg — {exc}") from exc
            time.sleep(2)


def prepare():
    env = CACHE / ("env-" + sys.implementation.cache_tag)
    exe = env / "Scripts" / "python.exe"
    if not exe.exists() or not works([exe, "-I", "-c", "import tkinter,pip"]):
        print(tr("Подготовка Python…"), flush=True)
        subprocess.check_call([sys.executable, "-I", "-m", "venv", env])
    if not works([exe, "-I", "-m", "yt_dlp", "--version"]):
        print(tr("Установка yt-dlp…"), flush=True)
        subprocess.check_call([exe, "-I", "-m", "pip", "install", "--disable-pip-version-check",
                               "--upgrade", "--force-reinstall", "yt-dlp"])
    return [str(exe), "-I", "-m", "yt_dlp", "--ffmpeg-location", str(ffmpeg_folder())]
