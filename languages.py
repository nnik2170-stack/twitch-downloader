from pathlib import Path
import os

NAMES = ("English", "Русский", "Deutsch", "简体中文", "日本語")
FILE = Path(os.getenv("APPDATA") or Path.home()) / "TwitchDownloader" / "language.txt"
try:
    language = NAMES.index(FILE.read_text(encoding="utf-8").strip())
except (ValueError, OSError):
    language = 0


def select(index):
    global language
    language = index
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(NAMES[index], encoding="utf-8")


def tr(key):
    return labels[key][language]


labels = {}
for row in """VOD & clips|VOD и клипы|VOD & Clips|录像和剪辑|アーカイブ・クリップ
VOD segment|Фрагмент VOD|VOD-Ausschnitt|录像片段|区間指定
Live from start|Live с начала|Live ab Beginn|从头录制|最初から録画
Live now|Live сейчас|Live ab jetzt|从现在录制|今から録画
Save a full video or clip as MP4.|Запись или клип целиком в MP4.|Ganzes Video oder Clip als MP4 speichern.|将完整录像或剪辑保存为 MP4。|動画やクリップ全体を MP4 で保存します。
Paste a VOD link and enter start and end times.|Вставьте ссылку twitch.tv/videos/… и укажите время от начала записи.|VOD-Link einfügen und Start- und Endzeit angeben.|粘贴录像链接并输入起止时间。|アーカイブのリンクと開始・終了時刻を入力してください。
Record from the start if Twitch allows rewinding.|Запись с начала эфира, если Twitch позволяет вернуться назад.|Ab Beginn aufnehmen, wenn Twitch das Zurückspulen erlaubt.|如果 Twitch 允许回放，则从头录制。|巻き戻しが可能な場合は配信の最初から録画します。
Record from now until you stop or the stream ends.|Запись с текущего момента до остановки или конца эфира.|Ab jetzt bis zum Stopp oder Streamende aufnehmen.|从现在录制到手动停止或直播结束。|停止するか配信が終了するまで録画します。
Use HH:MM:SS or MM:SS.|Введите время в формате ЧЧ:ММ:СС или ММ:СС.|Zeit als HH:MM:SS oder MM:SS eingeben.|请使用 HH:MM:SS 或 MM:SS 格式。|HH:MM:SS または MM:SS で入力してください。
Values after a colon must be between 00 and 59.|После двоеточия допустимы значения от 00 до 59.|Nach einem Doppelpunkt sind nur 00 bis 59 erlaubt.|冒号后的数值应为 00 到 59。|コロンの後は 00～59 で入力してください。
End time must be after start time.|Конец должен быть позже начала.|Das Ende muss nach dem Start liegen.|结束时间必须晚于开始时间。|終了時刻は開始時刻より後にしてください。
Paste one Twitch link.|Вставьте одну ссылку Twitch.|Einen Twitch-Link einfügen.|请粘贴一个 Twitch 链接。|Twitch リンクを 1 件入力してください。
Use a VOD link like|Для фрагмента нужна ссылка вида|VOD-Link im folgenden Format verwenden|请使用以下格式的录像链接|次の形式のリンクを使用してください
Ready|Готов к работе|Bereit|就绪|準備完了
Twitch link|Ссылка Twitch|Twitch-Link|Twitch 链接|Twitch リンク
Paste  Ctrl+V|Вставить  Ctrl+V|Einfügen  Ctrl+V|粘贴  Ctrl+V|貼り付け  Ctrl+V
From|От|Von|从|開始
To|До|Bis|至|終了
Save to|Папка сохранения|Speicherort|保存位置|保存先
Browse…|Выбрать…|Auswählen…|浏览…|参照…
Stop|Остановить|Stopp|停止|停止
Log|Журнал|Protokoll|日志|ログ
Could not save your settings.|Не удалось сохранить настройки.|Einstellungen konnten nicht gespeichert werden.|无法保存设置。|設定を保存できませんでした。
Light mode|Светлая тема|Helles Design|浅色模式|ライトモード
Dark mode|Тёмная тема|Dunkles Design|深色模式|ダークモード
Download MP4|Скачать MP4|MP4 laden|下载 MP4|MP4 を保存
Download segment|Скачать фрагмент|Ausschnitt laden|下载片段|指定区間を保存
Start recording|Начать запись|Aufnahme starten|开始录制|録画開始
Duration|Длительность|Dauer|时长|長さ
Check time • HH:MM:SS|Проверьте время • ЧЧ:ММ:СС|Zeit prüfen • HH:MM:SS|检查时间 • HH:MM:SS|時刻を確認 • HH:MM:SS
Cut|Вырезать|Ausschneiden|剪切|切り取り
Copy|Копировать|Kopieren|复制|コピー
Paste|Вставить|Einfügen|粘贴|貼り付け
Clear|Очистить|Leeren|清空|クリア
Choose a destination folder.|Выберите папку сохранения.|Zielordner auswählen.|请选择保存文件夹。|保存先を選択してください。
Check settings|Проверка параметров|Einstellungen prüfen|检查设置|設定の確認
Downloading…|Скачивание…|Download läuft…|正在下载…|ダウンロード中…
Download failed|Ошибка скачивания|Download fehlgeschlagen|下载失败|ダウンロード失敗
Done|Готово|Fertig|完成|完了
Stopped|Остановлено|Gestoppt|已停止|停止しました
Stopping…|Остановка…|Wird gestoppt…|正在停止…|停止中…
Setup failed. Check your connection and try again.|Ошибка подготовки. Проверьте соединение и повторите попытку.|Einrichtung fehlgeschlagen. Verbindung prüfen und erneut versuchen.|初始化失败。请检查网络后重试。|準備に失敗しました。接続を確認して再試行してください。
Downloading FFmpeg and FFprobe|Загрузка FFmpeg и FFprobe|FFmpeg und FFprobe werden geladen|正在下载 FFmpeg 和 FFprobe|FFmpeg と FFprobe をダウンロード中
Preparing Python…|Подготовка Python…|Python wird vorbereitet…|正在准备 Python…|Python を準備中…
Installing yt-dlp…|Установка yt-dlp…|yt-dlp wird installiert…|正在安装 yt-dlp…|yt-dlp をインストール中…""".splitlines():
    values = row.split("|")
    assert len(values) == 5
    labels[values[1]] = values

