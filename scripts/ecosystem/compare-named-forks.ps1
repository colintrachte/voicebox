<#
.SYNOPSIS
  Compare the three approved reference forks to current Voicebox upstream.
.DESCRIPTION
  Read-only. Uses GitHub's public REST API without requiring a login. Writes JSON only when
  -OutputDirectory is set.
#>
param(
  [string]$Upstream = "jamiepine/voicebox",
  [string]$Base = "main",
  [string]$OutputDirectory
)
$ErrorActionPreference = "Stop"

$headers = @{
  Accept = "application/vnd.github+json"
  "User-Agent" = "voicebox-ecosystem-research"
  "X-GitHub-Api-Version" = "2022-11-28"
}

$forks = @(
  @{ repository = "voicebox-ai/voicebox"; owner = "voicebox-ai"; branch = "main" },
  @{ repository = "syntax-syndicate/voicebox-voice-cloning"; owner = "syntax-syndicate"; branch = "main" },
  @{ repository = "ChristianLempa/voicebox"; owner = "ChristianLempa"; branch = "main" }
)

$results = foreach ($fork in $forks) {
  $head = "$($fork.owner):$($fork.branch)"
  $encodedHead = [uri]::EscapeDataString($head)
  $uri = "https://api.github.com/repos/$Upstream/compare/$Base...$encodedHead"
  $comparison = (Invoke-WebRequest -Uri $uri -Headers $headers).Content | ConvertFrom-Json
  [pscustomobject]@{
    repository = $fork.repository
    base = "$Upstream@$Base"
    head = $comparison.head_commit.sha
    merge_base = $comparison.merge_base_commit.sha
    status = $comparison.status
    ahead_by = $comparison.ahead_by
    behind_by = $comparison.behind_by
    commits = @($comparison.commits | ForEach-Object {
      [pscustomobject]@{ sha = $_.sha; author = $_.commit.author.name; message = $_.commit.message; url = $_.html_url }
    })
    files = @($comparison.files | ForEach-Object {
      [pscustomobject]@{ path = $_.filename; status = $_.status; additions = $_.additions; deletions = $_.deletions }
    })
  }
}

$json = $results | ConvertTo-Json -Depth 8
if ($OutputDirectory) {
  $resolved = [System.IO.Path]::GetFullPath($OutputDirectory)
  New-Item -ItemType Directory -Path $resolved -Force | Out-Null
  $path = Join-Path $resolved "named-forks.json"
  Set-Content -LiteralPath $path -Value $json -Encoding utf8
  Write-Host "Wrote $path"
} else {
  $json
}

