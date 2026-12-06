@echo off
chcp 65001 >nul
setlocal
echo.
echo   Dogma Rising / LegacyDDON 繁中字库（免装 Python）
echo.
echo  [1] 兼容性检查 + 注入三套繁中字库（不兼容会自动拦截，不改文件）
echo  [2] 仅做 R 服字库兼容性检测（只读预演，不改文件，生成诊断报告）
echo  [3] 校验当前字库 (-Verify)
echo  [4] 一键还原原版 (-Restore)
echo.
echo 选择操作后，请拖入或输入 R 服独立客户端目录。
choice /C 1234 /N /M "请选择 [1-4]："
if errorlevel 255 goto invalid
if errorlevel 4 goto restore
if errorlevel 3 goto verify
if errorlevel 2 goto preview
if errorlevel 1 goto apply
goto invalid

:restore
set "ACTION=restore"
set "MODE=-Restore"
goto find_ps
:verify
set "ACTION=verify"
set "MODE=-Verify"
goto find_ps
:preview
set "ACTION=preview"
set "MODE=-DryRun"
goto find_ps
:apply
set "ACTION=apply"
set "MODE="

:find_ps
set "PS_EXE="
for /f "delims=" %%I in ('where powershell 2^>nul') do (
    if not defined PS_EXE set "PS_EXE=%%I"
)
if defined PS_EXE goto locate_script
if exist "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" (
    set "PS_EXE=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
    goto locate_script
)
echo 未找到 Windows PowerShell，请检查系统环境。
goto invalid

:locate_script
set "REPORT_PATH=%~dp0rising_font_compat_report.txt"
set "SCRIPT_PATH=%~dp0tools\apply_fonts_for_rising.ps1"
if exist "%SCRIPT_PATH%" goto run_ps

set "CACHE_DIR=%TEMP%\ddon_rising_font_tool"
if not exist "%CACHE_DIR%" mkdir "%CACHE_DIR%"
set "SCRIPT_PATH=%CACHE_DIR%\apply_fonts_for_rising.ps1"
set "DDON_PS1_URL=https://raw.githubusercontent.com/Leiwenz/ddon-zh-hant-workbench/main/tools/apply_fonts_for_rising.ps1"
set "DDON_PS1_DST=%SCRIPT_PATH%"
echo 未在本地找到 tools\apply_fonts_for_rising.ps1，正在从 GitHub 下载最新脚本...
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; $wc = New-Object System.Net.WebClient; $wc.Headers.Add('User-Agent','ddon-rising-cmd/1.0'); try { $wc.DownloadFile($env:DDON_PS1_URL, $env:DDON_PS1_DST) } finally { $wc.Dispose() }"
if errorlevel 1 goto download_fail

:run_ps
"%PS_EXE%" -NoProfile -ExecutionPolicy Bypass -File "%SCRIPT_PATH%" %MODE% -ReportPath "%REPORT_PATH%"
set "RC=%ERRORLEVEL%"
goto end

:download_fail
echo.
echo 从 GitHub 下载 tools\apply_fonts_for_rising.ps1 失败，请检查网络连接后重试。
:invalid
set "RC=1"

:end
echo.
if "%RC%"=="0" (
    if "%ACTION%"=="preview" (
        echo 兼容性检测通过！请将同目录下的诊断报告 rising_font_compat_report.txt 发给汉化作者确认，确认后即可选 [1] 注入。
    ) else (
        echo 操作完成。
    )
) else if "%RC%"=="2" (
    echo ============================================================================
    echo 检测到该客户端字库结构与当前汉化包不兼容，已自动拦截并停止，未修改任何游戏文件！
    echo 请将同目录下的 rising_font_compat_report.txt 发给汉化作者排查。
    echo ============================================================================
) else (
    echo 操作未完成，退出码 %RC%。
)
echo.
echo R 服安装时，请先在启动器 Settings -^> Translation -^> Custom link 填入以下链接并应用文本。
echo https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%%20Chinese/gmd.csv
echo 文本应用完成后，再选择 [1] 注入三套繁中字库。
echo.
pause
exit /b %RC%
