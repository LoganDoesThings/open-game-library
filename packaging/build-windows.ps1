param(
    [Parameter(Mandatory = $true)][string]$SdlDll,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$project = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$sdl = (Resolve-Path -LiteralPath $SdlDll).Path
$license = (Resolve-Path -LiteralPath (Join-Path $project "packaging\licenses\windows\SDL2-LICENSE.txt")).Path
if (-not (Test-Path -LiteralPath $sdl -PathType Leaf) -or [IO.Path]::GetFileName($sdl) -ine "SDL2.dll") {
    throw "SdlDll must point to the 64-bit SDL2.dll runtime."
}
if (-not (Test-Path -LiteralPath $license -PathType Leaf)) { throw "SDL2 license file not found." }
if ($sdl.Contains(';')) { throw "The SDL2 path must not contain a semicolon." }
$sdlHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $sdl).Hash.ToLowerInvariant()
if ($sdlHash -ne "b37740a72a7a9706216df9f0134894bb7a850b356fd149398c67d874cbcfacb4") {
    throw "The SDL2 DLL does not match the pinned SDL2 2.32.10 x64 build."
}
$licenseHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $license).Hash.ToLowerInvariant()
if ($licenseHash -ne "97f35b302b361680ec1e891e95d2d52097bb95abff361434916d99dc1305f127") {
    throw "The pinned SDL2 2.32.10 license file has changed."
}

$pythonVersion = (& $Python -c "import sys; print('.'.join(map(str, sys.version_info[:3])))").Trim()
if ($LASTEXITCODE -ne 0 -or $pythonVersion -ne "3.13.17") {
    throw "Python 3.13.17 x64 is required so bundled binaries match the included license inventory."
}
& $Python -c "import sys, struct, tkinter, ssl; assert sys.platform == 'win32' and struct.calcsize('P') == 8, '64-bit Windows Python is required'; assert ssl.OPENSSL_VERSION.startswith('OpenSSL 3.5.9 '), 'OpenSSL 3.5.9 is required'"
if ($LASTEXITCODE -ne 0) { throw "Python or OpenSSL prerequisites failed." }
$pyInstallerVersion = (& $Python -m PyInstaller --version).Trim()
if ($LASTEXITCODE -ne 0 -or $pyInstallerVersion -ne "6.22.3") {
    throw "PyInstaller 6.22.3 is required."
}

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
    $licenseSources = Join-Path $project "packaging\licenses\windows"
    foreach ($file in @(
        "Python-LICENSE.txt",
        "Windows-CRT-LICENSE.txt",
        "OpenSSL-LICENSE.txt",
        "libffi-LICENSE.txt",
        "zlib-LICENSE.txt",
        "SDL2-LICENSE.txt",
        "SOURCES.md"
    )) {
        $source = Join-Path $licenseSources $file
        if (-not (Test-Path -LiteralPath $source -PathType Leaf)) {
            throw "Required upstream license file is missing: $source"
        }
        Copy-Item -LiteralPath $source -Destination $licenses
    }

    $pythonRoot = (& $Python -c "import sys; print(sys.base_prefix)").Trim()
    $tclRoot = Join-Path $pythonRoot "tcl"
    $tclTkLicenses = @(Get-ChildItem -LiteralPath $tclRoot -Recurse -Filter "license.terms" -File -ErrorAction SilentlyContinue)
    if ($tclTkLicenses.Count -eq 0) { throw "Tcl/Tk license.terms were not found in the selected Python installation." }
    foreach ($terms in $tclTkLicenses) {
        $relative = $terms.FullName.Substring($tclRoot.Length).TrimStart([char[]]@('\', '/'))
        $destinationName = ($relative -replace '[\\/]', '-')
        Copy-Item -LiteralPath $terms.FullName -Destination (Join-Path $licenses $destinationName)
    }

    $pyInstallerLicense = (& $Python -c "from importlib.metadata import distribution; d=distribution('pyinstaller'); print(next((str(d.locate_file(f)) for f in (d.files or []) if f.name == 'COPYING.txt'), ''))").Trim()
    if ($LASTEXITCODE -ne 0 -or -not $pyInstallerLicense -or -not (Test-Path -LiteralPath $pyInstallerLicense -PathType Leaf)) {
        throw "PyInstaller COPYING.txt was not found in the installed distribution."
    }
    Copy-Item -LiteralPath $pyInstallerLicense -Destination (Join-Path $licenses "PyInstaller-COPYING.txt")
    @'
Project Savepoint - experimental Windows x86-64 build

Extract the entire ZIP, then run Savepoint.exe. Cores, games and firmware are
not included. Windows compatibility and gameplay require testing. Xbox One
games are not supported by the normal Play button. Project data and logs are
stored under %APPDATA%\open-game-library. Keep independent save backups.

Read the licenses directory before use or redistribution. The CPython Windows
runtime includes Microsoft Distributable Code with additional conditions.
'@ | Set-Content -LiteralPath (Join-Path $bundle "PACKAGE-INFO.txt") -Encoding UTF8
    Compress-Archive -LiteralPath $bundle -DestinationPath $zip
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $zip).Hash.ToLowerInvariant()
    "$hash  $([IO.Path]::GetFileName($zip))" | Set-Content -LiteralPath $checksum -Encoding ASCII
    Write-Host "Built $zip"
    Write-Host "SHA-256: $hash"
} finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
}
