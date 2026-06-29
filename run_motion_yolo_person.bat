@echo off
chcp 65001 >nul
cd /d "%~dp0"

set PYTHON_EXE=python
if exist "%~dp0.venv\Scripts\python.exe" set PYTHON_EXE=%~dp0.venv\Scripts\python.exe
if exist "D:\Anaconda3\envs\yolov11\python.exe" set PYTHON_EXE=D:\Anaconda3\envs\yolov11\python.exe
set CONFIG_FILE=motion_yolo_person_config.json

echo Starting motion gated YOLO person detector...
echo Config: %CD%\%CONFIG_FILE%
echo.

"%PYTHON_EXE%" "%CD%\motion_yolo_person.py" --config "%CD%\%CONFIG_FILE%"

echo.
echo Program exited. Press any key to close this window.
pause >nul
