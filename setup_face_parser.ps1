# CAWForge genuine hair/neck removal — one-time model installer
# Downloads publicly released BiSeNet ResNet18 19-class ONNX weights from
# https://github.com/yakhyo/face-parsing/releases/tag/weights
# Verifies upstream GitHub release SHA-256 before installation.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$python = Join-Path $PSScriptRoot '.face-scan-venv\Scripts\python.exe'
if (!(Test-Path $python)) {
    if (Test-Path (Join-Path $PSScriptRoot 'setup_face_scanner.ps1')) {
        & (Join-Path $PSScriptRoot 'setup_face_scanner.ps1')
        if ($LASTEXITCODE -ne 0) { throw 'Scanner dependency setup failed' }
    } else {
        throw 'Scanner Python environment missing; install setup_face_scanner.ps1 first'
    }
}
& $python -m pip install 'onnxruntime>=1.17,<2'
if ($LASTEXITCODE -ne 0) { throw 'ONNX Runtime installation failed' }

$folder = Join-Path $PSScriptRoot 'assets\models'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$destination = Join-Path $folder 'face_parsing.onnx'
$tmp = Join-Path $folder 'face_parsing.download'
$url = 'https://github.com/yakhyo/face-parsing/releases/download/weights/resnet18.onnx'
$expected = '0d9bd318e46987c3bdbfacae9e2c0f461cae1c6ac6ea6d43bbe541a91727e33f'

if (Test-Path $destination) {
    $existingHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $destination).Hash.ToLowerInvariant()
    if ($existingHash -eq $expected) {
        Write-Host 'Verified compatible model already installed.' -ForegroundColor Green
        exit 0
    }
    throw 'An unknown face_parsing.onnx already exists. Back it up/remove it manually before installing this model.'
}

try {
    Invoke-WebRequest -Uri $url -OutFile $tmp -ErrorAction Stop
    $actual = (Get-FileHash -Algorithm SHA256 -LiteralPath $tmp).Hash.ToLowerInvariant()
    if ($actual -ne $expected) { throw 'Downloaded model SHA-256 differs from the upstream GitHub release. Installation refused.' }
    $env:CAWFORGE_TEST_FACE_MODEL = $tmp
    & $python -c "import os,numpy as np,onnxruntime as ort; s=ort.InferenceSession(os.environ['CAWFORGE_TEST_FACE_MODEL'],providers=['CPUExecutionProvider']); i=s.get_inputs(); assert len(i)==1 and len(i[0].shape)==4 and i[0].shape[1]==3, 'Expected one NCHW RGB input'; y=s.run(None,{i[0].name:np.zeros((1,3,512,512),dtype=np.float32)}); assert len(y)>0 and y[0].ndim==4 and y[0].shape[0]==1 and y[0].shape[1]==19, 'Model runtime output must be NCHW with 19 class channels'; print('Actual verified face parsing output:',y[0].shape)"
    if ($LASTEXITCODE -ne 0) { throw 'ONNX model cannot be loaded by the installed runtime' }
    Move-Item -LiteralPath $tmp -Destination $destination -Force
    Write-Host 'Hair/neck segmentation model installed and verified. Restart CAWForge.' -ForegroundColor Green
} finally {
    Remove-Item -LiteralPath $tmp -ErrorAction SilentlyContinue
}