for row in """Open folder|Открыть папку|Ordner öffnen|打开文件夹|フォルダーを開く
Check for updates|Проверить обновления|Nach Updates suchen|检查更新|更新を確認
Checking…|Проверка…|Suche läuft…|正在检查…|確認中…
Update available|Доступно обновление|Update verfügbar|有可用更新|更新があります
No newer release found.|Новых версий нет.|Keine neuere Version verfügbar.|没有新版本。|新しいバージョンはありません。
Could not check GitHub. Try again later.|Не удалось проверить GitHub. Повторите позже.|GitHub ist nicht erreichbar. Bitte später erneut versuchen.|无法检查 GitHub，请稍后重试。|GitHub に接続できません。後でもう一度お試しください。
Checking VOD length…|Проверка длительности VOD…|VOD-Länge wird geprüft…|正在检查录像时长…|動画の長さを確認中…
Could not verify VOD length. Check the link and access.|Не удалось определить длительность VOD. Проверьте ссылку и доступ к записи.|VOD-Länge unbekannt. Link und Zugriff prüfen.|无法获取录像时长，请检查链接和访问权限。|動画の長さを取得できません。リンクと閲覧権限を確認してください。
The selected range exceeds the VOD length of {0}.|Выбранный интервал выходит за пределы VOD. Длительность записи — {0}.|Der Zeitraum überschreitet die VOD-Länge von {0}.|所选时间范围超出录像时长 {0}。|指定範囲が動画の長さ（{0}）を超えています。
Speed|Скорость|Tempo|速度|速度
Time left|Осталось|Restzeit|剩余时间|残り時間
Finalizing MP4…|Сохранение MP4…|MP4 wird gespeichert…|正在保存 MP4…|MP4 を保存中…
Could not open folder.|Не удалось открыть папку.|Ordner konnte nicht geöffnet werden.|无法打开文件夹。|フォルダーを開けません。""".splitlines():
    values = row.split("|")
    assert len(values) == 5
    labels[values[1]] = values

