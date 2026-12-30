Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
Var UpdateMode
Name "Twitch Downloader 2.4.0"
OutFile "TwitchDownloader-2.4.0-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\Twitch Downloader"
Icon "app.ico"
UninstallIcon "app.ico"
VIProductVersion "2.4.0.0"
VIAddVersionKey "ProductName" "Twitch Downloader"
VIAddVersionKey "CompanyName" "BuBLiK"
VIAddVersionKey "FileDescription" "Twitch Downloader Setup"
VIAddVersionKey "FileVersion" "2.4.0"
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
  StrCpy $UpdateMode 0
  ${GetParameters} $R0
  ClearErrors
  ${GetOptions} $R0 "/UPDATE" $R1
  ${IfNot} ${Errors}
    StrCpy $UpdateMode 1
  ${EndIf}
  ClearErrors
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
  GetTempFileName $R2 "$INSTDIR"
  ClearErrors
  File /oname=$R2 "dist\TwitchDownloader.exe"
  IfErrors replace_failed
  StrCpy $R3 0
retry_replace:
  System::Call 'kernel32::MoveFileExW(w R2, w "$INSTDIR\TwitchDownloader.exe", i 9) i.r4'
  StrCmp $4 1 replaced
  IntOp $R3 $R3 + 1
  Sleep 250
  IntCmp $R3 100 replace_failed retry_replace replace_failed
replace_failed:
  Delete "$R2"
  MessageBox MB_ICONSTOP "Could not replace Twitch Downloader. Close any other running copies and try again."
  SetErrorLevel 1
  Abort
replaced:
  File "README.md"
  ClearErrors
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  IfErrors failed
  IfFileExists "$INSTDIR\Uninstall.exe" +2
  Goto failed
  Delete "$INSTDIR\start.ps1"
  Delete "$INSTDIR\app.ico"
  Delete "$INSTDIR\twitch_downloader_gui.py"
  Delete "$INSTDIR\languages.py"
  Delete "$INSTDIR\dependencies.py"
  ClearErrors
  CreateShortcut "$DESKTOP\Twitch Downloader.lnk" "$INSTDIR\TwitchDownloader.exe"
  CreateShortcut "$SMPROGRAMS\Twitch Downloader.lnk" "$INSTDIR\TwitchDownloader.exe"
  CreateShortcut "$SMPROGRAMS\Uninstall Twitch Downloader.lnk" "$INSTDIR\Uninstall.exe"
  IfErrors failed
  WriteRegStr HKCU "${KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${KEY}" "DisplayName" "Twitch Downloader"
  WriteRegStr HKCU "${KEY}" "Publisher" "BuBLiK"
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "2.4.0"
  WriteRegStr HKCU "${KEY}" "DisplayIcon" "$INSTDIR\TwitchDownloader.exe"
  WriteRegStr HKCU "${KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  ${If} $UpdateMode == 1
    ClearErrors
    Exec '"$INSTDIR\TwitchDownloader.exe"'
    IfErrors 0 done
    MessageBox MB_ICONSTOP "Update installed. Open Twitch Downloader from the Start menu."
    SetErrorLevel 1
    Abort
  ${EndIf}
  Goto done
failed:
  MessageBox MB_ICONSTOP "Could not install the uninstaller or shortcuts. Close Twitch Downloader and retry." /SD IDOK
  SetErrorLevel 1
  Abort
done:
SectionEnd
Section "Uninstall"
  Delete "$DESKTOP\Twitch Downloader.lnk"
  Delete "$SMPROGRAMS\Twitch Downloader.lnk"
  Delete "$SMPROGRAMS\Uninstall Twitch Downloader.lnk"
  Delete "$INSTDIR\TwitchDownloader.exe"
  Delete "$INSTDIR\README.md"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "${KEY}"
SectionEnd
