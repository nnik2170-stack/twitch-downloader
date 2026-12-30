"""Track private scratch directories across crashes, even on other drives."""

import os
from pathlib import Path
import re
import shutil
import threading
import uuid
from contextlib import contextmanager

INDEX = (
    Path(os.environ.get("LOCALAPPDATA", Path.home()))
    / "TwitchDownloader"
    / "work-index"
)
_active = set()
_lock = threading.Lock()


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


@contextmanager
def workspace(dir=None):
    token = uuid.uuid4().hex
    INDEX.mkdir(parents=True, exist_ok=True)
    root = Path(dir or INDEX.parent).resolve()
    work = root / (".td-work-" + token)
    record = INDEX / token
    with _lock:
        _active.add(token)
    try:
        work.mkdir(mode=0o700)
        (work / ".owner").write_text(token, encoding="ascii")
        record.write_text(str(work), encoding="utf-8")
        yield work
    finally:
        try:
            if not linked(work):
                shutil.rmtree(work, ignore_errors=True)
            if not work.exists():
                record.unlink(missing_ok=True)
        except OSError:
            pass
        with _lock:
            _active.discard(token)


def scan(remove=False):
    """Only indexed, inactive, marked workspaces. Never walk the user's video library."""
    total = 0
    count = 0
    failed = 0
    if not INDEX.is_dir() or linked(INDEX):
        return total, count, failed
    with _lock:
        records = [p for p in INDEX.iterdir() if p.name not in _active]
    for record in records:
        try:
            if not re.fullmatch("[0-9a-f]{32}", record.name) or linked(record):
                continue
            work = Path(record.read_text(encoding="utf-8"))
            if (
                not work.is_absolute()
                or work.name != ".td-work-" + record.name
                or linked(work)
            ):
                continue
            mark = work / ".owner"
            if linked(mark) or mark.read_text(encoding="ascii") != record.name:
                continue
            paths = []
            for base, dirs, files in os.walk(work, followlinks=False):
                entries = [Path(base) / n for n in dirs + files]
                if any(linked(p) for p in entries):
                    raise OSError()
                paths.extend(Path(base) / n for n in files)
            amount = sum(p.stat().st_size for p in paths)
            if remove:
                # Keep the ownership marker if a locked file blocks removal.
                for path in paths:
                    if path != mark:
                        path.unlink()
                for base, dirs, _ in os.walk(work, topdown=False):
                    for name in dirs:
                        (Path(base) / name).rmdir()
                mark.unlink()
                work.rmdir()
                record.unlink()
            total += amount
            count += 1
        except (ValueError, OSError):
            failed += 1
    return total, count, failed
