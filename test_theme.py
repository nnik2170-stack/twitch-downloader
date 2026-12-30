"""Reproduce the 3.0.0 layout regression with a decoded HD frame."""

import os
import subprocess
import tempfile
import time
from pathlib import Path

os.environ["QT_QPA_PLATFORM"] = "offscreen"
os.environ["QT_FFMPEG_PROTOCOL_WHITELIST"] = "file"

with tempfile.TemporaryDirectory() as d:
    os.environ["APPDATA"] = d
    import desktop as ui

    path = Path(d) / "preview.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=purple:size=1920x1080:rate=12",
            "-t",
            "5",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            str(path),
        ],
        check=True,
    )
    app = ui.QApplication([])
    app.setStyle("Fusion")
    w = ui.Studio()
    w.check = lambda *_: None
    w.languages.setCurrentIndex(1)
    w.resize(1255, 1035)
    w.show()
    w.title.setText("Длинное название записи " * 6)
    w.author.setText("Twitch   •   02:39:03")
    w.line.duration = 5
    w.mark(1, 3)
    w.add_range()
    w.stack.setCurrentIndex(1)
    w.player.setSource(ui.QUrl.fromLocalFile(str(path)))
    w.player.play()
    deadline = time.monotonic() + 15
    while w.video.videoSink().videoSize().height() != 1080:
        app.processEvents()
        assert time.monotonic() < deadline, w.player.errorString()
        time.sleep(0.01)
    for width, height in [(1255, 1035), (1190, 850), (1040, 760)]:
        w.resize(width, height)
        for _ in range(5):
            app.processEvents()
        before = w.stack.height()
        scroll = w.tabs.widget(0).verticalScrollBar()
        initial = scroll.maximum()
        for _ in range(6):
            w.theme()
            for _ in range(5):
                app.processEvents()
            assert w.stack.height() == before, (before, w.stack.height())
            assert scroll.maximum() == initial
            assert w.stack.height() < height
            assert w.ranges == [[1, 3]]
        if height == 1035:
            assert initial == 0
        print(width, height, before, initial)
    w.player.stop()
    w.player.setSource(ui.QUrl())
    w.tray.hide()
    w.hide()
    w.close()
    app.processEvents()
