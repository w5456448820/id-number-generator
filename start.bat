@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul 2>&1
cd /d "%~dp0"
title 证件号生成器 Pro - 离线启动器

REM ============================================================
REM  离线启动器  (V3.1.6)  —— 全程不联网、不装包、不改系统环境
REM  1) 只用本机已安装的 Python 3 (>=3.8)，绝不下载解释器
REM  2) 缺 pillow 时，从随包 wheels/ 就地解压到 runtime/pydeps/，
REM     通过 PYTHONPATH 挂载；不调用 pip、不写系统 site-packages
REM  3) 启动 id_generator.py
REM  设计原则：本脚本不包含任何下载 / 联网安装动作。
REM ============================================================

echo.
echo ============================================================
echo          证件号生成器 Pro  离线启动器（不联网）
echo ============================================================
echo.

REM ---------- 1. 查找系统 Python 3 (>=3.8) ----------
echo [1/3] 检测系统 Python 3 ...
set "PYEXE="
where py >nul 2>&1
if %errorlevel%==0 (
    for /f "delims=" %%i in ('py -3 -c "import sys;print(sys.executable)" 2^>nul') do if not defined PYEXE set "PYEXE=%%i"
)
if not defined PYEXE (
    where python >nul 2>&1
    if %errorlevel%==0 (
        for /f "delims=" %%i in ('python -c "import sys;print(sys.version_info[0]*10+sys.version_info[1])" 2^>nul') do (
            if %%i GEQ 38 for /f "delims=" %%j in ('python -c "import sys;print(sys.executable)"') do if not defined PYEXE set "PYEXE=%%j"
        )
    )
)

if defined PYEXE (
    echo       找到系统 Python: %PYEXE%
    goto :deps
)
echo       未找到系统 Python 3.8+。
goto :nopython

REM ---------- 2. 准备 pillow（离线，不联网） ----------
:deps
echo [2/3] 准备 pillow 运行环境（离线，不联网、不改系统环境）...
set "PILDEP="
for /f "delims=" %%p in ('"%PYEXE%" "%~dp0bootstrap_offline.py" 2^>nul') do set "PILDEP=%%p"
if not defined PILDEP set "PILDEP=NONE"

if /i "!PILDEP!"=="SYSTEM_PIL" (
    echo       本机已安装 pillow，直接使用。
    goto :launch
)
if /i "!PILDEP!"=="NONE" goto :nopil

set "PYTHONPATH=!PILDEP!"
echo       已挂载随包离线 pillow 库：!PILDEP!
goto :launch

:nopil
echo.
echo       [提示] 本机未装 pillow，且随包离线库没有匹配当前 Python 的版本。
"%PYEXE%" -c "import sys;print('       当前 Python:', sys.version.split()[0], sys.platform)"
echo       可选：1^) 用 Releases 里的 exe（完全不需要 Python，零依赖）
echo            2^) 有网时执行一次 "%PYEXE%" -m pip install pillow
echo.
echo       未装 pillow 时：号码生成仍可用；身份证照片功能不可用。
echo.
choice /c YN /n /m "       是否仍要继续启动（仅号码功能）？[Y/N] "
if errorlevel 2 goto :cancel
goto :launch

:cancel
echo 已取消。
pause
exit /b 1

REM ---------- 3. 启动 ----------
:launch
echo [3/3] 启动程序 ...
echo.
if not exist "%~dp0idphoto\usedres\empty.png" (
    echo [警告] 未找到 idphoto\usedres 资源，身份证照片功能将不可用，号码生成不受影响。
)
"%PYEXE%" "%~dp0id_generator.py"
if errorlevel 1 (
    echo.
    echo [提示] 程序异常退出。请把上面的报错信息反馈给开发者。
    pause
)
exit /b 0

:nopython
echo.
echo [错误] 本机未安装 Python 3.8+，本启动器不会联网下载。
echo.
echo   离线解决办法（任选其一）：
echo   1^) 安装 Python 3.8+（安装时务必勾选 "Add to PATH"），装完重跑本脚本；
echo   2^) 不想装环境：直接用 Releases 里的 IDNumberGenerator-v3.1.6.exe，
echo      它是打包好的单文件，双击即用，完全不需要 Python、也不需要联网。
echo.
pause
exit /b 1
