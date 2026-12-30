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
    values = row.split('|')
    assert len(values)==5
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
    values = row.split('|')
    assert len(values)==5
    labels[values[1]] = values

for row in """Update|Обновить|Aktualisieren|更新|更新する
Later|Позже|Später|稍后|後で
The app will download the update, install it and restart.|Программа скачает обновление, установит его и перезапустится.|Die App lädt das Update herunter, installiert es und startet neu.|应用将下载并安装更新，然后重新启动。|更新をダウンロードしてインストールし、アプリを再起動します。
Downloading update…|Загрузка обновления…|Update wird heruntergeladen…|正在下载更新…|更新をダウンロード中…
Verifying update…|Проверка обновления…|Update wird geprüft…|正在验证更新…|更新を検証中…
Installing update…|Установка обновления…|Update wird installiert…|正在安装更新…|更新をインストール中…
Update failed. Try again later.|Не удалось обновить программу. Повторите позже.|Update fehlgeschlagen. Bitte später erneut versuchen.|更新失败，请稍后重试。|更新できませんでした。後でもう一度お試しください。
The installer failed verification. Installation cancelled.|Установщик не прошёл проверку. Установка отменена.|Prüfung fehlgeschlagen. Installation abgebrochen.|安装程序验证失败，已取消安装。|インストーラーの検証に失敗したため、インストールを中止しました。""".splitlines():
    values = row.split('|')
    assert len(values)==5
    labels[values[1]] = values
