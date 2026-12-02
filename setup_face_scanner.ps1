# Installs CAWForge face scanner dependencies into a local virtual environment.
# Run once in the folder containing CAWForge_Studio_Windows.exe.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (!(Test-Path '.\face_template_scan.py')) { throw 'face_template_scan.py missing; extract entire CAWForge ZIP first.' }
if (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3 -m venv .face-scan-venv
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    & python -m venv .face-scan-venv
} else {
    throw 'Python 3 is required. Install Python 3 from python.org, then rerun.'
}
if ($LASTEXITCODE -ne 0) { throw 'Virtual environment creation failed.' }
$python = Join-Path $PSScriptRoot '.face-scan-venv\Scripts\python.exe'
& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'pip update failed.' }
& $python -m pip install 'numpy>=1.24,<2.3' 'Pillow>=10,<14' 'opencv-python-headless==4.11.0.86'
if ($LASTEXITCODE -ne 0) { throw 'Face-scanner dependency installation failed.' }
& $python -c 'import numpy, PIL, cv2; assert callable(getattr(cv2, "CascadeClassifier", None)), "OpenCV CascadeClassifier unavailable"; print("CAWForge face scanner ready:", cv2.__version__)'
if ($LASTEXITCODE -ne 0) { throw 'Face-scanner import test failed.' }
Write-Host 'Face Scanner is ready. Launch CAWForge and select an installed template.' -ForegroundColor Green
