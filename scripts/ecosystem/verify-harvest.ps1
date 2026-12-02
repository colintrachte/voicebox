<#
.SYNOPSIS
  Validate the minimum structure and provenance fields of a generated ecosystem snapshot.
#>
param([Parameter(Mandatory)][string]$SnapshotDirectory)
$ErrorActionPreference = "Stop"

$directory = (Resolve-Path -LiteralPath $SnapshotDirectory).Path
$directoryPrefix = $directory.TrimEnd([System.IO.Path]::DirectorySeparatorChar) + [System.IO.Path]::DirectorySeparatorChar
$manifestPath = Join-Path $directory "manifest.json"
if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) { throw "Missing manifest.json" }
$manifest = Get-Content -LiteralPath $manifestPath -Raw | ConvertFrom-Json

$failures = [System.Collections.Generic.List[string]]::new()
if ($manifest.schema_version -ne 1) { $failures.Add("Unsupported schema_version") }
if ($manifest.upstream -ne "jamiepine/voicebox") { $failures.Add("Unexpected upstream") }
if ($manifest.upstream_head -notmatch '^[0-9a-f]{40}$') { $failures.Add("Invalid upstream_head") }
if (-not $manifest.created_at) { $failures.Add("Missing created_at") }

foreach ($relative in @($manifest.files)) {
  $candidate = [System.IO.Path]::GetFullPath((Join-Path $directory $relative))
  if (-not $candidate.StartsWith($directoryPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    $failures.Add("Manifest path escapes snapshot directory: $relative")
  } elseif (-not (Test-Path -LiteralPath $candidate -PathType Leaf)) {
    $failures.Add("Missing declared file: $relative")
  }
}

if ($failures.Count -gt 0) {
  $failures | ForEach-Object { Write-Error $_ }
  exit 1
}
Write-Host "Snapshot verified: $directory"

