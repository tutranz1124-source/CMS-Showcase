@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 goto usepython
py -3 scripts\launch_local.py %*
set "CMS_EXIT=%ERRORLEVEL%"
goto finish
:usepython
where python >nul 2>nul
if errorlevel 1 goto missing
python scripts\launch_local.py %*
set "CMS_EXIT=%ERRORLEVEL%"
goto finish
:missing
echo Install Python 3.11 or newer and make it available on PATH.
set "CMS_EXIT=1"
:finish
if not "%CMS_EXIT%"=="0" pause
exit /b %CMS_EXIT%
