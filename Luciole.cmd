@echo off
setlocal
cd /d "%~dp0"
if /i "%~1"=="--runtime-check" goto :runtime_check
call "%~dp0scripts\find_python.cmd"
if errorlevel 1 goto :python_missing
if /i "%~1"=="--diagnose" goto :diagnose
if /i "%~1"=="--python-check" exit /b 0
if /i "%~1"=="--update" goto :update
if /i "%~1"=="--update-launcher" goto :update_launcher
if not exist "%~dp0collector\bin\Deucalion.exe" goto :setup_missing
if not exist "%~dp0collector\bin\deucalion-1.5.1.dll" goto :setup_missing
for %%F in (item_jobs actions collectable_ids monsters zones duties recipes gatherables game_names_en game_names_fr game_names_de game_names_ja coach_actions craft_recipes leveling craft_gear) do if not exist "%~dp0engine\%%F.json.gz" goto :setup_missing
call :runtime_check
if errorlevel 1 goto :runtime_missing
if /i "%~1"=="--check" (
  "%LUCIOLE_PY%" -B "%~dp0scripts\setup_release.py" --check
  if errorlevel 1 exit /b 1
  echo Luciole prerequisites found.
  exit /b 0
)
start "Luciole" "%LUCIOLE_PYW%" "%~dp0Luciole.pyw" --standalone
exit /b 0
:runtime_check
rem Test the packaged .NET apphost itself, not just dotnet's runtime list.
set "DOTNET_DISABLE_GUI_ERRORS=1"
if not exist "%~dp0collector\bin\Deucalion.exe" exit /b 2
"%~dp0collector\bin\Deucalion.exe" --runtime-check >nul 2>nul
exit /b %errorlevel%
:diagnose
"%LUCIOLE_PY%" --version
echo Python: "%LUCIOLE_PY%"
if not exist "%~dp0collector\bin\Deucalion.exe" exit /b 2
set "DOTNET_DISABLE_GUI_ERRORS=1"
"%~dp0collector\bin\Deucalion.exe" --runtime-check
exit /b %errorlevel%
:update
"%LUCIOLE_PY%" -B "%~dp0scripts\update_release.py"
exit /b %errorlevel%
:update_launcher
"%LUCIOLE_PY%" -B -u "%~dp0scripts\update_release.py" --launcher
exit /b %errorlevel%
:python_missing
echo Python 3.13, 3.14 or 3.15 x64 with Tkinter is required. See README.md.
goto :failed
:runtime_missing
echo .NET Runtime x64 8 or later is required; .NET 10 LTS is recommended. See README.md.
goto :failed
:setup_missing
echo Luciole is not prepared yet. Run Setup.cmd, or follow README.md if building from source.
:failed
if /i "%~1"=="--diagnose" exit /b 1
if /i "%~1"=="--python-check" exit /b 1
if /i "%~1"=="--update" exit /b 1
if /i "%~1"=="--update-launcher" exit /b 1
if /i not "%~1"=="--check" pause
exit /b 1
