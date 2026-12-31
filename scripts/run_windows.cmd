@echo off
setlocal
cd /d "%~dp0.."
if exist ".venv\Scripts\python.exe" goto environment_ready
py -3.12 -c "import sys" >nul 2>&1
if errorlevel 1 goto no_python
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if errorlevel 1 goto failed
:environment_ready
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m unittest discover -s scripts/tests -v
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m src.run
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m src.train
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m src.package_results
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m scripts.check_submission
if errorlevel 1 goto failed
echo Completed. Open reports\PM25_Report.pdf and presentation\PM25_Presentation.pptx.
pause
exit /b 0
:no_python
echo Install Python 3.12 with the Windows Python launcher.
pause
exit /b 1
:failed
echo A command failed. Later steps have stopped.
pause
exit /b 1
