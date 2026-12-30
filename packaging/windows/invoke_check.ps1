param(
    [Parameter(Mandatory = $true)]
    [string]$ExePath,

    [Parameter(Mandatory = $true)]
    [string]$Arguments,

    [string]$ExpectedText = "",

    [int]$TimeoutSeconds = 120
)

$ErrorActionPreference = "Stop"

$stdoutFile = [System.IO.Path]::GetTempFileName()
$stderrFile = [System.IO.Path]::GetTempFileName()
try {
    $proc = Start-Process -FilePath $ExePath -ArgumentList $Arguments -PassThru -NoNewWindow -RedirectStandardOutput $stdoutFile -RedirectStandardError $stderrFile
    if (-not $proc.WaitForExit($TimeoutSeconds * 1000)) {
        & taskkill /F /T /PID $proc.Id 2>$null | Out-Null
        throw "$ExePath $Arguments timed out after ${TimeoutSeconds}s"
    }
    $stdout = if (Test-Path $stdoutFile) { Get-Content -Raw -Path $stdoutFile } else { "" }
    $stderr = if (Test-Path $stderrFile) { Get-Content -Raw -Path $stderrFile } else { "" }
    if ($stdout) { Write-Host $stdout.TrimEnd() }
    if ($stderr) { Write-Host $stderr.TrimEnd() }
    if ($proc.ExitCode -ne 0) {
        throw "$ExePath $Arguments failed with exit code $($proc.ExitCode)"
    }
    if ($ExpectedText -and (-not $stdout -or -not $stdout.Contains($ExpectedText))) {
        throw "$ExePath $Arguments did not output expected text '$ExpectedText'"
    }
}
finally {
    Remove-Item -Force -ErrorAction SilentlyContinue $stdoutFile, $stderrFile
}
