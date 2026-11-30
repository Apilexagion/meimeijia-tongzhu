[CmdletBinding()]
param(
    [string]$OutputDirectory,
    [switch]$Mobile,
    [switch]$Mvp
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$python = Join-Path $repo 'backend/.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) { throw ('Missing repository virtualenv: ' + $python) }
$node = (Get-Command node -ErrorAction Stop).Source
$serverScript = Join-Path $PSScriptRoot 'server.py'
$e2eScript = Join-Path $PSScriptRoot 'e2e.cjs'
if (-not $OutputDirectory) { $OutputDirectory = Join-Path ([IO.Path]::GetTempPath()) ('tongzhu-e2e-' + [guid]::NewGuid().ToString('N')) }
New-Item -ItemType Directory -Force -Path $OutputDirectory | Out-Null
$OutputDirectory = (Resolve-Path $OutputDirectory).Path
if ($OutputDirectory.Equals($repo, [StringComparison]::OrdinalIgnoreCase) -or $OutputDirectory.StartsWith($repo + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) { throw 'QA output must be outside the Git repository' }
$serverStdout = Join-Path $OutputDirectory 'server.stdout.log'
$serverStderr = Join-Path $OutputDirectory 'server.stderr.log'
$server = $null
$savedEnvironment = @{}
foreach ($name in @('QA_BASE_URL','QA_OUTPUT_DIR','QA_MOBILE','QA_EXTENSION','PYTHONDONTWRITEBYTECODE')) { $savedEnvironment[$name] = [Environment]::GetEnvironmentVariable($name, 'Process') }
try {
    $env:PYTHONDONTWRITEBYTECODE = '1'
    if ($Mvp) { $env:QA_EXTENSION = './mvp-knowledge.cjs,./mvp-operations.cjs,./mvp-lifecycle.cjs' }
    $server = Start-Process -FilePath $python -ArgumentList @('-B', ('"' + $serverScript + '"')) -WorkingDirectory $repo -WindowStyle Hidden -RedirectStandardOutput $serverStdout -RedirectStandardError $serverStderr -PassThru
    $metadata = $null
    for ($i = 0; $i -lt 120 -and -not $metadata; $i++) {
        Start-Sleep -Milliseconds 100
        $server.Refresh()
        if ($server.HasExited) { throw ('QA server exited; see ' + $serverStderr) }
        $first = Get-Content -LiteralPath $serverStdout -TotalCount 1 -ErrorAction SilentlyContinue
        if ($first) { $metadata = $first | ConvertFrom-Json }
    }
    if (-not $metadata.url) { throw 'QA server did not publish its URL' }
    $healthy = $false
    for ($i = 0; $i -lt 50 -and -not $healthy; $i++) {
        try { Invoke-WebRequest -UseBasicParsing ($metadata.url + '/health/ready') -TimeoutSec 1 | Out-Null; $healthy = $true }
        catch { Start-Sleep -Milliseconds 100 }
    }
    if (-not $healthy) { throw 'QA server did not become ready' }
    $env:QA_BASE_URL = $metadata.url
    $env:QA_OUTPUT_DIR = $OutputDirectory
    $nodeArguments = @($e2eScript, ('--base-url=' + $metadata.url))
    if ($Mobile) { $nodeArguments += '--mobile'; $env:QA_MOBILE = '1' } else { $env:QA_MOBILE = '0' }
    & $node @nodeArguments
    if ($LASTEXITCODE) { throw ('E2E exited with code ' + $LASTEXITCODE + '; output: ' + $OutputDirectory) }
    Write-Output (ConvertTo-Json @{url=$metadata.url; pid=$server.Id; output=$OutputDirectory; mobile=[bool]$Mobile} -Compress)
} finally {
    foreach ($name in $savedEnvironment.Keys) { [Environment]::SetEnvironmentVariable($name, $savedEnvironment[$name], 'Process') }
    if ($server) {
        $server.Refresh()
        if (-not $server.HasExited) { Stop-Process -Id $server.Id -Force -ErrorAction SilentlyContinue; $server.WaitForExit(5000) | Out-Null }
    }
}
