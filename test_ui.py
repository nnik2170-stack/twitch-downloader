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
    from unittest.mock import patch
    for dark in (True, False, True):
        app.dark = dark
        app.apply_theme()
        popup = root.tk.call("ttk::combobox::PopdownWindow", app.selector)
        for option in ("foreground", "background"):
            expected = root.tk.call(f"{popup}.f.l", "cget", "-" + option)
            key = "fieldbackground" if option == "background" else option
            for state in (("readonly",), ("readonly","focus")):
                assert str(app.style.lookup("Language.TCombobox", key, state)) == str(expected)
        assert str(root.tk.call(f"{popup}.f.l", "cget", "-background")) == ("#222231" if dark else "#ffffff")
    assert not app.update_btn.bind("<Control-ButtonPress-1>")
    with patch.object(app, "offer_update") as prompt:
        app.notify("v" + gui.ft.VERSION, False)
        assert not prompt.called
        app.notify("v9.0.0", False)
        prompt.assert_called_once()
        app.set_busy(True)
        app.notify("v9.0.0", False)
        assert app.pending_release == "v9.0.0" and prompt.call_count == 1
        app.set_busy(False)
    app.offer_update("v9.0.0")
    root.update_idletasks()
    dialog = root.grab_current()
    assert dialog and dialog.title() == lang.tr("Доступно обновление")
    dialog.destroy()
    root.destroy()
