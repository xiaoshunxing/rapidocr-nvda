param(
    [string]$AddonPath = '',
    [string]$ConfigDir = '',
    [int]$TimeoutSeconds = 120,
    [string]$NvdaExe = '',
    [string]$Python = ''
)

# Runs NVDA with an isolated configuration directory containing only rapidOcr
# (plus optional consumerTest), triggers the add-on self-test and inspects the
# log.  Never touches %APPDATA%\nvda.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot '_common.ps1')

$root = Get-ProjectRoot
$python = Resolve-Python -Python $Python

if (Get-Process -Name 'nvda' -ErrorAction SilentlyContinue) {
    Write-Warning "NVDA is running. Exit NVDA before running this script (two instances interfere)."
    exit 2
}

if (-not $NvdaExe) {
    $candidates = @()
    if ($env:ProgramFiles) { $candidates += (Join-Path $env:ProgramFiles 'NVDA\nvda.exe') }
    if (${env:ProgramFiles(x86)}) { $candidates += (Join-Path ${env:ProgramFiles(x86)} 'NVDA\nvda.exe') }
    foreach ($candidate in $candidates) {
        if ($candidate -and (Test-Path -LiteralPath $candidate)) { $NvdaExe = $candidate; break }
    }
}
if (-not $NvdaExe -or -not (Test-Path -LiteralPath $NvdaExe)) {
    Write-Error "NVDA executable not found. Pass -NvdaExe <path to nvda.exe>."
}

if (-not $AddonPath) {
    $candidate = Get-ChildItem -LiteralPath (Join-Path $root 'dist') -Filter 'rapidOcr-*.nvda-addon' -ErrorAction SilentlyContinue |
        Where-Object { $_.Name -notmatch '-service\.nvda-addon$' } |
        Sort-Object LastWriteTime -Descending | Select-Object -First 1
    if (-not $candidate) {
        Write-Error "No add-on package found in dist. Run python tools/build_addon.py first."
    }
    $AddonPath = $candidate.FullName
}
if (-not (Test-Path -LiteralPath $AddonPath)) {
    Write-Error "Add-on package not found: $AddonPath"
}

if (-not $ConfigDir) {
    $ConfigDir = Join-Path $root 'dev\nvda-test-config'
}
$ConfigDir = [System.IO.Path]::GetFullPath($ConfigDir)
New-Item -ItemType Directory -Force -Path $ConfigDir | Out-Null
$addonsDir = Join-Path $ConfigDir 'addons'
New-Item -ItemType Directory -Force -Path $addonsDir | Out-Null

$installDir = Join-Path $addonsDir 'rapidOcr'
if (Test-Path -LiteralPath $installDir) { Remove-Item -LiteralPath $installDir -Recurse -Force }
Write-Host "extracting $(Split-Path -Leaf $AddonPath) -> $installDir"
Add-Type -AssemblyName System.IO.Compression.FileSystem
[System.IO.Compression.ZipFile]::ExtractToDirectory($AddonPath, $installDir)

# Optional consumer add-on (cross add-on service API test).
$consumerManifest = Join-Path $root 'tests\consumer_addon\manifest.ini'
if (Test-Path -LiteralPath $consumerManifest) {
    $consumerDir = Join-Path $addonsDir 'consumerTest'
    if (Test-Path -LiteralPath $consumerDir) { Remove-Item -LiteralPath $consumerDir -Recurse -Force }
    Copy-Item -LiteralPath (Join-Path $root 'tests\consumer_addon') -Destination $consumerDir -Recurse -Force
    Write-Host "installed consumerTest add-on"
}

$fixture = Join-Path $root 'dev\fixtures\smoke.png'
if (-not (Test-Path -LiteralPath $fixture)) {
    $fixture = Join-Path $root 'dev\fixtures\mixed.png'
}
if (-not (Test-Path -LiteralPath $fixture)) {
    Write-Host "generating fixtures ..."
    & $python (Join-Path $root 'tools\make_fixtures.py')
    $fixture = Join-Path $root 'dev\fixtures\mixed.png'
}

$logPath = Join-Path $env:TEMP 'nvda.log'
$configLog = Join-Path $ConfigDir 'nvda.log'
Remove-Item -LiteralPath $logPath -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $configLog -Force -ErrorAction SilentlyContinue

$env:RAPIDOCR_NVDA_SELFTEST = '1'
$env:RAPIDOCR_NVDA_SELFTEST_IMAGE = $fixture
$env:RAPIDOCR_CONFIG_DIR = $ConfigDir
[System.IO.File]::WriteAllText(
    (Join-Path $ConfigDir 'rapidocr-selftest.txt'),
    $fixture,
    (New-Object System.Text.UTF8Encoding($false))
)

Write-Host "starting NVDA with isolated config: $ConfigDir"
$process = Start-Process -FilePath $NvdaExe -ArgumentList @('-c', $ConfigDir, '--debug-logging') -PassThru
Write-Host "NVDA PID: $($process.Id)"

$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$marker = $null
while ((Get-Date) -lt $deadline) {
    Start-Sleep -Seconds 2
    if (Test-Path -LiteralPath $logPath) {
        $marker = Select-String -Path $logPath -Pattern 'RAPIDOCR-SELFTEST result=' -ErrorAction SilentlyContinue | Select-Object -Last 1
        if ($marker) { break }
    }
    if ($process.HasExited) { break }
}

if (-not $process.HasExited) {
    Write-Host "stopping NVDA ..."
    Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
    Start-Sleep -Seconds 2
}

if (-not (Test-Path -LiteralPath $logPath)) {
    if (Test-Path -LiteralPath $configLog) { $logPath = $configLog }
    else { Write-Error "NVDA log not found at $logPath" }
}

Write-Host "`n=== self-test markers ==="
Select-String -Path $logPath -Pattern 'RAPIDOCR-SELFTEST|RAPIDOCR-CONSUMER|RAPIDOCR-PANEL' | ForEach-Object { $_.Line }
Write-Host "`n=== errors / tracebacks ==="
$errors = Select-String -Path $logPath -Pattern 'ERROR|Traceback|Exception' -ErrorAction SilentlyContinue |
    Where-Object { $_.Line -notmatch 'RAPIDOCR-SELFTEST result=FAIL' }
if ($errors) {
    $errors | Select-Object -Last 30 | ForEach-Object { $_.Line }
} else {
    Write-Host "(none)"
}

if ($marker -and $marker.Line -match 'result=OK') {
    Write-Host "`nSELFTEST OK" -ForegroundColor Green
    exit 0
}
Write-Host "`nSELFTEST FAILED" -ForegroundColor Red
exit 1
