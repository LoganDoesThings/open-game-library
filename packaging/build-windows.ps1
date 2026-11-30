param(
    [Parameter(Mandatory = $true)][string]$SdlDll,
    [Parameter(Mandatory = $true)][string]$SdlLicense,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$sdl = (Resolve-Path -LiteralPath $SdlDll).Path
$license = (Resolve-Path -LiteralPath $SdlLicense).Path
if (-not (Test-Path -LiteralPath $sdl -PathType Leaf) -or [IO.Path]::GetFileName($sdl) -ine "SDL2.dll") {
    throw "SdlDll must point to the 64-bit SDL2.dll runtime."
}
if (-not (Test-Path -LiteralPath $license -PathType Leaf)) { throw "SDL2 license file not found." }
if ($sdl.Contains(';')) { throw "The SDL2 path must not contain a semicolon." }

& $Python -c "import sys, struct, tkinter; assert sys.platform == 'win32' and struct.calcsize('P') == 8, '64-bit Windows Python is required'; assert sys.version_info >= (3, 10), 'Python 3.10 or later is required'"
if ($LASTEXITCODE -ne 0) { throw "Python prerequisites failed." }
& $Python -m PyInstaller --version
if ($LASTEXITCODE -ne 0) { throw "Install PyInstaller into the selected Python environment first." }

$dist = Join-Path $project "dist"
$zip = Join-Path $dist "Project-Savepoint-windows-x86_64.zip"
$checksum = Join-Path $dist "Project-Savepoint-windows-x86_64.sha256"
if ((Test-Path -LiteralPath $zip) -or (Test-Path -LiteralPath $checksum)) {
    throw "Windows output already exists in dist; move it aside before building."
}
$temp = Join-Path ([IO.Path]::GetTempPath()) ("savepoint-build-" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $temp, $dist -Force | Out-Null
try {
    & $Python -m PyInstaller --noconfirm --clean --onedir --name Savepoint `
        --distpath (Join-Path $temp "dist") --workpath (Join-Path $temp "work") `
        --specpath $temp --add-binary "${sdl};." (Join-Path $project "launcher.py")
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }
    $bundle = Join-Path $temp "dist\Savepoint"
    if (-not (Test-Path -LiteralPath (Join-Path $bundle "Savepoint.exe"))) { throw "Executable missing from build." }
    foreach ($file in @("README.md", "ROADMAP.md", "LICENSE", "THIRD-PARTY-NOTICES.md")) {
        Copy-Item -LiteralPath (Join-Path $project $file) -Destination $bundle
    }
    Copy-Item -LiteralPath (Join-Path $project "docs") -Destination $bundle -Recurse
    Copy-Item -LiteralPath (Join-Path $project "assets") -Destination $bundle -Recurse
    $licenses = Join-Path $bundle "licenses"
    New-Item -ItemType Directory -Path $licenses | Out-Null
    Copy-Item -LiteralPath $license -Destination (Join-Path $licenses "SDL2-LICENSE.txt")
    @'
Project Savepoint - experimental Windows x86-64 build

Extract the entire ZIP, then run Savepoint.exe. Cores, games and firmware are
not included. Windows compatibility and gameplay require testing. Xbox One
games are not supported by the normal Play button. Project data and logs are
stored under %APPDATA%\open-game-library. Keep independent save backups.
'@ | Set-Content -LiteralPath (Join-Path $bundle "PACKAGE-INFO.txt") -Encoding UTF8
    Compress-Archive -LiteralPath $bundle -DestinationPath $zip
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLowerInvariant()
    "$hash  $([IO.Path]::GetFileName($zip))" | Set-Content -LiteralPath $checksum -Encoding ASCII
    Write-Host "Built $zip"
    Write-Host "SHA-256: $hash"
} finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
