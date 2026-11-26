@echo off
chcp 65001 >nul
REM One-command offline demo: seed if the DB is empty, start the server, print DEMO READY.
REM Port conflicts are handled by jobforge.server itself (same as run.bat).
REM Stop with Ctrl+C. No pause here: scripts and CI need the exit code.
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src"
set "PYTHONIOENCODING=utf-8"
if exist "%~dp0venv\Scripts\python.exe" (
    "%~dp0venv\Scripts\python.exe" "%~dp0scripts\demo_serve.py" %*
) else (
    python "%~dp0scripts\demo_serve.py" %*
)
exit /b %ERRORLEVEL%
