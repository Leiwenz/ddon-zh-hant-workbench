@echo off
setlocal DisableDelayedExpansion
set "ERRORLEVEL="
set "PS_EXE="
for /f "delims=" %%I in ('where powershell 2^>nul') do (
    if /i "%%~xI"==".exe" if not defined PS_EXE if exist "%%I" set "PS_EXE=%%I"
)
if not defined PS_EXE set "PS_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
if not exist "%PS_EXE%" goto missing_ps

set "SCRIPT_PATH=%~dp0tools\apply_fonts_for_rising.ps1"
if exist "%SCRIPT_PATH%" goto run_ps

set "SCRIPT_PATH=%TEMP%\ddon_rising_font_tool\apply_fonts_for_rising.ps1"
set "DDON_PS1_URL=https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/tools/apply_fonts_for_rising.ps1"
set "DDON_PS1_DST=%SCRIPT_PATH%"
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; $dst=$env:DDON_PS1_DST; $dir=[IO.Path]::GetDirectoryName($dst); [void][IO.Directory]::CreateDirectory($dir); $tmp=[IO.Path]::Combine($dir,[Guid]::NewGuid().ToString('N')+'.tmp'); $wc=New-Object Net.WebClient; try { $wc.Headers.Add('User-Agent','ddon-rising-cmd/1.0'); $wc.DownloadFile($env:DDON_PS1_URL,$tmp); try { [IO.File]::Move($tmp,$dst) } catch [IO.IOException] { [IO.File]::Replace($tmp,$dst,[NullString]::Value,$true) } } finally { $wc.Dispose(); [IO.File]::Delete($tmp) }" >nul 2>&1
if errorlevel 1 goto download_fail

:run_ps
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_PATH%" -Interactive -ReportPath "%~dp0rising_font_compat_report.txt"
exit /b %ERRORLEVEL%

:missing_ps
echo Windows PowerShell was not found. 1>&2
pause
exit /b 1

:download_fail
echo Failed to download the PowerShell script from GitHub. Check your network and try again. 1>&2
pause
exit /b 1
