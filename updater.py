"""Fetch only a newer stable installer from this project's GitHub releases."""

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import workfiles
from urllib.request import Request, urlopen

from features import REPO, VERSION, version_tuple


class InvalidPackage(Exception):
    pass


def fetch_installer(tag, progress, cancelled):
    if version_tuple(tag) <= version_tuple(VERSION):
        raise InvalidPackage()
    name = "TwitchDownloader-" + tag.lstrip("v") + "-Setup.exe"
    url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
    headers = {"User-Agent": "TwitchDownloader/" + VERSION}
    api = f"https://api.github.com/repos/{REPO}/releases/latest"
    with urlopen(Request(api, headers=headers), timeout=15) as response:
        release = json.loads(response.read(1024 * 1024))
    if (
        release.get("tag_name") != tag
        or release.get("draft") is not False
        or release.get("prerelease") is not False
    ):
        raise InvalidPackage()
    assets = [a for a in release["assets"] if a.get("name") == name]
    if len(assets) != 1:
        raise InvalidPackage()
    asset = assets[0]
    size = asset.get("size")
    digest = asset.get("digest") or ""
    if (
        asset.get("browser_download_url") != url
        or asset.get("state") != "uploaded"
        or not isinstance(size, int)
        or not 0 < size <= 250 * 1024**2
        or not re.fullmatch("sha256:[0-9a-f]{64}", digest)
    ):
        raise InvalidPackage()
    cache = Path(os.environ["LOCALAPPDATA"]) / "TwitchDownloader" / "updates"
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / name
    with workfiles.workspace(dir=cache) as tmp:
        part = Path(tmp) / "setup.part"
        checksum = hashlib.sha256()
        count = 0
        with (
            urlopen(Request(url, headers=headers), timeout=25) as response,
            part.open("xb") as out,
        ):
            if not response.geturl().startswith("https://"):
                raise InvalidPackage()
            while chunk := response.read(128 * 1024):
                if cancelled():
                    raise InterruptedError()
                count += len(chunk)
                if count > size:
                    raise InvalidPackage()
                checksum.update(chunk)
                out.write(chunk)
                progress(count * 100 / size)
        if count != size or digest != "sha256:" + checksum.hexdigest():
            raise InvalidPackage()
        if cancelled():
            raise InterruptedError()
        os.replace(part, target)
    return target


def install(path):
    env = os.environ.copy()
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen(
        [str(path), "/S", "/UPDATE", f"/WAITPID={os.getpid()}"],
        cwd=str(path.parent),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


def cleanup():
    cache = (
        Path(os.environ.get("LOCALAPPDATA", Path.home()))
        / "TwitchDownloader"
        / "updates"
    )
    for path in cache.glob("TwitchDownloader-*-Setup.exe"):
        match = re.fullmatch(r"TwitchDownloader-(\d+\.\d+\.\d+)-Setup\.exe", path.name)
        if match and version_tuple(match[1]) <= version_tuple(VERSION):
            try:
                path.unlink()
            except OSError:
                pass
