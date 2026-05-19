@echo off
chcp 65001 >nul
echo ============================================
echo   AI 智能组卷系统 Pro — PyInstaller 打包
echo ============================================
echo.

REM 清理
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

echo [1/2] 正在打包（约 3-5 分钟）...
call .venv\Scripts\python -m PyInstaller pyinstaller.spec --noconfirm --clean

if %ERRORLEVEL% NEQ 0 (
    echo 打包失败！
    pause
    exit /b 1
)

echo.
echo [2/2] 整理输出...
xcopy /y /i launcher.py dist\AI智能组卷系统\ >nul 2>&1

echo.
echo ============================================
echo   打包完成！
echo   发给朋友：dist\AI智能组卷系统\  整个文件夹
echo   朋友双击 AI智能组卷系统.exe 即可启动
echo ============================================
pause
