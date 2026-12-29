Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
Name "Twitch Downloader 2.2.0"
OutFile "TwitchDownloader-2.2.0-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\Twitch Downloader"
Icon "app.ico"
UninstallIcon "app.ico"
VIProductVersion "2.2.0.0"
VIAddVersionKey "ProductName" "Twitch Downloader"
VIAddVersionKey "CompanyName" "BuBLiK"
VIAddVersionKey "FileDescription" "Twitch Downloader Setup"
VIAddVersionKey "FileVersion" "2.2.0"
VIAddVersionKey "LegalCopyright" "by BuBLiK"
!define MUI_ICON "app.ico"
!define MUI_UNICON "app.ico"
!define MUI_ABORTWARNING
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_RUN
!define MUI_FINISHPAGE_RUN_FUNCTION Launch
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Russian"
!insertmacro MUI_LANGUAGE "German"
!insertmacro MUI_LANGUAGE "SimpChinese"
!insertmacro MUI_LANGUAGE "Japanese"
!define KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\BuBLiKTwitchDownloader"
Function .onInit
  ${IfNot} ${RunningX64}
    MessageBox MB_OK "Windows x64 is required."
    Abort
  ${EndIf}
  StrCpy $LANGUAGE 1033
  ${IfNot} ${Silent}
  !insertmacro MUI_LANGDLL_DISPLAY
  ${EndIf}
FunctionEnd
Function Launch
  ExecShell "open" "$SMPROGRAMS\Twitch Downloader.lnk"
FunctionEnd
Section
  SetOutPath "$INSTDIR"
  File "app.ico"
  File "start.ps1"
  File "twitch_downloader_gui.py"
  File "languages.py"
  File "dependencies.py"
  File "README.md"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  StrCpy $0 '$SYSDIR\WindowsPowerShell\v1.0\powershell.exe'
  StrCpy $1 '-NoProfile -ExecutionPolicy Bypass -File "$INSTDIR\start.ps1"'
  CreateShortcut "$DESKTOP\Twitch Downloader.lnk" "$0" "$1" "$INSTDIR\app.ico" 0
  CreateShortcut "$SMPROGRAMS\Twitch Downloader.lnk" "$0" "$1" "$INSTDIR\app.ico" 0
  WriteRegStr HKCU "${KEY}" "DisplayName" "Twitch Downloader"
  WriteRegStr HKCU "${KEY}" "Publisher" "BuBLiK"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "2.2.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\app.ico"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
SectionEnd
Section "Uninstall"
  Delete "$DESKTOP\Twitch Downloader.lnk"
  Delete "$SMPROGRAMS\Twitch Downloader.lnk"
  Delete "$INSTDIR\app.ico"
  Delete "$INSTDIR\start.ps1"
  Delete "$INSTDIR\twitch_downloader_gui.py"
  Delete "$INSTDIR\languages.py"
  Delete "$INSTDIR\dependencies.py"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
