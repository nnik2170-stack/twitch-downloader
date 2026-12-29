# Twitch Downloader 2.2.1

The desktop and Start menu shortcuts now open the Windows GUI directly. No PowerShell or terminal window appears. The installer places **Uninstall.exe** next to **TwitchDownloader.exe** and adds **Uninstall Twitch Downloader** to the Start menu.

## Install or update

1. Close Twitch Downloader and run **TwitchDownloader-2.2.1-Setup.exe** on Windows 10 or 11 x64. You can install over 2.2.0. Use the refreshed desktop shortcut.
2. Choose a language, paste a Twitch link and select a mode. For a VOD segment, enter a time range such as 01:20 to 01:45.
3. Choose a folder and click **Download MP4**, **Download segment** or **Start recording**. Use **Stop** to end a live recording.

English is the default. Russian, German, Simplified Chinese and Japanese are available. Recording from the beginning depends on stream availability. Only save content you have permission to download.

The installer is unsigned. Python is bundled. The first download requires internet access to fetch yt-dlp from its official GitHub release and, if missing, FFmpeg and FFprobe from gyan.dev. Downloaded tools are checked against the publishers' SHA-256 checksums. Progress appears in the application log.

## Uninstall

Close the app and open **Uninstall Twitch Downloader** from Start or run `%LOCALAPPDATA%\Programs\Twitch Downloader\Uninstall.exe`. Windows Settings also works. Saved videos, preferences, the shared tool cache and any previous Python installation are retained.

## Build

On Windows x64, install Python 3.13, PyInstaller and NSIS 3. Run `python test_ui.py`, then `python -m PyInstaller --windowed --onefile --name TwitchDownloader --icon app.ico --add-data "app.ico:." twitch_downloader_gui.py` and `makensis setup.nsi`.

by BuBLiK
