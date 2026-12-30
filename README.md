# Twitch Downloader 2.4.0 for Windows

Download Twitch videos, clips and selected time ranges, or record a live stream. The app supports English, Russian, German, Simplified Chinese and Japanese.

## One-click updates

If you use 2.3.1 or earlier, download **TwitchDownloader-2.4.0-Setup.exe** and install it once. Starting with 2.4.0, choose **Update** when a newer stable release is available. The app downloads the installer, verifies its size and SHA-256 against GitHub release metadata, installs it and restarts automatically. Choose **Later** to keep using your current version.

## Features

- Read the selected language and the full dropdown clearly in dark and light mode.
- Track VOD segment progress, processing speed and estimated time remaining. The MB/s estimate measures output throughput.
- Catch invalid times, reversed ranges and requests beyond the end of a VOD before downloading.
- Open the destination folder directly from the app.
- Check for new stable releases automatically at startup or with **Check for updates**. Updates wait until your current download or recording finishes.

## Quick start

1. Close Twitch Downloader and run **TwitchDownloader-2.4.0-Setup.exe** on Windows 10 or 11 x64. You can install over a previous version.
2. Paste a Twitch link and select a mode. For **VOD segment**, enter the start and end as HH:MM:SS or MM:SS.
3. Choose a folder and click **Download MP4**, **Download segment** or **Start recording**. Use **Stop** to end a live recording.
4. Click **Open folder** to find your files. Each video is saved in a subfolder named after the stream.

Recording from the beginning depends on stream availability. Only save content you have permission to download.

## Installation details

The installer is unsigned. Python is bundled. The first download requires internet access to fetch yt-dlp from its official GitHub release and, if missing, FFmpeg and FFprobe from gyan.dev. Downloaded tools are checked against the publishers' SHA-256 checksums.

To uninstall, close the app and run **Uninstall Twitch Downloader** from Start or open **Uninstall.exe** next to **TwitchDownloader.exe**. Saved videos, preferences and the dependency cache are retained.

by BuBLiK
