$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Find-Interpreter {
    $paths = @()
    foreach ($key in @('HKCU:\Software\Python\PythonCore','HKLM:\Software\Python\PythonCore')) {
        foreach ($v in (Get-ChildItem $key -ErrorAction SilentlyContinue | Sort-Object PSChildName -Descending)) {
            $reg = Get-Item ($v.PSPath + '\InstallPath') -ErrorAction SilentlyContinue
            if ($reg) { $paths += $reg.GetValue('ExecutablePath') }
        }
    }
    $paths += "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"
    $paths += @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
    foreach ($p in $paths) {
        if (!$p -or $p -like '*\WindowsApps\*' -or !(Test-Path -LiteralPath $p)) { continue }
        try { & $p -I -c "import sys,tkinter,venv,ensurepip; sys.exit(sys.version_info < (3,10))" 2>$null } catch { continue }
        if ($LASTEXITCODE -eq 0) { return $p }
    }
}
try {
    $python = Find-Interpreter
    if (!$python) {
        Write-Host 'Installing Python 3.14 for this Windows user...'
        $tmp = Join-Path $env:TEMP ("python-" + [guid]::NewGuid() + ".exe")
        try {
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $ProgressPreference = 'SilentlyContinue'
            Invoke-WebRequest -UseBasicParsing 'https://www.python.org/ftp/python/3.14.6/python-3.14.6-amd64.exe' -OutFile $tmp
            $sig = Get-AuthenticodeSignature -FilePath $tmp
            if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'CN=Python Software Foundation(,|$)') { throw 'Invalid Python installer signature.' }
            $proc = Start-Process -FilePath $tmp -Wait -PassThru -ArgumentList '/quiet InstallAllUsers=0 PrependPath=0 Include_launcher=0 Include_test=0 Include_tcltk=1 Include_pip=1 AssociateFiles=0 Shortcuts=0'
            if ($proc.ExitCode -notin 0,3010) { throw "Python installer exit code $($proc.ExitCode)" }
        } finally { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
        $python = Find-Interpreter
        if (!$python) { throw 'Install Python 3.10+ with Tcl/Tk and pip, then retry.' }
    }
    & $python -X utf8 -B -E -s .\twitch_downloader_gui.py
    exit $LASTEXITCODE
} catch { Write-Host $_.Exception.Message -ForegroundColor Red; Read-Host "Press Enter to close"; exit 1 }
