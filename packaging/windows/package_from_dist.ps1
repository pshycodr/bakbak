param(
    [Parameter(Mandatory = $true)]
    [string]$DistDir,

    [Parameter(Mandatory = $true)]
    [string]$OutDir,

    [string]$Version = ""
)

$ErrorActionPreference = "Stop"

$RepoRoot = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$ResolvedDist = Resolve-Path $DistDir
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null
$ResolvedOut = Resolve-Path $OutDir

if ([string]::IsNullOrWhiteSpace($Version)) {
    $VersionFile = Join-Path $ResolvedDist "constants\VERSION"
    if (-not (Test-Path $VersionFile)) {
        throw "Missing VERSION file at $VersionFile"
    }
    $Version = (Get-Content -Raw -Path $VersionFile).Trim()
}

$PortableName = "bakbak-$Version-windows-x86_64"
$StageRoot = Join-Path ([System.IO.Path]::GetTempPath()) $PortableName
if (Test-Path $StageRoot) {
    Remove-Item -Recurse -Force $StageRoot
}
New-Item -ItemType Directory -Force -Path $StageRoot | Out-Null

try {
    Copy-Item -Recurse -Force (Join-Path $ResolvedDist "*") $StageRoot
    Copy-Item -Force (Join-Path $RepoRoot "LICENSE") (Join-Path $StageRoot "LICENSE")
    Copy-Item -Force (Join-Path $RepoRoot "THIRD_PARTY_NOTICES") (Join-Path $StageRoot "THIRD_PARTY_NOTICES")

    $ZipPath = Join-Path $ResolvedOut "$PortableName-portable.zip"
    if (Test-Path $ZipPath) {
        Remove-Item -Force $ZipPath
    }
    Compress-Archive -Path $StageRoot -DestinationPath $ZipPath -CompressionLevel Optimal
}
finally {
    if (Test-Path $StageRoot) {
        Remove-Item -Recurse -Force $StageRoot
    }
}

$IsccCommand = Get-Command iscc -ErrorAction SilentlyContinue
if ($null -ne $IsccCommand) {
    $IsccPath = $IsccCommand.Source
}
else {
    $DefaultIscc = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    if (-not (Test-Path $DefaultIscc)) {
        throw "Inno Setup compiler (ISCC.exe) not found."
    }
    $IsccPath = $DefaultIscc
}

$IssPath = Join-Path $PSScriptRoot "bakbak.iss"
& $IsccPath "/DAppVersion=$Version" "/DDistDir=$ResolvedDist" "/DOutDir=$ResolvedOut" $IssPath
if ($LASTEXITCODE -ne 0) {
    throw "ISCC.exe failed with exit code $LASTEXITCODE"
}

$SetupExe = Join-Path $ResolvedOut "bakbak-$Version-windows-x86_64-setup.exe"
$ZipExe = Join-Path $ResolvedOut "bakbak-$Version-windows-x86_64-portable.zip"
$ChecksumPath = Join-Path $ResolvedOut "SHA256SUMS"
$Lines = foreach ($Artifact in @($ZipExe, $SetupExe)) {
    $Hash = (Get-FileHash -Algorithm SHA256 -Path $Artifact).Hash.ToLowerInvariant()
    $Name = [System.IO.Path]::GetFileName($Artifact)
    "$Hash  $Name"
}
[System.IO.File]::WriteAllLines($ChecksumPath, $Lines, (New-Object System.Text.UTF8Encoding($false)))

Get-ChildItem -Path $ResolvedOut | Format-Table Name, Length
