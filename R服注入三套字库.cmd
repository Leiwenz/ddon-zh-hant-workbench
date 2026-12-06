@echo off
chcp 65001 >nul
setlocal
echo.
echo   Dogma Rising / LegacyDDON 繁中字库（免装 Python）
echo.
echo  [1] 注入三套繁中字库（无本地 ZIP 时自动下载）
echo  [2] 预演检查 (-DryRun)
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
set "MODE=-Restore"
goto run
:verify
set "MODE=-Verify"
goto run
:preview
set "MODE=-DryRun"
goto run
:apply
set "MODE="

:run
where powershell >nul 2>nul
if errorlevel 1 goto fallback_ps
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\apply_fonts_for_rising.ps1" %MODE%
set "RC=%ERRORLEVEL%"
goto end

:fallback_ps
if not exist "%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" goto no_ps
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\apply_fonts_for_rising.ps1" %MODE%
set "RC=%ERRORLEVEL%"
goto end

:no_ps
echo 未找到 Windows PowerShell，请检查系统环境。
:invalid
set "RC=1"

:end
echo.
if "%RC%"=="0" (echo 操作完成。) else (echo 操作未完成，退出码 %RC%。)
echo.
echo R 服安装时，请先在启动器 Settings -^> Translation -^> Custom link 填入以下链接并应用文本。
echo https://raw.githubusercontent.com/Leiwenz/DDON-translation/refs/heads/zh-hant-s31-font-and-cleanup/Traditional%%20Chinese/gmd.csv
echo 文本应用完成后，再选择 [1] 注入三套繁中字库。
echo.
pause
exit /b %RC%
