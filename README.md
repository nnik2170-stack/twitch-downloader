# Twitch Downloader 2.2.0

Download Twitch videos, clips and selected time ranges, or record a live stream. The new Windows installer adds desktop and Start menu shortcuts. The app starts in English and remembers your choice of English, Russian, German, Simplified Chinese or Japanese.

## Quick start

1. Download **TwitchDownloader-2.2.0-Setup.exe** and run it on Windows 10 or 11 (x64).
2. Open **Twitch Downloader**. Keep the first-launch window open while it downloads missing dependencies. Internet access is required.
3. Choose a language at the top, paste a Twitch link and select a mode. For a VOD segment, enter start and end times such as 01:20 and 01:45.
4. Choose an output folder and click **Download MP4**, **Download segment** or **Start recording**. Use **Stop** to end a live recording.

Recording from the beginning depends on stream availability. Only save content you have permission to download.

## Installation details

The installer is unsigned. The launcher checks for Python 3.10+ with Tk and installs Python 3.14.6 from python.org for the current user if needed. It verifies the installer signature, installs yt-dlp from PyPI into an isolated environment and checks for FFmpeg and FFprobe. Missing media tools are downloaded from gyan.dev and verified with SHA-256. No system PATH change is needed.

Uninstall via Windows Settings. Downloaded media, Python, user preferences and the dependency cache under %LOCALAPPDATA%\TwitchDownloader are retained.

## Build

Run `makensis setup.nsi` with NSIS 3.11. Run `python test_ui.py` with Tk and a display to test all five languages.

by BuBLiK
