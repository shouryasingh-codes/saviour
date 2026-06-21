param(
    [int]$Port = 7860
)

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$pythonCommand = Get-Command python -ErrorAction SilentlyContinue

if ($pythonCommand) {
    $pythonExe = $pythonCommand.Source
} else {
    $bundledPython = Join-Path $env:USERPROFILE ".cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
    if (-not (Test-Path -LiteralPath $bundledPython)) {
        Write-Error "Python was not found. Install Python 3.11+ or update run.ps1 with its path."
        exit 1
    }
    $pythonExe = $bundledPython
}

& $pythonExe (Join-Path $projectRoot "app.py") --port $Port

