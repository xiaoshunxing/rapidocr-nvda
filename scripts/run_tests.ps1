param(
    [switch]$Unit,
    [switch]$Engine,
    [switch]$A11y,
    [switch]$I18n,
    [switch]$Sanitize,
    [switch]$Badges,
    [switch]$Package,
    [switch]$All,
    [string]$Python = ''
)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$root = Get-ProjectRoot
if (-not ($Unit -or $Engine -or $A11y -or $I18n -or $Sanitize -or $Badges -or $Package -or $All)) {
    $Unit = $true
}

$venv = Join-Path $root 'dev\venv'
$venvPy = Join-Path $venv 'Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPy)) {
    Write-Host "creating test venv ..."
    $basePython = Resolve-Python -Python $Python
    & $basePython -m venv $venv
    & $venvPy -m pip install -q --disable-pip-version-check -r (Join-Path $root 'requirements-dev.txt')
} elseif (-not (Test-Path -LiteralPath (Join-Path $root 'dev\venv\.deps-installed'))) {
    Write-Host "installing dev dependencies ..."
    & $venvPy -m pip install -q --disable-pip-version-check -r (Join-Path $root 'requirements-dev.txt')
    New-Item -ItemType File -Force -Path (Join-Path $root 'dev\venv\.deps-installed') | Out-Null
}

$env:PYTHONPATH = Join-Path $root 'src'
$env:RAPIDOCR_CONFIG_DIR = Join-Path $root 'dev\test-config'
$env:PYTHONIOENCODING = 'utf-8'
Set-Location $root

$failed = $false

if ($Unit -or $All) {
    Write-Host "=== unit tests ==="
    & $venvPy -m pytest 'tests\unit' -q
    if ($LASTEXITCODE -ne 0) { $failed = $true }
}

if ($Engine -or $All) {
    Write-Host "=== engine matrix tests ==="
    if (Test-Path -LiteralPath 'tests\engine') {
        & $venvPy -m pytest 'tests\engine' -q -s
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    } else {
        Write-Warning "tests\engine not found"
        $failed = $true
    }
}

if ($A11y -or $All) {
    Write-Host "=== accessibility static checks ==="
    & $venvPy (Join-Path $root 'scripts\check_a11y.py')
    if ($LASTEXITCODE -ne 0) { $failed = $true }
}

if ($I18n -or $All) {
    Write-Host "=== i18n checks ==="
    & $venvPy (Join-Path $root 'scripts\check_i18n.py')
    if ($LASTEXITCODE -ne 0) { $failed = $true }
}

if ($Sanitize -or $All) {
    Write-Host "=== sanitization checks ==="
    & $venvPy (Join-Path $root 'scripts\check_sanitize.py')
    if ($LASTEXITCODE -ne 0) { $failed = $true }
}

if ($Badges -or $All) {
    Write-Host "=== dsh badge checks ==="
    & $venvPy (Join-Path $root 'scripts\check_badges.py')
    if ($LASTEXITCODE -ne 0) { $failed = $true }
}

if ($Package -or $All) {
    Write-Host "=== package tests ==="
    $lib = Join-Path $root 'src\globalPlugins\rapidOcr\lib'
    if (Test-Path -LiteralPath $lib) {
        & $venvPy -m pytest 'tests\test_package.py' -q
        if ($LASTEXITCODE -ne 0) { $failed = $true }
    } else {
        Write-Warning "src\globalPlugins\rapidOcr\lib is missing; run scripts\fetch_libs.ps1 first"
        $failed = $true
    }
}

if ($failed) {
    Write-Host "FAILED" -ForegroundColor Red
    exit 1
}
Write-Host "OK: all requested tests passed" -ForegroundColor Green
