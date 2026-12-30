from pathlib import Path
from unittest.mock import patch
import tempfile
import workfiles
import uuid

with (
    tempfile.TemporaryDirectory() as d,
    patch.object(workfiles, "INDEX", Path(d) / "index"),
):
    root = Path(d)
    video = root / "Merged.mp4"
    video.write_bytes(b"keep")
    other = root / "tmp-old"
    other.mkdir()
    with workfiles.workspace(dir=root) as active:
        (active / "input.bin").write_bytes(b"running")
        assert workfiles.scan(True) == (0, 0, 0)
        with patch.object(workfiles.shutil, "rmtree"):
            with workfiles.workspace(dir=root) as orphan:
                (orphan / "0").mkdir()
                (orphan / "0" / "input.bin").write_bytes(b"test" * 100)
        record = workfiles.INDEX / uuid.uuid4().hex
        record.write_text(str(root), encoding="utf8")
        amount, count, failed = workfiles.scan()
        assert amount >= 400 and count == 1 and not failed
        assert workfiles.scan(True) == (amount, 1, 0)
        assert not orphan.exists() and (active / "input.bin").exists()
        assert video.read_bytes() == b"keep" and other.exists()
    assert not active.exists()
    print("Cleanup ownership and active jobs passed")
