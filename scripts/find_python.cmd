@echo off
setlocal DisableDelayedExpansion
set "PYTHON_MANAGER_AUTOMATIC_INSTALL=false"
set "PYLAUNCHER_ALLOW_INSTALL="
set "PYLAUNCHER_ALWAYS_INSTALL="
set "LUCIOLE_PY="
rem Prefer an explicit installed interpreter, when provided for a portable install.
if defined LUCIOLE_PYTHON call :try_path "%LUCIOLE_PYTHON%"
rem Both the legacy launcher and the current install manager accept these tags.
rem Disable automatic installation: probing must not install a runtime.
for %%V in (3.15 3.14 3.13) do if not defined LUCIOLE_PY for /f "delims=" %%P in ('py -%%V -I -B "%~dp0check_python.py" 2^>nul') do if not defined LUCIOLE_PY set "LUCIOLE_PY=%%P"
rem PATH installations and standard directories, not the Windows Store alias.
for /f "delims=" %%P in ('where.exe python.exe 2^>nul') do if not defined LUCIOLE_PY if /i not "%%P"=="%LOCALAPPDATA%\Microsoft\WindowsApps\python.exe" call :try_path "%%P"
for %%V in (315 314 313) do if not defined LUCIOLE_PY (
  call :try_path "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
  call :try_path "%ProgramFiles%\Python%%V\python.exe"
  call :try_path "C:\Python%%V\python.exe"
)
for %%V in (3.15 3.14 3.13) do if not defined LUCIOLE_PY call :try_path "%LOCALAPPDATA%\Python\pythoncore-%%V-64\python.exe"
if not defined LUCIOLE_PY (endlocal & set "LUCIOLE_PY=" & set "LUCIOLE_PYW=" & exit /b 1)
for %%P in ("%LUCIOLE_PY%") do set "LUCIOLE_PYW=%%~dpPpythonw.exe"
endlocal & set "LUCIOLE_PY=%LUCIOLE_PY%" & set "LUCIOLE_PYW=%LUCIOLE_PYW%" & exit /b 0

:try_path
if defined LUCIOLE_PY exit /b 0
if not exist "%~1" exit /b 0
for /f "delims=" %%Q in ('""%~1" -I -B "%~dp0check_python.py" 2^>nul"') do if not defined LUCIOLE_PY set "LUCIOLE_PY=%%Q"
exit /b 0
