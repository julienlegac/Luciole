@echo off
setlocal
cd /d "%~dp0"
set "LUCIOLE_PY="
for /f "delims=" %%P in ('py -3.13 -c "import sys; print(sys.executable)" 2^>nul') do set "LUCIOLE_PY=%%P"
if not defined LUCIOLE_PY for /f "delims=" %%P in ('python -c "import sys; print(sys.executable) if sys.version_info[:2] == (3,13) else None" 2^>nul') do set "LUCIOLE_PY=%%P"
if not defined LUCIOLE_PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "LUCIOLE_PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined LUCIOLE_PY if exist "C:\Python313\python.exe" set "LUCIOLE_PY=C:\Python313\python.exe"
if not defined LUCIOLE_PY goto :python_missing
if not exist "%LUCIOLE_PY%" goto :python_missing
 "%LUCIOLE_PY%" -c "import tkinter" >nul 2>nul
if errorlevel 1 goto :python_missing
if /i "%~1"=="--check" goto :check
if /i "%~1"=="--shortcut" goto :shortcut
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py"
if errorlevel 1 goto :failed
echo.
echo Setup completed / Configuration terminee.
if /i not "%~1"=="--check" pause
exit /b 0
:python_missing
echo Python 3.13 with Tkinter is required / Python 3.13 avec Tkinter est requis.
echo https://www.python.org/downloads/windows/
:failed
if /i not "%~1"=="--check" pause
exit /b 1

:check
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py" --check
exit /b %errorlevel%

:shortcut
"%LUCIOLE_PY%" "%~dp0scripts\setup_release.py" --shortcut
exit /b %errorlevel%
