@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--shortcut" goto :shortcut_retired
call "%~dp0scripts\find_python.cmd"
if errorlevel 1 goto :python_missing
if /i "%~1"=="--check" goto :check
if /i "%~1"=="--launcher" goto :launcher
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py"
if errorlevel 1 goto :failed
echo.
echo Setup completed / Configuration terminee.
if /i not "%~1"=="--check" pause
exit /b 0
:python_missing
echo Python 3.13-3.15 x64 with Tkinter required / Python 3.13-3.15 x64 avec Tkinter requis.
echo https://www.python.org/downloads/windows/
:failed
if /i "%~1"=="--launcher" exit /b 1
if /i not "%~1"=="--check" pause
exit /b 1

:launcher
"%LUCIOLE_PY%" -B -u "%~dp0scripts\setup_release.py"
if errorlevel 1 exit /b 1
exit /b 0

:check
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py" --check
exit /b %errorlevel%

:shortcut_retired
echo Open Luciole.exe directly / Ouvrez directement Luciole.exe.
exit /b 0
