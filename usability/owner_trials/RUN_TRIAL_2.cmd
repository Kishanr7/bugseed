@echo off
title BugSeed Owner Trial 2
py -3.11 "%~dp0run_trial.py" 2
echo.
if errorlevel 1 echo The trial stopped. Copy this window into Codex.
pause
