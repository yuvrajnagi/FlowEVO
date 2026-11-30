@echo off
setlocal
title FlowEvo Local WebUSB Server
echo Starting FlowEvo local server at http://127.0.0.1:8765/ ...
echo (WebUSB requires http://127.0.0.1 or https:// instead of file://)
echo.
python -B "%~dp0tools\evo\serve_site.py" %*
if errorlevel 1 (
  echo.
  echo Could not start the FlowEvo local server.
  echo Make sure Python 3 is installed and available as "python" on PATH.
  pause
)
