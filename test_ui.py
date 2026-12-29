import tempfile
from pathlib import Path
import languages as lang
import twitch_downloader_gui as gui

with tempfile.TemporaryDirectory() as d:
    lang.FILE = Path(d)/"language.txt"
    gui.SETTINGS = Path(d)/"theme.txt"
    lang.language = 0
    root = gui.tk.Tk()
    app = gui.TwitchDownloaderGUI(root)
    root.update()
    assert app.status.get() == 'Ready'
    assert len(app.localized)>=12, app.localized
    for i, name in enumerate(lang.NAMES):
        app.selector.current(i)
        app.change_language(True)
        assert lang.FILE.read_text(encoding="utf-8")==name
        for mode in range(4):
            app.mode.set(mode)
            app.refresh()
            root.update()
            assert app.hint.cget('text')==lang.tr(gui.HINTS[mode])
            for w,key in app.localized:
                assert str(w.cget('text')) == lang.tr(key)
        try: gui.interval("01:00","00:01")
        except ValueError as exc: assert str(exc)==lang.tr("Конец должен быть позже начала.")
        else: raise AssertionError
        print(name,app.status.get(),app.go.cget('text'))
    root.destroy()
