@echo off
setlocal
cd /d "%~dp0"
echo CAWForge - Install Hair and Neck Removal
echo This downloads the 19-class face-parsing model, checks its SHA-256,
echo and installs ONNX Runtime into the local face-scanner environment.
echo.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_face_parser.ps1"
if errorlevel 1 (
 echo.
 echo Model installation FAILED. See the message above.
 pause
 exit /b 1
)
echo.
echo Model installation complete. Restart CAWForge.
pause
