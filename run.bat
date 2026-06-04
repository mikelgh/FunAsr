@echo off
REM ========================================
REM 有声书 MP3 转文字 - Windows 运行脚本
REM ========================================

echo.
echo ========================================
echo   有声书 MP3 转文字工具
echo   基于 FunASR
echo ========================================
echo.

REM 检查 uv 是否安装
where uv >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未检测到 uv，请先安装 uv:
    echo powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
    pause
    exit /b 1
)

REM 检查虚拟环境
if not exist ".venv" (
    echo [信息] 正在创建虚拟环境...
    uv venv
    echo.
)

REM 激活虚拟环境
call .venv\Scripts\activate.bat

REM 安装依赖
echo [信息] 检查并安装依赖...
uv pip install -e . -q
echo.

REM 检查输入文件
if "%~1"=="" (
    echo [用法] run.bat ^<input.mp3^> [output.txt]
    echo.
    echo 示例:
    echo   run.bat audiobook.mp3
    echo   run.bat audiobook.mp3 output.txt
    echo.
    echo 将 MP3 文件拖拽到此窗口上运行
    echo.
    pause
    exit /b 0
)

REM 获取参数
set INPUT_FILE=%~1
set OUTPUT_FILE=%~2

REM 检查输入文件是否存在
if not exist "%INPUT_FILE%" (
    echo [错误] 文件不存在: %INPUT_FILE%
    pause
    exit /b 1
)

echo [信息] 输入文件: %INPUT_FILE%
if not "%OUTPUT_FILE%"=="" (
    echo [信息] 输出文件: %OUTPUT_FILE%
)
echo.

REM 运行转写
echo [信息] 开始转写...
echo.

if "%OUTPUT_FILE%"=="" (
    python audiobook_transcriber.py "%INPUT_FILE%"
) else (
    python audiobook_transcriber.py "%INPUT_FILE%" -o "%OUTPUT_FILE%"
)

echo.
echo ========================================
echo   转写完成！
echo ========================================
echo.
pause
