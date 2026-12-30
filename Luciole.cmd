@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--runtime-check" goto :runtime_check
set "LUCIOLE_PY="
for /f "delims=" %%P in ('py -3.13 -c "import sys; print(sys.executable)" 2^>nul') do set "LUCIOLE_PY=%%P"
if not defined LUCIOLE_PY for /f "delims=" %%P in ('python -c "import sys; print(sys.executable) if sys.version_info[:2] == (3,13) else None" 2^>nul') do set "LUCIOLE_PY=%%P"
if not defined LUCIOLE_PY if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" set "LUCIOLE_PY=%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if not defined LUCIOLE_PY if exist "C:\Python313\python.exe" set "LUCIOLE_PY=C:\Python313\python.exe"
if not defined LUCIOLE_PY goto :python_missing
if not exist "%LUCIOLE_PY%" goto :python_missing
for %%P in ("%LUCIOLE_PY%") do set "LUCIOLE_PYW=%%~dpPpythonw.exe"
if not exist "%LUCIOLE_PYW%" goto :python_missing
"%LUCIOLE_PY%" -c "import tkinter,sys,struct; assert sys.version_info[:2]==(3,13) and struct.calcsize('P')==8" >nul 2>nul
if errorlevel 1 goto :python_missing
if /i "%~1"=="--python-check" exit /b 0
if /i "%~1"=="--update" goto :update
if not exist "%~dp0collector\bin\Deucalion.exe" goto :setup_missing
if not exist "%~dp0collector\bin\deucalion-1.5.1.dll" goto :setup_missing
for %%F in (item_jobs actions collectable_ids monsters zones duties recipes gatherables game_names_en game_names_fr game_names_de game_names_ja) do if not exist "%~dp0engine\%%F.json.gz" goto :setup_missing
call :runtime_check
if errorlevel 1 goto :runtime_missing
if /i "%~1"=="--check" (
  echo Luciole prerequisites found.
  exit /b 0
)
start "Luciole" "%LUCIOLE_PYW%" "%~dp0Luciole.pyw" --standalone
exit /b 0
:runtime_check
set "DOTNET_X64=%ProgramW6432%\dotnet\dotnet.exe"
if not exist "%DOTNET_X64%" set "DOTNET_X64=%ProgramFiles%\dotnet\dotnet.exe"
if not exist "%DOTNET_X64%" exit /b 1
"%DOTNET_X64%" --list-runtimes 2>nul | findstr /C:"Microsoft.NETCore.App 8." >nul
exit /b %errorlevel%
:update
"%LUCIOLE_PY%" -B "%~dp0scripts\update_release.py"
exit /b %errorlevel%
:python_missing
echo Python 3.13 with Tkinter is required. See README.md.
goto :failed
:runtime_missing
echo .NET 8 Runtime x64 is required. See README.md.
goto :failed
:setup_missing
echo Luciole is not prepared yet. Run Setup.cmd, or follow README.md if building from source.
:failed
if /i "%~1"=="--python-check" exit /b 1
if /i "%~1"=="--update" exit /b 1
if /i not "%~1"=="--check" pause
exit /b 1
