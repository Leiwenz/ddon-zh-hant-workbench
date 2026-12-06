@echo off
chcp 65001 >nul
setlocal
echo ============================================================
echo   DDON Revival 繁體中文漢化與字庫 Mod 一鍵同步工具
echo   上游倉庫: https://github.com/Sapphiratelaemara/DDON-translation
echo ============================================================
echo.

python "%~dp0tools\sync_zh_translation.py" %*
set "RC=%ERRORLEVEL%"

echo.
if "%RC%"=="0" (
    echo [完成] 同步與校驗全部通過！
    echo        請啟動 ddo_launcher.exe，選取「繁中完整包」後按下「套用並重建」。
) else (
    echo [提示] 退出碼: %RC%，請查看上方日誌輸出。
)
echo.
pause
exit /b %RC%
