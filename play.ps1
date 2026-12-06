# The Last Ninja: Lin-Fen - PowerShell launcher.
#   .\play.ps1            install what is missing, then start the game
#   .\play.ps1 -Test      run the unit tests first, then start the game
#   .\play.ps1 -Check     run setup and tests only (no window)
param(
    [switch]$Test,
    [switch]$Check
)

Set-Location -LiteralPath $PSScriptRoot

# Find a Python 3.10+ interpreter: the Windows "py" launcher first, then "python".
$pythonExe = $null
$pythonPrefix = @()
$candidates = @(
    @{ Exe = "py"; Prefix = @("-3") },
    @{ Exe = "python"; Prefix = @() }
)
foreach ($c in $candidates) {
    if (-not (Get-Command $c.Exe -ErrorAction SilentlyContinue)) { continue }
    $probe = @($c.Prefix) + @("-c", "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)")
    & $c.Exe @probe 2>$null
    if ($LASTEXITCODE -eq 0) {
        $pythonExe = $c.Exe
        $pythonPrefix = @($c.Prefix)
        break
    }
}
if (-not $pythonExe) {
    Write-Host "Python 3.10 or newer was not found. Install it from https://www.python.org/downloads/ and try again." -ForegroundColor Red
    exit 1
}

$launchArgs = @("play.py")
if ($Test) { $launchArgs += "--test" }
if ($Check) { $launchArgs += "--check" }

& $pythonExe @pythonPrefix @launchArgs
exit $LASTEXITCODE
