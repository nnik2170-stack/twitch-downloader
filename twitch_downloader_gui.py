import updater
import features as ft
import languages as lang
from languages import tr
import os
import queue
import re
import shutil
import signal
import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import urlsplit

SETTINGS = Path(os.getenv("APPDATA") or Path.home()) / "TwitchDownloader" / "theme.txt"
MODES = ("VOD и клипы", "Фрагмент VOD", "Live с начала", "Live сейчас")
HINTS = ("Запись или клип целиком в MP4.",
         "Вставьте ссылку twitch.tv/videos/… и укажите время от начала записи.",
         "Запись с начала эфира, если Twitch позволяет вернуться назад.",
         "Запись с текущего момента до остановки или конца эфира.")


def seconds(value):
    parts = value.strip().split(":")
    if len(parts) not in (2, 3) or not all(re.fullmatch(r"[0-9]{1,6}", p) for p in parts):
        raise ValueError(tr("Введите время в формате ЧЧ:ММ:СС или ММ:СС."))
    if any(len(p) != 2 or int(p) >= 60 for p in parts[1:]):
        raise ValueError(tr("После двоеточия допустимы значения от 00 до 59."))
    result = 0
    for part in parts:
        result = result * 60 + int(part)
    return result


def stamp(t):
    return f"{t//3600:02}:{t//60%60:02}:{t%60:02}"


def interval(start, end):
    a, b = seconds(start), seconds(end)
    if a >= b:
        raise ValueError(tr("Конец должен быть позже начала."))
    return a, b


def check_url(value, mode):
    url = value.strip()
    if "://" not in url:
        url = "https://" + url
    u = urlsplit(url)
    host = u.hostname or ""
    if (u.scheme not in ("http", "https") or not u.path.strip("/")
            or not (host == "twitch.tv" or host.endswith(".twitch.tv"))
            or re.search(r"\s", url)):
        raise ValueError(tr("Вставьте одну ссылку Twitch."))
    if mode == 1 and (host == "clips.twitch.tv" or not re.fullmatch(r"/videos/[0-9]+/?", u.path)):
        raise ValueError(tr("Для фрагмента нужна ссылка вида") + "\nhttps://www.twitch.tv/videos/123456789")
    return url


DOWNLOADER = [sys.executable, "-m", "yt_dlp"]


def command(url, folder, mode, span=None):
    cmd = DOWNLOADER + [ "--encoding", "utf-8", "--newline",
           "--merge-output-format", "mp4", "--remux-video", "mp4", "--windows-filenames"]
    suffix = ""
    if mode == 1:
        a, b = map(stamp, span)
        cmd += ["--download-sections", f"*{a}-{b}", "--force-keyframes-at-cuts",
                "--downloader-args", "ffmpeg_o:-progress pipe:1 -nostats -stats_period 0.4 -loglevel error"]
        suffix = " " + (a + "_" + b).replace(":", "-")
    elif mode in (2, 3):
        cmd.append("--no-part")
        if mode == 2:
            cmd.append("--live-from-start")
    return cmd + ["-P", folder, "-o", "%(title).75s/%(title).75s [%(id)s]" + suffix + ".%(ext)s", "--", url]


