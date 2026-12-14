@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM 证件号生成器一键打包脚本（版本号取自 id_generator.py 的 APP_VERSION，勿在此写死）
REM 产物：dist\证件号生成器V<APP_VERSION>.exe
REM 注意：idphoto\usedres（身份证底图与字体）必须随包携带，勿删 --add-data 该行；
REM       四份内置数据（pca-code / banks / phonearea / nations）同样必须随包携带

where python >nul 2>nul
if errorlevel 1 (
  echo [错误] 未检测到 Python，请先安装 Python 3 并勾选 "Add to PATH"。
  pause
  exit /b 1
)

echo [1/3] 安装依赖...
python -m pip install --upgrade pip
python -m pip install pyinstaller pillow
REM V3.1：自动抠图已改为纯 Pillow 实现，无需 opencv / numpy
REM V3.1.6：版本号唯一来源是 id_generator.py 的 APP_VERSION，本脚本 --name 必须同步。
REM V3.1.1：显式收集 idphoto 与 PIL 子模块。主程序把 import idphoto 放在 try 里，
REM         曾有「打包后点「生成图片」提示模块未加载」的风险，此处强制收集。

REM 从 id_generator.py 的 APP_VERSION 读取版本号，脚本内不再写死
set "APPVER="
for /f "tokens=3" %%v in ('findstr /b /c:"APP_VERSION = " "id_generator.py"') do set "APPVER=%%v"
if defined APPVER set APPVER=!APPVER:"=!
if not defined APPVER (
  echo [错误] 未能从 id_generator.py 读取 APP_VERSION，请检查文件是否完整。
  pause
  exit /b 1
)
set "APPNAME=证件号生成器V!APPVER!"
echo [版本] !APPNAME!

echo [2/3] 开始打包...
python -m PyInstaller --noconfirm --clean --onefile --noconsole ^
  --icon app.ico ^
  --add-data "pca-code.json;." ^
  --add-data "banks.json;." ^
  --add-data "phonearea.json;." ^
  --add-data "nations.json;." ^
  --add-data "app.ico;." ^
  --add-data "idphoto\usedres;idphoto\usedres" ^
  --hidden-import=idphoto ^
  --hidden-import=idphoto.generator ^
  --hidden-import=idphoto.matting ^
  --hidden-import=idphoto.resource ^
  --hidden-import=PIL.Image ^
  --hidden-import=PIL.ImageDraw ^
  --hidden-import=PIL.ImageFont ^
  --hidden-import=PIL.ImageChops ^
  --hidden-import=PIL.ImageFilter ^
  --hidden-import=PIL.ImageStat ^
  --name "!APPNAME!" ^
  id_generator.py

if not exist "dist\!APPNAME!.exe" (
  echo [错误] 打包失败，未找到 dist\!APPNAME!.exe
  pause
  exit /b 1
)

echo [3/3] 完成：dist\!APPNAME!.exe
dir "dist\!APPNAME!.exe"
pause
