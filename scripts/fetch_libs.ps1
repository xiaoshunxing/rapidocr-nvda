# Fetch and unpack the pinned cp313/win_amd64 runtime wheels into the add-on
# vendored library directory.
#
# Usage:
#   powershell -ExecutionPolicy Bypass -File scripts\fetch_libs.ps1
#   powershell -ExecutionPolicy Bypass -File scripts\fetch_libs.ps1 -Python <python.exe>
#
# The wheel set comes from requirements-runtime.txt. NVDA 2026.1+ ships
# 64-bit CPython 3.13, so cp313/win_amd64 is the only target.
param(
    [string]$WheelDir = '',
    [string]$Python = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$project = Get-ProjectRoot
if (-not $WheelDir) { $WheelDir = Join-Path $project 'dev\wheels' }
$lib = Join-Path $project 'src\globalPlugins\rapidOcr\lib'
$requirements = Join-Path $project 'requirements-runtime.txt'

if (-not (Test-Path -LiteralPath $requirements)) {
    throw "missing requirements file: $requirements"
}

$python = Resolve-Python -Python $Python
Write-Host "python: $python"

$packages = Get-Content -LiteralPath $requirements |
    Where-Object { $_ -match '\S' -and $_ -notmatch '^\s*#' } |
    ForEach-Object { $_.Trim() }

New-Item -ItemType Directory -Force -Path $WheelDir | Out-Null
Write-Host "downloading wheels for CPython 3.13 / win_amd64 ..."
Invoke-Checked -FilePath $python -Arguments (@(
    '-m', 'pip', 'download', '--no-deps', '--only-binary=:all:',
    '--python-version', '3.13', '--platform', 'win_amd64',
    '--dest', $WheelDir
) + $packages)

if (Test-Path -LiteralPath $lib) { Remove-Item -LiteralPath $lib -Recurse -Force }
New-Item -ItemType Directory -Force -Path $lib | Out-Null

foreach ($wheel in Get-ChildItem -LiteralPath $WheelDir -Filter *.whl) {
    $zip = Join-Path $WheelDir ($wheel.Name + '.zip')
    Copy-Item -LiteralPath $wheel.FullName -Destination $zip -Force
    Expand-Archive -LiteralPath $zip -DestinationPath $lib -Force
    Remove-Item -LiteralPath $zip -Force
}
Write-Host "unpacked into $lib"

# Prune files that are never needed at runtime (saves ~50 MB unpacked).
$removeDirs = @(
    'numpy\_core\include', 'numpy\f2py', 'numpy\distutils', 'numpy\array_api_tests',
    'numpy\tests', 'numpy\_core\tests', 'numpy\random\tests', 'numpy\ma\tests',
    'numpy\polynomial\tests', 'numpy\fft\tests', 'numpy\linalg\tests', 'numpy\lib\tests',
    'numpy\testing\tests', 'numpy\typing\tests', 'numpy\matlib\tests',
    'onnxruntime\tools', 'onnxruntime\transformers', 'onnxruntime\quantization',
    'onnxruntime\backend', 'onnxruntime\datasets',
    'shapely\tests', 'PIL\tests', 'rapidocr\tests'
)
foreach ($relative in $removeDirs) {
    $path = Join-Path $lib $relative
    if (Test-Path -LiteralPath $path) { Remove-Item -LiteralPath $path -Recurse -Force }
}
Get-ChildItem -LiteralPath $lib -Recurse -Directory -ErrorAction SilentlyContinue |
    Where-Object { $_.Name -in @('__pycache__') } |
    ForEach-Object { Remove-Item -LiteralPath $_.FullName -Recurse -Force -ErrorAction SilentlyContinue }

# OpenCV's video I/O FFmpeg DLL is unnecessary for OCR (imdecode/imencode only).
Get-ChildItem -LiteralPath $lib -Recurse -Filter 'opencv_videoio_ffmpeg*.dll' -ErrorAction SilentlyContinue |
    ForEach-Object { Write-Host "prune $($_.Name)"; Remove-Item -LiteralPath $_.FullName -Force }

# Drop rapidocr's bundled default models: models are managed by the add-on.
$modelsDir = Join-Path $lib 'rapidocr\models'
if (Test-Path -LiteralPath $modelsDir) {
    Get-ChildItem -LiteralPath $modelsDir -Filter '*.onnx' | ForEach-Object {
        Write-Host "prune model $($_.Name)"
        Remove-Item -LiteralPath $_.FullName -Force
    }
}

$size = (Get-ChildItem -LiteralPath $lib -Recurse -File | Measure-Object Length -Sum).Sum
Write-Host ("vendored lib size: {0:N1} MiB" -f ($size / 1MB))

Write-Host "smoke import ..."
$env:PYTHONPATH = $lib
Invoke-Checked -FilePath $python -Arguments @(
    '-c',
    "import sys; sys.path.insert(0, r'$lib'); import numpy, onnxruntime, cv2, rapidocr; print('numpy', numpy.__version__); print('ort', onnxruntime.__version__); print('cv2', cv2.__version__); print('rapidocr', getattr(rapidocr, '__version__', '?'))"
)
Write-Host "OK"
