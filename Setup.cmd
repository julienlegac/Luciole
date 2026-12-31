@echo off
setlocal
cd /d "%~dp0"
call "%~dp0scripts\find_python.cmd"
if errorlevel 1 goto :python_missing
if /i "%~1"=="--check" goto :check
if /i "%~1"=="--shortcut" goto :shortcut
if /i "%~1"=="--launcher" goto :launcher
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py"
if errorlevel 1 goto :failed
"%LUCIOLE_PY%" -B "%~dp0scripts\prefer_launcher.py"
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
"%LUCIOLE_PY%" -B "%~dp0scripts\prefer_launcher.py"
exit /b 0

:check
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py" --check
exit /b %errorlevel%

:shortcut
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py" --shortcut
if errorlevel 1 exit /b 1
"%LUCIOLE_PY%" -B "%~dp0scripts\prefer_launcher.py"
exit /b 0