class TwitchDownloaderGUI:
    def __init__(self, root):
        self.root = root
        root.title("Twitch Downloader " + ft.VERSION)
        self.style = ttk.Style(root)
        self.style.theme_use("clam")
        self.messages = queue.Queue()
        self.stop = threading.Event()
        self.busy = self.closing = False
        self.proc = None
        self.url = tk.StringVar()
        self.folder = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.mode = tk.IntVar()
        self.start = tk.StringVar(value="00:00:00")
        self.end = tk.StringVar(value="00:01:00")
        self.status = tk.StringVar(value=tr("Готов к работе"))
        try:
            self.dark = SETTINGS.read_text() != "light"
        except (OSError, UnicodeError):
            self.dark = True

        main = ttk.Frame(root, padding=(22, 16))
        main.pack(fill="both", expand=True)
        def row(parent=main):
            f = ttk.Frame(parent)
            f.pack(fill="x", pady=5)
            return f

        top = row()
        ttk.Label(top, text="Twitch Downloader", font=("Segoe UI", 19, "bold")).pack(side="left")
        self.toggle = ttk.Button(top, command=self.theme)
        self.toggle.pack(side="right")
        self.selector = ttk.Combobox(top, state="readonly", width=13, values=lang.NAMES,
                                     style="Language.TCombobox", exportselection=False)
        self.selector.current(lang.language)
        self.selector.pack(side="right", padx=12)
        self.selector.bind("<<ComboboxSelected>>", self.change_language)
        if os.name == "nt":
            root.iconbitmap(str(Path(__file__).with_name("app.ico")))
        ttk.Label(main, text="Ссылка Twitch", style="Bold.TLabel").pack(anchor="w", pady=(12, 0))
        self.inputs = []

        def field(var, caption, action):
            f = row()
            e = ttk.Entry(f, textvariable=var, font=("Segoe UI", 11), width=25)
            e.pack(side="left", fill="x", expand=True, padx=(0, 8))
            button = ttk.Button(f, text=caption, command=action, width=17)
            button.pack(side="right")
            self.inputs.extend([e, button])
            return e

        self.entry = field(self.url, "Вставить  Ctrl+V", self.paste)
        self.entry.bind("<Button-3>", self.menu)
        modes = row()
        for i, name in enumerate(MODES):
            b = ttk.Radiobutton(modes, text=name, value=i, variable=self.mode,
                                command=self.refresh, style="Tab.TRadiobutton")
            b.grid(row=0, column=i, sticky="ew", padx=(0 if not i else 5, 0))
            modes.columnconfigure(i, weight=1, uniform="mode")
            self.inputs.append(b)
        self.hint = ttk.Label(main, style="Hint.TLabel")
        self.hint.pack(anchor="w", pady=3)
        self.range_row = ttk.Frame(main)
        self.times = []
        for label, var in (("От", self.start), ("До", self.end)):
            ttk.Label(self.range_row, text=label).pack(side="left")
            e = ttk.Entry(self.range_row, textvariable=var, width=10, font=("Consolas", 11))
            e.pack(side="left", padx=(6, 16))
            self.inputs.append(e)
            self.times.append(e)
            var.trace_add("write", self.duration)
        self.length = ttk.Label(self.range_row, style="Hint.TLabel")
        self.length.pack(side="left")
        self.dest_label = ttk.Label(main, text="Папка сохранения", style="Bold.TLabel")
        self.dest_label.pack(anchor="w", pady=(10, 0))
        self.path_entry = field(self.folder, "Выбрать…", self.browse)
        buttons = row()
        self.go = ttk.Button(buttons, style="Primary.TButton", command=self.download)
        self.go.pack(side="left", fill="x", expand=True)
        self.cancel = ttk.Button(buttons, text="Остановить", command=self.abort, state="disabled", width=17)
        self.cancel.pack(side="left", padx=(8, 0))
        ttk.Button(buttons, text="Открыть папку", command=self.open_folder).pack(side="left", padx=(8,0))
        self.progress = ttk.Progressbar(main, maximum=100, mode="determinate")
        self.progress.pack(fill="x", pady=(5,2))
        self.metric = ttk.Label(main, style="Hint.TLabel", anchor="center")
        self.metric.pack(fill="x")
        info = row()
        ttk.Label(info, text="Журнал", style="Bold.TLabel").pack(side="left")
        ttk.Label(info, textvariable=self.status, style="Hint.TLabel").pack(side="right")
        bottom = ttk.Frame(main)
        bottom.pack(side="bottom", fill="x", pady=(8,0))
        self.checking = self.updating = False
        self.pending_release = None
        self.update_btn = ttk.Button(bottom, command=lambda: self.updates(True))
        self.update_btn.pack(side="left")
        ttk.Label(bottom, text="v" + ft.VERSION + "    by BuBLiK", font=("Segoe UI", 8), style="Hint.TLabel").pack(side="right")
        panel = ttk.Frame(main)
        panel.pack(fill="both", expand=True)
        self.log = tk.Text(panel, width=40, height=5, wrap="word", state="disabled",
                           font=("Consolas", 10), relief="flat", padx=12, pady=10)
        scrollbar = ttk.Scrollbar(panel, command=self.log.yview)
        scrollbar.pack(side="right", fill="y")
        self.log.configure(yscrollcommand=scrollbar.set)
        self.log.pack(fill="both", expand=True)
        self.localized = []
        def collect(parent):
            for child in parent.winfo_children():
                if isinstance(child, (ttk.Button, ttk.Label, ttk.Radiobutton)) and not child.cget("textvariable"):
                    key = str(child.cget("text"))
                    if key in lang.labels:
                        self.localized.append((child, key))
                collect(child)
        collect(main)
        self.change_language()
        self.refresh()
        root.update_idletasks()
        w, h = max(740, root.winfo_reqwidth()+12), root.winfo_reqheight()
        root.minsize(w, h)
        root.geometry(f"{w}x{max(580,h+65)}")
        root.bind_class("TwitchPaste", "<Control-KeyPress>", self.shortcut)
        def register(widget):
            widget.bindtags(("TwitchPaste",) + widget.bindtags())
            for child in widget.winfo_children():
                register(child)
        register(root)
        self.entry.focus_set()
        root.protocol("WM_DELETE_WINDOW", self.close)
        root.after(70, self.poll)
        root.after(900, self.updates)
        root.after(6000, updater.cleanup)

    def change_language(self, event=None):
        status = next((k for k,v in lang.labels.items() if v[lang.language] == self.status.get()), None)
        if event is not None:
            try:
                lang.select(self.selector.current())
            except OSError:
                self.write(tr("Не удалось сохранить настройки."))
        for widget, key in self.localized:
            widget.configure(text=tr(key))
        if status:
            self.status.set(tr(status))
        self.update_btn.configure(text=tr("Проверка…" if self.checking else "Проверить обновления"))
        self.apply_theme()
        self.refresh()

    def theme(self):
        self.dark = not self.dark
        self.apply_theme()
        try:
            SETTINGS.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS.write_text("dark" if self.dark else "light")
        except OSError:
            self.write(tr("Не удалось сохранить настройки."))

    def apply_theme(self):
        bg, field, btn, fg, muted, hover = (
            ("#15151f", "#222231", "#303043", "#f7f6ff", "#c1bdd3", "#413e56")
            if self.dark else
            ("#f5f5fb", "#ffffff", "#e7e6f2", "#1a1927", "#55526a", "#dad7ed"))
        purple = "#7040db"
        s = self.style
        self.root.configure(bg=bg)
        s.configure(".", background=bg, foreground=fg, font=("Segoe UI", 10),
                    bordercolor=btn, lightcolor=btn, darkcolor=btn, troughcolor=bg,
                    selectbackground=purple, selectforeground="white")
        combo = "Language.TCombobox"
        s.configure(combo, padding=(8, 6), fieldbackground=field, foreground=fg,
                    background=btn, arrowcolor=fg, bordercolor=btn,
                    lightcolor=btn, darkcolor=btn, selectbackground=field,
                    selectforeground=fg)
        s.map(combo, fieldbackground=[("disabled", btn), ("readonly", field)],
              foreground=[("disabled", muted), ("readonly", fg)],
              background=[("disabled", btn), ("active", hover), ("readonly", btn)],
              arrowcolor=[("disabled", muted), ("!disabled", fg)],
              selectbackground=[("disabled", btn), ("readonly", field)],
              selectforeground=[("disabled", muted), ("readonly", fg)],
              bordercolor=[("focus", "#996aff"), ("!focus", btn)])
        # Tk renders the popup with a separate classic Listbox.
        popup = self.selector.tk.call("ttk::combobox::PopdownWindow", self.selector)
        self.selector.tk.call(f"{popup}.f.l", "configure", "-background", field,
                              "-foreground", fg, "-selectbackground", purple,
                              "-selectforeground", "white", "-highlightthickness", 0)
        s.configure("Horizontal.TProgressbar", background=purple, lightcolor=purple, darkcolor=purple, troughcolor=field, bordercolor=field, thickness=10)
        s.configure("Hint.TLabel", foreground=muted)
        s.configure("Bold.TLabel", font=("Segoe UI", 10, "bold"))
        s.configure("TEntry", padding=8, fieldbackground=field, insertcolor=fg)
        s.map("TEntry", fieldbackground=[("disabled", btn)], foreground=[("disabled", muted)],
              bordercolor=[("focus", "#996aff")])
        s.layout("Tab.TRadiobutton", s.layout("TButton"))
        for key in ("TButton", "Tab.TRadiobutton", "Primary.TButton"):
            primary = key.startswith("Primary")
            s.configure(key, background=purple if primary else btn, padding=(8, 9),
                        foreground="white" if primary else fg, anchor="center",
                        relief="flat", borderwidth=0, focusthickness=1)
            s.map(key, background=[("selected", purple), ("disabled", btn),
                                   ("active", "#8051ec" if primary else hover)],
                  foreground=[("selected", "white"), ("disabled", muted)])
        self.log.configure(bg=field, fg=fg, selectbackground=purple, selectforeground="white")
        self.toggle.configure(text=tr("Светлая тема") if self.dark else tr("Тёмная тема"))

    def refresh(self):
        i = self.mode.get()
        self.hint.configure(text=tr(HINTS[i]))
        if i == 1:
            self.range_row.pack(before=self.dest_label, fill="x", pady=6)
            self.duration()
        else:
            self.range_row.pack_forget()
        self.go.configure(text=(tr("Скачать MP4"), tr("Скачать фрагмент"), tr("Начать запись"), tr("Начать запись"))[i])

    def duration(self, *_):
        try:
            a, b = interval(self.start.get(), self.end.get())
            text = tr("Длительность") + "  " + stamp(b-a)
        except ValueError:
            text = tr("Проверьте время • ЧЧ:ММ:СС")
        self.length.configure(text=text)

    def shortcut(self, event):
        if event.keysym.lower() in ("v", "cyrillic_em") or (sys.platform == "win32" and event.keycode == 86):
            return self.paste(event.widget)

    def paste(self, target=None):
        if self.busy:
            return "break"
        try:
            value = self.root.clipboard_get().strip()
        except tk.TclError:
            value = ""
        if value:
            if target in [self.path_entry, *self.times] and "twitch.tv/" not in value.lower():
                target.event_generate("<<Paste>>")
                return "break"
            self.url.set(value)
            self.entry.focus_set()
            self.entry.selection_clear()
            self.entry.icursor("end")
            self.entry.xview_moveto(0)
        return "break"

    def menu(self, event):
        if self.busy:
            return
        menu = tk.Menu(self.root, tearoff=False)
        menu.add_command(label=tr("Вырезать"), command=lambda: self.entry.event_generate("<<Cut>>"))
        menu.add_command(label=tr("Копировать"), command=lambda: self.entry.event_generate("<<Copy>>"))
        menu.add_command(label=tr("Вставить"), command=self.paste)
        menu.add_command(label=tr("Очистить"), command=lambda: self.url.set(""))
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            menu.destroy()

    def browse(self):
        path = filedialog.askdirectory(initialdir=self.folder.get())
        if path:
            self.folder.set(path)

    def write(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        if int(self.log.index("end").split(".")[0]) > 2000:
            self.log.delete("1.0", "501.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def open_folder(self):
        try:
            path = self.folder.get().strip()
            if not path:
                raise ValueError(tr("Выберите папку сохранения."))
            folder = Path(path).resolve()
            folder.mkdir(parents=True, exist_ok=True)
            if not folder.is_dir():
                raise NotADirectoryError(str(folder))
            os.startfile(str(folder), "explore")
        except (OSError, ValueError) as exc:
            messagebox.showerror(tr("Не удалось открыть папку."), str(exc))

    def updates(self, manual=False):
        if self.checking or self.closing or self.updating:
            return
        self.checking = True
        self.update_btn.configure(text=tr("Проверка…"), state="disabled")
        def check():
            try:
                tag = ft.latest_version()
            except Exception:
                tag = None
            self.messages.put(("release", (tag, manual)))
        threading.Thread(target=check, daemon=True).start()

    def notify(self, tag, manual):
        self.checking = False
        title = tr("Проверить обновления")
        self.update_btn.configure(text=title, state="disabled" if self.busy else "normal")
        current = ft.VERSION
        if not tag:
            if manual:
                messagebox.showwarning(title, tr("Не удалось проверить GitHub. Повторите позже."))
        elif ft.version_tuple(tag) > ft.version_tuple(current):
            if self.busy:
                self.pending_release = tag
            else:
                self.offer_update(tag)
        elif manual:
            messagebox.showinfo(title, tr("Новых версий нет.") + f"  ({current})")

    def offer_update(self, tag):
        if self.closing or self.busy:
            return
        window = tk.Toplevel(self.root)
        window.title(tr("Доступно обновление"))
        window.transient(self.root)
        window.resizable(False, False)
        panel = ttk.Frame(window, padding=22)
        panel.pack(fill="both", expand=True)
        ttk.Label(panel, text=tr("Доступно обновление"), font=("Segoe UI", 15, "bold")).pack(anchor="w")
        ttk.Label(panel, text=f"Twitch Downloader   {ft.VERSION}  →  {tag}", style="Bold.TLabel").pack(anchor="w", pady=10)
        ttk.Label(panel, wraplength=410, text=tr("Программа скачает обновление, установит его и перезапустится.")).pack(anchor="w")
        buttons = ttk.Frame(panel)
        buttons.pack(fill="x", pady=(18,0))
        def accept():
            window.destroy()
            self.start_update(tag)
        ttk.Button(buttons, text=tr("Обновить"), style="Primary.TButton", command=accept).pack(side="right")
        ttk.Button(buttons, text=tr("Позже"), command=window.destroy).pack(side="right", padx=10)
        window.bind("<Escape>", lambda event: window.destroy())
        window.update_idletasks()
        x = self.root.winfo_rootx() + (self.root.winfo_width()-window.winfo_reqwidth())//2
        y = self.root.winfo_rooty() + (self.root.winfo_height()-window.winfo_reqheight())//2
        window.geometry(f"+{max(0,x)}+{max(0,y)}")
        window.grab_set()
        window.focus_set()

    def start_update(self, tag):
        if self.busy or self.closing:
            return
        self.stop.clear()
        self.updating = True
        self.set_busy(True)
        self.status.set(tr("Загрузка обновления…"))
        self.write(self.status.get() + " " + tag)
        self.metric.configure(text="0%")
        self.progress.configure(value=0, mode="determinate")
        def fetch():
            try:
                path = updater.fetch_installer(tag, lambda n: self.messages.put(("update_progress", n)), self.stop.is_set)
                self.messages.put(("installer", path))
            except updater.InvalidPackage:
                self.messages.put(("update_error", tr("Установщик не прошёл проверку. Установка отменена.")))
            except Exception:
                self.messages.put(("update_error", tr("Не удалось обновить программу. Повторите позже.")))
        threading.Thread(target=fetch, daemon=True).start()

    def meters(self, data):
        percent, rate, mbps, left, finishing = data
        self.progress["value"] = percent
        speed = f"{rate:.2f}×" if rate else "…"
        if mbps >= 0.005:
            speed += f"  (≈ {mbps:.2f} MB/s)"
        eta = "≈ " + stamp(left) if left is not None else "…"
        self.metric.configure(text=f"{percent:.1f}%     •     " + tr("Скорость") + "  " + speed + "     •     " + tr("Осталось") + "  " + eta)
        if finishing:
            self.status.set(tr("Сохранение MP4…"))

    def download(self):
        if self.busy:
            return
        mode = self.mode.get()
        try:
            url = check_url(self.url.get(), mode)
            span = interval(self.start.get(), self.end.get()) if mode == 1 else None
            folder = self.folder.get().strip()
            if not folder:
                raise ValueError(tr("Выберите папку сохранения."))
            os.makedirs(folder, exist_ok=True)
        except (ValueError, OSError) as exc:
            messagebox.showerror(tr("Проверка параметров"), str(exc))
            return
        self.progress["value"] = 0
        self.metric.configure(text="")
        self.progress.configure(mode="indeterminate")
        self.progress.start(18)
        self.stop.clear()
        self.set_busy(True)
        self.status.set(tr("Скачивание…"))
        self.write(tr(MODES[mode]) + ("   " + " — ".join(map(stamp, span)) if span else "") + "   →   " + folder)
        threading.Thread(target=self.worker, args=(command(url, folder, mode, span), span), daemon=True).start()

    def set_busy(self, busy):
        self.busy = busy
        self.update_btn.configure(state="disabled" if busy or self.checking else "normal")
        self.selector.configure(state="disabled" if busy else "readonly")
        for widget in self.inputs + [self.go]:
            widget.configure(state="disabled" if busy else "normal")
        self.cancel.configure(state="normal" if busy else "disabled")

    def worker(self, cmd, span=None):
        result = tr("Ошибка скачивания")
        try:
            prefix = DOWNLOADER
            if os.name == "nt":
                from dependencies import prepare
                try:
                    prefix = prepare(lambda msg: self.messages.put((False, msg)), self.stop.is_set)
                except InterruptedError:
                    return
                except Exception as exc:
                    raise RuntimeError(tr("Ошибка подготовки. Проверьте соединение и повторите попытку.") + f"\n{exc}") from exc
                if self.stop.is_set():
                    return
                cmd = prefix + cmd[len(DOWNLOADER):]
            segment = None
            if span:
                self.messages.put(("status", tr("Проверка длительности VOD…")))
                probe = prefix + ["--encoding", "utf-8", "--socket-timeout", "12", "--retries", "1",
                                  "--skip-download", "--no-playlist", "--print", "TD_LENGTH=%(duration)s", "--", cmd[-1]]
                with subprocess.Popen(probe, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                      encoding="utf-8", errors="replace", start_new_session=os.name != "nt",
                                      creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as p:
                    self.proc = p
                    if self.stop.is_set():
                        self.terminate(p)
                    try:
                        output = p.communicate(timeout=50)[0]
                    except subprocess.TimeoutExpired:
                        self.terminate(p)
                        output = ""
                    self.proc = None
                    if self.stop.is_set():
                        return
                    ft.validate_vod(span, output, p.returncode)
                segment = ft.Segment(span[1]-span[0])
                self.messages.put(("status", tr("Скачивание…")))
                self.messages.put(("meter", (0,0,0,None,False)))
            with subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  encoding="utf-8", errors="replace", start_new_session=os.name != "nt",
                                  creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as p:
                self.proc = p
                if self.stop.is_set():
                    self.terminate(p)
                for line in p.stdout:
                    if segment:
                        data = segment.feed(line)
                        if data is not False:
                            if data:
                                self.messages.put(("meter", data))
                            continue
                    self.messages.put((False, line.rstrip()))
                if p.wait() == 0:
                    result = tr("Готово")
        except ValueError as exc:
            self.messages.put(("error", str(exc)))
        except Exception as exc:
            self.messages.put((False, str(exc)))
        finally:
            self.proc = None
            self.messages.put((True, result))

    def poll(self):
        for _ in range(100):
            try:
                done, text = self.messages.get_nowait()
            except queue.Empty:
                break
            if done == "update_progress":
                if not self.stop.is_set():
                    self.progress["value"] = text
                    self.metric.configure(text=f"{text:.0f}%")
                    if text >= 100:
                        self.status.set(tr("Проверка обновления…"))
                continue
            if done in ("installer", "update_error"):
                if self.closing:
                    self.root.destroy()
                    return
                if self.stop.is_set():
                    text = tr("Остановлено")
                elif done == "installer":
                    try:
                        self.status.set(tr("Установка обновления…"))
                        self.root.update_idletasks()
                        updater.install(text)
                    except OSError:
                        text = tr("Не удалось обновить программу. Повторите позже.")
                    else:
                        self.root.destroy()
                        return
                self.updating = False
                self.set_busy(False)
                self.metric.configure(text="")
                self.progress["value"] = 0
                self.status.set(tr("Готов к работе"))
                self.write(text)
                if not self.stop.is_set():
                    messagebox.showerror("Twitch Downloader", text)
                continue
            if done == "release":
                self.notify(*text)
                continue
            if done == "error" and not self.stop.is_set():
                messagebox.showerror(tr("Проверка параметров"), text)
                self.write(text)
                continue
            if done == "status":
                self.status.set(text)
                continue
            if done == "meter":
                if str(self.progress["mode"]) == "indeterminate":
                    self.progress.stop()
                    self.progress.configure(mode="determinate")
                self.meters(text)
                continue
            if done is True:
                self.progress.stop()
                complete = text == tr("Готово") and not self.stop.is_set()
                self.progress.configure(mode="determinate", value=100 if complete else 0)
                self.metric.configure(text="100%" if complete else "")
                if self.closing:
                    self.root.destroy()
                    return
                if self.stop.is_set():
                    text = tr("Остановлено")
                self.status.set(text)
                self.set_busy(False)
                if self.pending_release:
                    tag, self.pending_release = self.pending_release, None
                    self.offer_update(tag)
            self.write(text)
        self.root.after(70, self.poll)

    def terminate(self, proc):
        if proc.poll() is not None:
            return
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                               capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW, check=True)
            else:
                os.killpg(proc.pid, signal.SIGTERM)
        except (OSError, subprocess.CalledProcessError):
            if proc.poll() is None:
                proc.terminate()

    def abort(self):
        self.cancel.configure(state="disabled")
        self.status.set(tr("Остановка…"))
        self.stop.set()
        proc = self.proc
        if proc:
            threading.Thread(target=self.terminate, args=(proc,), daemon=True).start()

    def close(self):
        if self.busy:
            self.closing = True
            self.abort()
        else:
            self.root.destroy()


if __name__ == "__main__":
    window = tk.Tk()
    TwitchDownloaderGUI(window)
    window.mainloop()
