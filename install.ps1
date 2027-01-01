[CmdletBinding()]
param(
    [string]$Version = $env:FDC_VERSION,
    [string]$InstallDir = $env:FDC_INSTALL_DIR,
    [string[]]$Components = @(),
    [string]$Backends = $env:FDC_BACKENDS,
    [string]$CoreSha256 = $env:FDC_CORE_SHA256,
    [string]$Mirror = $env:FDC_MIRROR,
    [switch]$DryRun
)

& {
    Set-StrictMode -Version Latest
    $ErrorActionPreference = 'Stop'

    if (-not $Version) { $Version = 'latest' }
    if (-not $Backends) { $Backends = 'auto' }
    if ($Backends -match '\s' -or $Backends -match '^,|,$|,,') {
        throw "Invalid -Backends specification: '$Backends'."
    }
    if ($CoreSha256) {
        if ($CoreSha256 -cnotmatch '\A[0-9a-fA-F]{64}\z') {
            throw '-CoreSha256 must be a 64-character hex SHA-256 digest.'
        }
        $CoreSha256 = $CoreSha256.ToLowerInvariant()
    }
    if (-not $Mirror) { $Mirror = 'https://github.com/0markill/fdc-cli/releases' }
    if (-not $InstallDir) { $InstallDir = Join-Path $env:LOCALAPPDATA 'fdc\bin' }
    $InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir)

    $architecture = $env:PROCESSOR_ARCHITEW6432
    if (-not $architecture) { $architecture = $env:PROCESSOR_ARCHITECTURE }
    if ($env:OS -ne 'Windows_NT' -or $architecture -ne 'AMD64') {
        throw "No FDC release for this Windows architecture ($architecture)."
    }
    $target = 'x86_64-pc-windows-msvc'
    $core = "fdc-$target.zip"

    $Mirror = $Mirror.TrimEnd('/')
    $uri = $null
    if (-not [Uri]::TryCreate($Mirror, [UriKind]::Absolute, [ref]$uri) -or
        $uri.Scheme -notin 'http', 'https' -or -not $uri.Host -or $uri.Query -or $uri.Fragment -or
        $Mirror -match '\s') {
        throw 'Mirror must be an HTTP or HTTPS base URL.'
    }

    if ($Version -ceq 'latest') {
        $download = "$Mirror/latest/download"
    } elseif ($Version -cmatch '\Av(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\z') {
        $download = "$Mirror/download/$Version"
    } else {
        throw 'Version must be latest or vX.Y.Z.'
    }

    $selected = @()
    if ($Components) {
        foreach ($component in ($Components -split ',')) {
            if ($component -cnotin 'gateway', 'relay', 'host', 'adapter-tools') {
                throw "Unknown component: '$component'."
            }
            if ($component -in $selected) { throw "Duplicate component: $component." }
            $selected += $component
        }
    }

    if ($DryRun) {
        Write-Output "Install directory: $InstallDir"
        Write-Output "Download: $download/SHA256SUMS", "Download: $download/$core"
        foreach ($component in $selected) {
            Write-Output "Download: $download/fdc-$component-$target.zip"
        }
        if ('host' -in $selected -and $Backends -cne 'none') {
            Write-Output "Run: $(Join-Path $InstallDir 'fdc.exe') host install-backends --backends $Backends"
        }
        return
    }

    Add-Type -AssemblyName System.IO.Compression.FileSystem

    function Get-ReleaseFile([string]$Asset) {
        $file = Join-Path $work $Asset
        Invoke-WebRequest -UseBasicParsing -Uri "$download/$Asset" -OutFile $file
        return $file
    }

    function Expand-VerifiedRelease([string]$Asset, [string]$Destination) {
        $matchesForAsset = @(
            foreach ($line in $checksums) {
                if ($line -cmatch '^\s*(\S+)\s+\*?(\S+)(?:\s|$)' -and $Matches[2] -ceq $Asset) {
                    $checksum = $Matches[1]
                    if ($line -cnotmatch '\A[0-9a-fA-F]{64}\s+\*?\S+\z') {
                        throw "Malformed checksum for $Asset."
                    }
                    $checksum
                }
            }
        )
        if ($matchesForAsset.Count -ne 1) { throw "Expected one checksum for $Asset." }
        $file = Get-ReleaseFile $Asset
        if ((Get-FileHash -LiteralPath $file -Algorithm SHA256).Hash -ne $matchesForAsset[0]) {
            throw "SHA-256 mismatch for $Asset."
        }

        $archive = [IO.Compression.ZipFile]::OpenRead($file)
        try {
            $seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
            foreach ($entry in $archive.Entries) {
                $name = $entry.FullName
                $directory = $name.EndsWith('/')
                if ($name.StartsWith('./')) { $name = $name.Substring(2) }
                if ($directory -and $name) { $name = $name.Substring(0, $name.Length - 1) }
                $attributes = $entry.ExternalAttributes
                $type = ($attributes -shr 16) -band 0xF000
                if (($attributes -band 0x400) -or
                    ($type -ne 0 -and $type -ne $(if ($directory) { 0x4000 } else { 0x8000 }))) {
                    throw "Unsafe archive entry in ${Asset}: $($entry.FullName)."
                }
                if ($directory -and $entry.FullName -eq './') { continue }
                if ($name -cnotmatch '\A[A-Za-z0-9_.+-]+(/[A-Za-z0-9_.+-]+)*\z' -or
                    $name -match '\.(?:/|$)|(?:^|/)(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?:[./]|$)' -or
                    -not $seen.Add($name)) {
                    throw "Unsafe archive path in ${Asset}: $($entry.FullName)."
                }
            }

            $null = [IO.Directory]::CreateDirectory($Destination)
            foreach ($entry in $archive.Entries) {
                if ($entry.FullName -eq './') { continue }
                $output = Join-Path $Destination $entry.FullName
                if ($entry.FullName.EndsWith('/')) {
                    $null = [IO.Directory]::CreateDirectory($output)
                } else {
                    $null = [IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($output))
                    [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $output, $false)
                }
            }
        } finally {
            $archive.Dispose()
        }
    }

    function Assert-InstallEntry([string]$EntryPath, [bool]$Directory) {
        $existing = Get-Item -LiteralPath $EntryPath -Force -ErrorAction SilentlyContinue
        if ($existing -and (($existing.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            ($existing.PSIsContainer -ne $Directory))) {
            throw "Unexpected file type at $EntryPath."
        }
    }

    function Add-FdcToPath([string]$Current, [string]$Directory) {
        $candidate = $Directory.TrimEnd('\')
        foreach ($entry in ($Current -split ';')) {
            $expanded = [Environment]::ExpandEnvironmentVariables($entry.Trim().Trim('"'))
            if ($expanded.TrimEnd('\') -eq $candidate) { return $Current }
        }
        if (-not $Current) { return $Directory }
        return "$($Current.TrimEnd(';'));$Directory"
    }

    $work = Join-Path ([IO.Path]::GetTempPath()) ("fdc-download-" + [Guid]::NewGuid().ToString('N'))
    $null = [IO.Directory]::CreateDirectory($work)
    $lock = $null
    $stage = $null
    $moved = [Collections.Generic.List[string]]::new()
    $replaced = [Collections.Generic.List[string]]::new()
    $committed = $false
    try {
        $checksums = Get-Content -LiteralPath (Get-ReleaseFile 'SHA256SUMS')
        $coreDir = Join-Path $work 'core'
        Expand-VerifiedRelease $core $coreDir
        if ($CoreSha256) {
            $actualCore = (Get-FileHash -LiteralPath (Join-Path $work $core) -Algorithm SHA256).Hash.ToLowerInvariant()
            if ($actualCore -cne $CoreSha256) {
                throw "Pinned -CoreSha256 mismatch for $core."
            }
        }
        $exe = Get-Item -LiteralPath (Join-Path $coreDir 'fdc.exe') -ErrorAction SilentlyContinue
        if (-not $exe -or $exe.PSIsContainer -or $exe.Length -eq 0) {
            throw 'Archive is missing fdc.exe.'
        }
        if (-not [IO.Directory]::Exists((Join-Path $coreDir 'plugins'))) {
            throw 'Archive is missing plugins/.'
        }
        $entries = @('plugins')
        $executables = [ordered]@{}
        foreach ($component in $selected) {
            $sourceDir = Join-Path $work $component
            Expand-VerifiedRelease "fdc-$component-$target.zip" $sourceDir
            $entries += "components\$component"
            if ($component -in 'gateway', 'relay') {
                $name = "fdc-$component.exe"
                $binary = Get-Item -LiteralPath (Join-Path $sourceDir $name) -ErrorAction SilentlyContinue
                if (-not $binary -or $binary.PSIsContainer -or $binary.Length -eq 0) {
                    throw "Archive is missing $name."
                }
                $executables[$name] = $binary.FullName
            }
        }
        $executables['fdc.exe'] = $exe.FullName

        if ($InstallDir.TrimEnd('\') -eq [IO.Path]::GetPathRoot($InstallDir).TrimEnd('\') -or
            $InstallDir.Contains(';')) { throw 'Invalid install directory.' }
        Assert-InstallEntry $InstallDir $true
        $null = [IO.Directory]::CreateDirectory($InstallDir)
        $lock = [IO.File]::Open((Join-Path $InstallDir '.fdc-install.lock'),
            [IO.FileMode]::OpenOrCreate, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
        $stage = Join-Path $InstallDir ('.fdc-stage-' + [Guid]::NewGuid().ToString('N'))
        $incoming = Join-Path $stage 'new'
        $backup = Join-Path $stage 'backup'
        $null = [IO.Directory]::CreateDirectory($incoming)
        $null = [IO.Directory]::CreateDirectory($backup)
        if ($selected.Count -gt 0) {
            $componentDir = Join-Path $InstallDir 'components'
            Assert-InstallEntry $componentDir $true
            foreach ($dir in @($incoming, $backup)) {
                $null = [IO.Directory]::CreateDirectory((Join-Path $dir 'components'))
            }
        }
        foreach ($entry in $entries) {
            Assert-InstallEntry (Join-Path $InstallDir $entry) $true
            $source = if ($entry -eq 'plugins') { Join-Path $coreDir $entry } else {
                Join-Path $work (Split-Path $entry -Leaf)
            }
            Copy-Item -LiteralPath $source -Destination (Join-Path $incoming $entry) -Recurse
        }
        foreach ($name in $executables.Keys) {
            Assert-InstallEntry (Join-Path $InstallDir $name) $false
            [IO.File]::Copy($executables[$name], (Join-Path $incoming $name))
        }
        if ($selected.Count -gt 0) { $null = [IO.Directory]::CreateDirectory($componentDir) }
        foreach ($entry in $entries) {
            $destination = Join-Path $InstallDir $entry
            if ([IO.Directory]::Exists($destination)) {
                [IO.Directory]::Move($destination, (Join-Path $backup $entry))
            }
            $moved.Add($entry)
            [IO.Directory]::Move((Join-Path $incoming $entry), $destination)
        }
        foreach ($name in $executables.Keys) {
            $nextExe = Join-Path $incoming $name
            $executable = Join-Path $InstallDir $name
            $replaced.Add($name)
            if ([IO.File]::Exists($executable)) {
                [IO.File]::Replace($nextExe, $executable, (Join-Path $backup $name))
            } else {
                [IO.File]::Move($nextExe, $executable)
            }
        }
        $committed = $true

        $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
        $newUserPath = Add-FdcToPath $userPath $InstallDir
        if ($newUserPath -cne $userPath) {
            [Environment]::SetEnvironmentVariable('Path', $newUserPath, 'User')
        }
        $env:Path = Add-FdcToPath $env:Path $InstallDir
    } finally {
        $keepStage = $false
        try {
            if (-not $committed) {
                foreach ($name in $replaced) {
                    $executable = Join-Path $InstallDir $name
                    $saved = Join-Path $backup $name
                    try {
                        if ([IO.File]::Exists($saved)) {
                            [IO.File]::Delete($executable)
                            [IO.File]::Move($saved, $executable)
                        } elseif (-not [IO.File]::Exists((Join-Path $incoming $name))) {
                            [IO.File]::Delete($executable)
                        }
                    } catch {
                        $keepStage = $true
                        Write-Warning "Could not restore $executable. Check $backup."
                    }
                }
                foreach ($entry in $moved) {
                    $destination = Join-Path $InstallDir $entry
                    $saved = Join-Path $backup $entry
                    try {
                        if ([IO.Directory]::Exists($destination)) {
                            [IO.Directory]::Delete($destination, $true)
                        }
                        if ([IO.Directory]::Exists($saved)) {
                            [IO.Directory]::Move($saved, $destination)
                        }
                    } catch {
                        $keepStage = $true
                        Write-Warning "Could not restore $destination. Check $backup."
                    }
                }
            }
            if ($stage -and -not $keepStage -and [IO.Directory]::Exists($stage)) {
                [IO.Directory]::Delete($stage, $true)
            }
        } finally {
            if ($lock) { $lock.Dispose() }
            [IO.Directory]::Delete($work, $true)
        }
    }

    Write-Output "Installed FDC in $InstallDir"
    if ('host' -in $selected -and $Backends -cne 'none') {
        $fdcExe = Join-Path $InstallDir 'fdc.exe'
        & $fdcExe host install-backends --help *> $null
        if ($LASTEXITCODE -eq 0) {
            Write-Output "Configuring backends ($Backends)..."
            & $fdcExe host install-backends --backends $Backends --release-url $download
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Backend installation did not complete; run: $fdcExe doctor --backends"
            }
        }
    }
    Write-Output 'fdc --version', 'fdc integrations detect', 'fdc update --check'
}
