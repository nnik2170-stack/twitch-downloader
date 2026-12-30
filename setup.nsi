Unicode true
!include "MUI2.nsh"
!include "x64.nsh"
!include "FileFunc.nsh"
Var UpdateMode
Name "Twitch Downloader 3.0.3"
OutFile "TwitchDownloader-3.0.3-Setup.exe"
RequestExecutionLevel user
InstallDir "$LOCALAPPDATA\Programs\Twitch Downloader"
Icon "app.ico"
UninstallIcon "app.ico"
VIProductVersion "3.0.3.0"
VIAddVersionKey "ProductName" "Twitch Downloader"
VIAddVersionKey "CompanyName" "BuBLiK"
VIAddVersionKey "FileDescription" "Twitch Downloader Setup"
VIAddVersionKey "FileVersion" "3.0.3"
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
  IfErrors extract_failed
  ; Wait for the initiating app only. PyInstaller's parent may hold the
  ; executable a little longer, so keep the file replacement retry loop.
  ${If} $UpdateMode == 1
    ${GetParameters} $R0
    ClearErrors
    ${GetOptions} $R0 "/WAITPID=" $R1
    ${IfNot} ${Errors}
      System::Call 'kernel32::OpenProcess(i 0x00100000, i 0, i R1) p.r5'
      ${If} $5 != 0
        System::Call 'kernel32::WaitForSingleObject(p r5, i 30000) i.r6'
        System::Call 'kernel32::CloseHandle(p r5)'
      ${EndIf}
    ${EndIf}
    ClearErrors
  ${EndIf}
begin_replace:
  StrCpy $R3 0
retry_replace:
  System::Call 'kernel32::MoveFileExW(w R2, w "$INSTDIR\TwitchDownloader.exe", i 9) i.r4'
  StrCmp $4 1 replaced
  IntOp $R3 $R3 + 1
  Sleep 250
  IntCmp $R3 100 replace_failed retry_replace replace_failed
replace_failed:
  MessageBox MB_RETRYCANCEL|MB_ICONEXCLAMATION "Close Twitch Downloader, including its tray icon, then click Retry. Your existing installation has not been replaced." IDRETRY begin_replace
  Goto cleanup_failed
extract_failed:
  MessageBox MB_ICONSTOP "Could not extract Twitch Downloader. Check free disk space and permissions."
cleanup_failed:
  Delete "$R2"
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
  WriteRegStr HKCU "${KEY}" "DisplayVersion" "3.0.3"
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
