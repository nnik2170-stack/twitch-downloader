import os
import tempfile
from unittest.mock import patch
import time

os.environ["QT_QPA_PLATFORM"] = "offscreen"

with tempfile.TemporaryDirectory() as d:
    os.environ["APPDATA"] = d
    import desktop as ui

    app = ui.QApplication([])
    app.setStyle("Fusion")
    w = ui.Studio()
    w.show()
    app.processEvents()
    assert (
        w.tabs.count() == 5 and not w.shutdown.isChecked() and not w.detect.isChecked()
    )
    with patch.object(ui.workfiles,"scan",return_value=(2048,1,0)) as scan:
        w.tabs.setCurrentIndex(4)
        for _ in range(60):
            app.processEvents()
            if not w.temp_running:break
            time.sleep(.01)
        assert w.temp_clear.isEnabled() and "2,048" in w.temp_size.text(),w.activity.text()
        scan.assert_called_once_with(False)
        w.tabs.setCurrentIndex(0)
    for i, name in enumerate(ui.lang.NAMES):
        w.languages.setCurrentIndex(i)
        w.theme()
        w.theme()
        app.processEvents()
        assert w.tabs.tabText(0) == ui.tr("Загрузка")
        assert w.form.count() == 6
        if i:
            assert ui.lang.FILE.read_text(encoding="utf-8") == name
    assert ui.parse("1:02:03.250") == 3723.25
    for invalid in ["00:80", "nonsense", "1:02:09.1234"]:
        try:
            ui.parse(invalid)
        except ValueError:
            pass
        else:
            raise AssertionError(invalid)
    w.link.setText("https://www.twitch.tv/videos/123")
    w.timer.stop()
    w.info = {"choices": {"720p60": {"fps": 60}}, "title": "Demo"}
    w.line.duration = 400
    w.line.chapters = [(0, 30, "A"), (30, 90, "B"), (90, 400, "A")]
    w.populate()
    w.choose_chapter(1)
    assert w.ranges == [[0, 30], [90, 400]]
    w.mark(30, 35.5)
    w.add_range()
    assert w.ranges[-1] == [30, 35.5]
    w.line.pos = 1
    with patch.object(w, "seek") as seek:
        w.step(1)
        seek.assert_called_once_with(61 / 60)
    with patch.object(w, "pump"):
        assert w.only_merged.isEnabled()
        w.only_merged.setChecked(True)
        assert w.merge.isChecked()
        w.enqueue()
        assert w.jobs[0]["only_merged"]
        w.merge.setChecked(False)
        assert not w.only_merged.isChecked()
        w.form.setCurrentIndex(1)
        assert not w.only_merged.isEnabled()
        w.form.setCurrentIndex(0)
        assert len(w.jobs) == 1
        w.favorites["tester"] = {"live": True, "vod": True}
        w.found("tester", (None, None, [dict(id="100", title="Existing")]))
        assert len(w.jobs) == 1
        for _ in range(2):
            w.found(
                "tester",
                (None, dict(id="101", title="Live"), [dict(id="102", title="New")]),
            )
        assert len(w.jobs) == 3 and len(ui.read()["queue"]) == 3
    w.jobs.clear()
    w.favorites.clear()
    w.languages.setCurrentIndex(0)
    w.save()
    with (
        patch.object(ui.media, "run", return_value=d),
        patch.object(w, "monitor"),
        patch.object(w, "check"),
    ):
        w.enqueue()
        for i in range(50):
            app.processEvents()
            if w.history:
                break
            time.sleep(0.01)
        assert w.history[0]["status"] == 2 and not w.jobs
    w.tray.hide()
    w.hide()
    print("Desktop tests passed")
