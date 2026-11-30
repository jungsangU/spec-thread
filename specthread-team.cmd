@echo off
setlocal
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
for %%P in (python python3) do (
  %%P -X utf8 -c "import sys;sys.exit(not sys.version_info >= (3,11))" >nul 2>nul
  if not errorlevel 1 (
    %%P -X utf8 "%~dp0specthread-team" %*
    exit /b
  )
)
echo Python 3.11 or newer is required. 1>&2
exit /b 1
