import os
from pathlib import Path
import tempfile
from unittest.mock import patch
from io import BytesIO
import hashlib
import json
import updater

tag = "v9.0.0"
name = "TwitchDownloader-9.0.0-Setup.exe"
url = f"https://github.com/{updater.REPO}/releases/download/{tag}/{name}"
data = b"installer fixture"
asset = dict(
    name=name,
    state="uploaded",
    size=len(data),
    browser_download_url=url,
    digest="sha256:" + hashlib.sha256(data).hexdigest(),
)
release = dict(tag_name=tag, prerelease=False, draft=False, assets=[asset])


def download(payload=data, stop=False):
    response = BytesIO(payload)
    response.geturl = lambda: url
    with patch.object(
        updater,
        "urlopen",
        side_effect=[BytesIO(json.dumps(release).encode()), response],
    ):
        return updater.fetch_installer(tag, lambda percent: None, lambda: stop)


with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, LOCALAPPDATA=temp):
    for content, cancel in [(b"", False), (b"x" * len(data), False), (data, True)]:
        try:
            download(content, cancel)
        except (updater.InvalidPackage, InterruptedError):
            pass
        else:
            raise AssertionError("Invalid installer accepted")
        assert not list(Path(temp).rglob("*.exe"))
    with patch.dict(asset, browser_download_url="https://invalid.example/test"):
        try:
            download()
        except updater.InvalidPackage:
            pass
        else:
            raise AssertionError("Unexpected URL accepted")
    exe = download()
    assert exe.read_bytes() == data
    with patch.object(updater.subprocess, "Popen") as launch:
        updater.install(exe)
        assert launch.call_args.args[0] == [
            str(exe),
            "/S",
            "/UPDATE",
            f"/WAITPID={os.getpid()}",
        ]