for row in """Update|Обновить|Aktualisieren|更新|更新する
Later|Позже|Später|稍后|後で
The app will download the update, install it and restart.|Программа скачает обновление, установит его и перезапустится.|Die App lädt das Update herunter, installiert es und startet neu.|应用将下载并安装更新，然后重新启动。|更新をダウンロードしてインストールし、アプリを再起動します。
Downloading update…|Загрузка обновления…|Update wird heruntergeladen…|正在下载更新…|更新をダウンロード中…
Verifying update…|Проверка обновления…|Update wird geprüft…|正在验证更新…|更新を検証中…
Installing update…|Установка обновления…|Update wird installiert…|正在安装更新…|更新をインストール中…
Update failed. Try again later.|Не удалось обновить программу. Повторите позже.|Update fehlgeschlagen. Bitte später erneut versuchen.|更新失败，请稍后重试。|更新できませんでした。後でもう一度お試しください。
The installer failed verification. Installation cancelled.|Установщик не прошёл проверку. Установка отменена.|Prüfung fehlgeschlagen. Installation abgebrochen.|安装程序验证失败，已取消安装。|インストーラーの検証に失敗したため、インストールを中止しました。""".splitlines():
    values = row.split("|")
    assert len(values) == 5
    labels[values[1]] = values

