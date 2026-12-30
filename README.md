# Twitch Downloader 3.0.2 for Windows

## Merged export, temporary files and layout fix

**Settings → Clear temporary files** shows how much unused workspace data is available to remove. Refresh the size and confirm to clean up after an interrupted export. Only inactive workspaces tracked by version 3.0.2 or newer are eligible. Videos, preferences, history, media tools and active downloads are preserved.

Choose **Save only the merged video** to keep just **Merged.mp4**. This option automatically enables merging when two or more MP4 ranges are selected. Individual segments are processed in temporary storage and cleaned up after export. Existing videos are left untouched.

Switching between light and dark themes with a video loaded now keeps the preview, timeline and export controls in place. The range list uses extra vertical space. To update from an earlier 3.0 release, open **Settings → Check for updates → Update**.

Preview Twitch videos, mark several highlights and export them as separate clips or a single MP4. The new interface includes **Download**, **Queue**, **History**, **Favorites** and **Settings**. English, Russian, German, Simplified Chinese and Japanese are available.

## Install or update

On Windows 10 or 11 x64, run **TwitchDownloader-3.0.2-Setup.exe**. If you have 2.4.0, choose **Check for updates → Update**. The first video lookup downloads missing media tools. The installer is unsigned.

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
