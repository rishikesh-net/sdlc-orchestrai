[CmdletBinding()]
param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$ScriptArgs
)

$python = $null
if (Get-Command python -ErrorAction SilentlyContinue) {
    try {
        & python -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $python = "python" }
    } catch {}
}

if (-not $python -and (Get-Command python3 -ErrorAction SilentlyContinue)) {
    try {
        & python3 -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $python = "python3" }
    } catch {}
}

if (-not $python -and (Get-Command py -ErrorAction SilentlyContinue)) {
    try {
        & py -3 -c "import sys" 2>$null
        if ($LASTEXITCODE -eq 0) { $python = "py"; $pyPrefix = @("-3") }
    } catch {}
}

if (-not $python -and (Test-Path "$env:LOCALAPPDATA\Python\bin\python.exe")) {
    $python = "$env:LOCALAPPDATA\Python\bin\python.exe"
}

if (-not $python) {
    $candidates = @()
    foreach ($ver in @("315", "314", "313", "312", "311", "310", "39")) {
        $candidates += "$env:LOCALAPPDATA\Programs\Python\Python$ver\python.exe"
        $candidates += "$env:ProgramFiles\Python$ver\python.exe"
    }
    foreach ($cand in $candidates) {
        if (Test-Path $cand) {
            $python = $cand
            break
        }
    }
}

if (-not $python) {
    Write-Error "Python 3 is required to run sdlc. Please install Python 3."
    exit 1
}

$scriptPath = Join-Path $PSScriptRoot "sdlc.py"
if ($pyPrefix) {
    & $python @pyPrefix $scriptPath @ScriptArgs
} else {
    & $python $scriptPath @ScriptArgs
}
exit $LASTEXITCODE