for row in """Download|Загрузка|Download|下载|ダウンロード
Queue|Очередь|Warteschlange|队列|キュー
History|История|Verlauf|历史|履歴
Favorites|Избранное|Favoriten|收藏|お気に入り
Settings|Настройки|Einstellungen|设置|設定
Load|Загрузить данные|Laden|读取|読み込む
Preview|Предпросмотр|Vorschau|预览|プレビュー
Quality|Качество|Qualität|画质|画質
Best|Лучшее|Beste|最佳|最高
Format|Формат|Format|格式|形式
Category|Категория|Kategorie|分类|カテゴリー
All chapters|Все главы|Alle Kapitel|全部章节|全チャプター
Whole video|Всё видео|Ganzes Video|完整视频|動画全体
Select ranges|Выбор фрагментов|Ausschnitte|选择片段|区間を選択
Add range|Добавить интервал|Hinzufügen|添加片段|区間を追加
Remove|Убрать|Entfernen|移除|削除
Clear ranges|Очистить интервалы|Auswahl löschen|清空片段|区間をクリア
Merge into one MP4|Склеить в один MP4|Als MP4 verbinden|合并为 MP4|MP4 に結合
Add to queue|В очередь|Einreihen|加入队列|キューに追加
Estimated size|Примерный размер|Geschätzte Größe|预计大小|推定サイズ
Free space|Свободно|Frei|可用空间|空き容量
Insufficient disk space|Недостаточно места|Nicht genug Speicherplatz|磁盘空间不足|空き容量不足
Chat · JSON|Чат · JSON|Chat · JSON|聊天 · JSON|チャット · JSON
Transparent chat · MOV|Чат с прозрачностью · MOV|Transparenter Chat · MOV|透明聊天 · MOV|透過チャット · MOV
No chat messages available|Нет доступных сообщений|Keine Chatnachrichten verfügbar|没有可用消息|メッセージなし
Video unavailable|Видео недоступно|Video nicht verfügbar|视频不可用|動画を取得できません
Play|Смотреть|Abspielen|播放|再生
Pause|Пауза|Pause|暂停|一時停止
Frame|Кадр|Bild|帧|フレーム
Use playhead|Взять время с плеера|Abspielposition verwenden|使用播放位置|再生位置を使用
Status|Статус|Status|状态|状態
Waiting|Ожидание|Warten|等待中|待機中
Progress|Прогресс|Fortschritt|进度|進行状況
Retry|Повторить|Wiederholen|重试|再試行
Copy link|Скопировать ссылку|Link kopieren|复制链接|リンクをコピー
Clear history|Очистить историю|Verlauf leeren|清空历史|履歴を消去
Channel|Канал|Kanal|频道|チャンネル
Record live streams|Записывать эфиры|Streams aufnehmen|录制直播|配信を録画
Download new VODs|Скачивать новые VOD|Neue VODs laden|下载新录像|新着動画を保存
Add or update|Добавить или изменить|Speichern|添加或更新|追加・更新
Check now|Проверить сейчас|Jetzt prüfen|立即检查|今すぐ確認
Every 2 minutes while the app runs. Existing VODs are skipped.|Проверка каждые 2 минуты, пока программа запущена. Старые VOD пропускаются.|Alle 2 Minuten bei geöffneter App. Vorhandene VODs werden übersprungen.|程序运行时每两分钟检查一次，跳过已有录像。|起動中は2分ごとに確認。既存の動画は対象外です。
Language|Язык|Sprache|语言|言語
Detect Twitch links copied to clipboard|Предлагать ссылки Twitch из буфера обмена|Twitch-Links aus Zwischenablage erkennen|检测剪贴板中的 Twitch 链接|クリップボードの Twitch リンクを検出
Use copied link|Вставить ссылку из буфера|Kopierten Link verwenden|使用已复制的链接|コピーしたリンクを使用
Desktop notifications|Уведомления Windows|Desktop-Benachrichtigungen|桌面通知|デスクトップ通知
Minimize to tray on close|Сворачивать в трей при закрытии|Beim Schließen minimieren|关闭时最小化到托盘|閉じるときトレイに格納
Shutdown after successful queue • this run only|Выключить ПК после успешной очереди • один раз|Nach erfolgreichem Abschluss herunterfahren • einmalig|队列成功完成后关机 • 仅本次|全件成功後にシャットダウン • 今回のみ
Shut down in 60 seconds?|Выключить компьютер через 60 секунд?|In 60 Sekunden herunterfahren?|60 秒后关机？|60 秒後にシャットダウンしますか？
Cancel|Отмена|Abbrechen|取消|キャンセル
Limit · MB/s (0 = unlimited)|Лимит · МБ/с (0 = без ограничений)|Limit · MB/s (0 = unbegrenzt)|限速 · MB/s（0 不限）|速度制限 · MB/s（0 は無制限）
Parallel ranges|Параллельные фрагменты|Parallele Ausschnitte|并行片段|同時処理数
Show|Открыть|Anzeigen|显示|表示
Quit|Выйти|Beenden|退出|終了
Stop the current job and quit?|Остановить загрузку и выйти?|Auftrag stoppen und beenden?|停止任务并退出？|処理を停止して終了しますか？
Load a Twitch link to begin|Вставьте ссылку Twitch для начала|Twitch-Link eingeben|粘贴 Twitch 链接|Twitch リンクを入力してください
Live|Эфир|Live|直播|ライブ
Date|Дата|Datum|日期|日付
Title|Название|Titel|标题|タイトル
Insert a VOD link for chat or segments.|Для чата или фрагментов нужна ссылка на VOD.|Für Chat oder Ausschnitte einen VOD-Link einfügen.|聊天或片段需要录像链接。|チャットや区間には動画リンクが必要です。
Preview unavailable for this quality.|Предпросмотр недоступен для этого качества.|Keine Vorschau für diese Qualität.|此画质无法预览。|この画質ではプレビューできません。
Drag to select a range. Click to seek.|Потяните мышью для выделения. Клик для перемотки.|Ziehen zum Auswählen. Klicken zum Springen.|拖动选择范围，单击跳转。|ドラッグで区間選択、クリックで移動。
Monitoring|Наблюдение|Überwachung|监测中|監視中
Select a row|Выберите строку|Zeile auswählen|请选择一行|行を選択
Keep the app running to finish the queue.|Оставьте программу запущенной до завершения очереди.|App bis zum Abschluss geöffnet lassen.|请保持程序运行直到队列完成。|キュー完了までアプリを起動してください。
Save|Сохранить|Speichern|保存|保存
""".strip().splitlines():
    values = row.split("|")
    assert len(values) == 5
    labels[values[1]] = values

labels["Сохранить только склеенное видео"] = [
    "Save only the merged video",
    "Сохранить только склеенное видео",
    "Nur das zusammengefügte Video speichern",
    "仅保存合并后的视频",
    "結合した動画のみ保存",
]

for row in """Temporary files|Временные файлы|Temporäre Dateien|临时文件|一時ファイル
Clear temporary files|Очистить временные файлы|Temporäre Dateien löschen|清理临时文件|一時ファイルを削除
Refresh|Обновить размер|Aktualisieren|刷新|再読み込み
Remove unused temporary files? Active downloads and saved videos will be kept.|Удалить неиспользуемые временные файлы? Активные загрузки и сохранённые видео останутся.|Ungenutzte temporäre Dateien löschen? Laufende Downloads und gespeicherte Videos bleiben erhalten.|清理闲置临时文件？正在下载的文件和已保存的视频将保留。|未使用の一時ファイルを削除しますか？ダウンロード中のファイルと保存済み動画は残ります。
Freed|Освобождено|Freigegeben|已释放|解放済み
Skipped|Пропущено|Übersprungen|已跳过|スキップ""".splitlines():
    values = row.split("|")
    labels[values[1]] = values
