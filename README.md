# Twitch Downloader 3.0.3 for Windows

## In-app update hotfix

The app now exits after a verified update download without asking to stop a job. The installer waits for the previous process to exit before replacing the executable and restarting the app. A locked file can be retried without downloading the installer again.

**If an earlier 3.0 version is stuck on “Could not replace Twitch Downloader”, close the failed installer and exit the app from the tray.** If the app will not exit, wait for any active recordings or downloads to finish, then end only TwitchDownloader.exe in Task Manager. Run **TwitchDownloader-3.0.3-Setup.exe** once over your existing installation. No uninstall is required. Saved videos, preferences, queue and history are retained.

Preview Twitch videos, mark several highlights and export them as separate clips or a single MP4. The new interface includes **Download**, **Queue**, **History**, **Favorites** and **Settings**. English, Russian, German, Simplified Chinese and Japanese are available.

## Install or update

On Windows 10 or 11 x64, run **TwitchDownloader-3.0.3-Setup.exe**. If you have 2.4.0, choose **Check for updates → Update**. The first video lookup downloads missing media tools. The installer is unsigned.

## Make a highlight reel

1. Paste a public Twitch VOD link in **Download**. Wait for the title, thumbnail, available quality levels and chapters. Click **Play** to preview.
2. Click the timeline to seek or drag across it to mark a range. Use **−1f** and **+1f** for one-frame steps at the selected quality’s reported frame rate (30 fps fallback). **From** and **To** copy the playhead time. You can also enter HH:MM:SS.mmm.
3. Click **Add range** for each highlight. Double-click a row to review it. If the list is empty, the current time fields define the segment. Choosing a category replaces the selection with every matching chapter, when available.
4. Choose quality and format. Enable **Merge into one MP4** to keep both the individual files and a joined copy in list order. Select **Add to queue**. Jobs run in order with up to four ranges per job downloading in parallel.
5. Use **History** to open a result folder, copy a link or repeat a job. **Settings** controls the destination, parallelism and shared media download limit in MB/s. The limit excludes preview playback, metadata and tool downloads.

## Audio and chat

- Export audio as MP3, WAV or M4A. Size estimates depend on bitrate. Allow extra space for temporary media and merged files.
- Select **Chat · JSON** to export available messages with source and clip-relative timestamps. **Transparent chat · MOV** also creates a 640 × 1080 QuickTime Animation overlay with alpha at 10 fps. Put the MOV above the matching video in your editor. The text overlay uses a compact feed and can omit older lines in dense chats. It does not recreate Twitch badges or graphical emotes. Long overlays can use substantial disk space.
- Chat, chapter data and recording from the beginning depend on Twitch availability. Live recording starts when detected. Stop an active recording to finalize it.

## Automation

**Favorites** checks channels every two minutes while the app runs. Enable live recording and new archive downloads separately. The first successful scan establishes a baseline of up to 20 recent archives. Previously uploaded videos are skipped. Automatic live recordings run independently of the download queue.

Turn on clipboard suggestions, Windows notifications or close-to-tray in **Settings**. Exit through the tray menu when close-to-tray is enabled. Settings, queued jobs, history and favorites are stored locally under %APPDATA%\TwitchDownloader. Interrupted queued jobs restart from the beginning.

PC shutdown is opt-in for one queue only. It requires confirmation and has a 60-second cancellation window. Cancellation or an error disarms it. Save other work before enabling shutdown.

## Notes

Only save content you have permission to download. This app is independent of Twitch. Public Twitch services can change or restrict access. No Twitch account credentials are requested. Availability of public streams, chat and metadata can vary. The app uses PySide6 (Qt), yt-dlp and FFmpeg. Use **Settings → Check for updates** to check stable releases. The app verifies the size and SHA-256 digest of an installer before launching it.

Close the app and use **Uninstall Twitch Downloader** from Start to remove the program. Videos, user preferences and cached tools are retained.

by BuBLiK
