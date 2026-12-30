$ErrorActionPreference = 'Stop'
$dir = "$env:LOCALAPPDATA\Programs\Twitch Downloader"
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$menu = [Environment]::GetFolderPath('Programs')
$exe = "$dir\TwitchDownloader.exe"
$uninstall = "$dir\Uninstall.exe"
$links = @("$desktop\Twitch Downloader.lnk", "$menu\Twitch Downloader.lnk", "$menu\Uninstall Twitch Downloader.lnk")
$ws = New-Object -ComObject WScript.Shell
# Simulate the old launcher and shortcuts on the disposable runner.
New-Item -ItemType Directory -Force $dir | Out-Null
Set-Content "$dir\start.ps1" 'exit 1'
foreach ($link in $links[0..1]) {
    $old = $ws.CreateShortcut($link)
    $old.TargetPath = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $old.Arguments = '-File start.ps1'
    $old.Save()
}
$p = Start-Process .\TwitchDownloader-3.0.3-Setup.exe -ArgumentList '/S' -Wait -PassThru
if ($p.ExitCode) { throw "Setup failed $($p.ExitCode)" }
if (Test-Path "$dir\start.ps1") { throw 'Stale launcher' }
foreach ($file in $exe,$uninstall) {
    if (!(Test-Path $file)) { throw "Missing $file" }
    $bytes = [IO.File]::ReadAllBytes($file)
    $offset = [BitConverter]::ToInt32($bytes,60)
    if ([BitConverter]::ToUInt16($bytes,$offset+92) -ne 2) { throw "$file is not a GUI executable" }
}
foreach ($link in $links) {
    $shortcut = $ws.CreateShortcut($link)
    $target = if ($link -eq $links[2]) { $uninstall } else { $exe }
    if ($shortcut.TargetPath -ne $target -or $shortcut.Arguments) { throw "Invalid shortcut $link -> $($shortcut.TargetPath)" }
}
Start-Process -FilePath $links[0]
for ($i=0; $i -lt 60; $i++) {
    Start-Sleep 1
    $gui = Get-Process TwitchDownloader -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq 'Twitch Downloader 3.0.3' } | Select-Object -First 1
    if ($gui) { break }
}
if (!$gui) { throw 'No Twitch Downloader window' }
$gui.CloseMainWindow() | Out-Null
Wait-Process -Name TwitchDownloader -Timeout 30 -ErrorAction SilentlyContinue
# Trigger the same silent update command while the installed GUI holds the EXE.
Start-Process -FilePath $exe
for ($i=0; $i -lt 45; $i++) {
    Start-Sleep 1
    $oldGui = Get-Process TwitchDownloader -ErrorAction SilentlyContinue | Where-Object { $_.MainWindowTitle -eq 'Twitch Downloader 3.0.3' } | Select-Object -First 1
    if ($oldGui) { break }
}
if (!$oldGui) { throw 'Pre-update GUI not found' }
$update = Start-Process .\TwitchDownloader-3.0.3-Setup.exe -ArgumentList "/S /UPDATE /WAITPID=$($oldGui.Id)" -PassThru
Start-Sleep 1
$oldGui.CloseMainWindow() | Out-Null
if (!$update.WaitForExit(60000) -or $update.ExitCode -ne 0) { throw 'Silent update failed' }
for ($i=0; $i -lt 45; $i++) {
    Start-Sleep 1
    $newGui = Get-Process TwitchDownloader -ErrorAction SilentlyContinue | Where-Object { $_.Id -ne $oldGui.Id -and $_.MainWindowTitle -eq 'Twitch Downloader 3.0.3' } | Select-Object -First 1
    if ($newGui) { break }
}
if (!$newGui) { throw 'App did not relaunch after silent update' }
$newGui.CloseMainWindow() | Out-Null
Wait-Process -Name TwitchDownloader -Timeout 30 -ErrorAction SilentlyContinue
Start-Process $uninstall -ArgumentList '/S' -Wait
foreach ($path in ($links + @($exe,$uninstall))) {
    if (Test-Path $path) { throw "Failed to uninstall $path" }
}
