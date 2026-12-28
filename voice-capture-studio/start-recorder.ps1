param(
    [Parameter(Mandatory = $true)]
    [string]$DataDir,
    [int]$Port = 8787,
    [switch]$Open
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$py = $null
$pyPrefix = @()

if ($env:VOICE_PYTHON -and (Test-Path $env:VOICE_PYTHON)) {
    $py = $env:VOICE_PYTHON
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    $py = (Get-Command py).Source
    $pyPrefix = @('-3')
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $py = (Get-Command python).Source
} elseif (Get-Command python3 -ErrorAction SilentlyContinue) {
    $py = (Get-Command python3).Source
}

if (-not $py) { throw 'Python 3 not found. Install Python or set VOICE_PYTHON to python.exe.' }

$argsList = @(
    (Join-Path $root 'server\record_voice_server.py'),
    '--data-dir', $DataDir,
    '--port', $Port
)
if ($Open) { $argsList += '--open' }
& $py @pyPrefix @argsList
