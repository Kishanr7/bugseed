@echo off
title BugSeed Owner Trial 1
py -3 "%~dp0run_trial.py" 1
echo.
if errorlevel 1 echo The trial stopped. See the error above.
pause
