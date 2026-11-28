# Shared helpers for the PowerShell build and test scripts.
# Dot-source this file: . (Join-Path $PSScriptRoot '_common.ps1')

$ErrorActionPreference = 'Stop'

function Get-ProjectRoot {
    return (Split-Path -Parent $PSScriptRoot)
}

function Resolve-Python {
    <#
    .SYNOPSIS
    Return a Python 3.13 executable path.

    Order: explicit -Python argument, dev\venv, py -3.13, python.
    #>
    param([string]$Python = '')

    if ($Python) {
        $resolved = Get-Command $Python -ErrorAction SilentlyContinue
        if ($resolved) { return $resolved.Source }
        if (Test-Path -LiteralPath $Python) { return (Resolve-Path -LiteralPath $Python).Path }
        throw "Python executable not found: $Python"
    }

    $venv = Join-Path (Get-ProjectRoot) 'dev\venv\Scripts\python.exe'
    if (Test-Path -LiteralPath $venv) { return $venv }

    $py = Get-Command py -ErrorAction SilentlyContinue
    if ($py) {
        $out = & $py.Source -3.13 -c "import sys; print(sys.executable)" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out) { return $out.Trim() }
    }

    $python = Get-Command python -ErrorAction SilentlyContinue
    if ($python) {
        $out = & $python.Source -c "import sys; print(sys.version_info[:2] == (3, 13))" 2>$null
        if ($LASTEXITCODE -eq 0 -and $out -and $out.Trim() -eq 'True') {
            return $python.Source
        }
    }

    throw "Python 3.13 (x64) was not found. Install it or pass -Python <path>."
}

function Invoke-Checked {
    param(
        [Parameter(Mandatory = $true)][string]$FilePath,
        [string[]]$Arguments = @()
    )
    & $FilePath @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "command failed (exit $LASTEXITCODE): $FilePath $($Arguments -join ' ')"
    }
}
