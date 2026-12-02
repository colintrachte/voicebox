<#
.SYNOPSIS
  Create a resumable, read-only inventory of Voicebox upstream issues and pull requests.
.DESCRIPTION
  Uses GitHub's public REST API without requiring a login. It never changes GitHub state. The
  output directory defaults to an ignored research snapshot path and contains raw JSON plus a
  manifest with the exact queries.
#>
param(
  [string]$Repository = "jamiepine/voicebox",
  [string]$OutputRoot = (Join-Path $PSScriptRoot "..\..\research\ecosystem\snapshots")
)
$ErrorActionPreference = "Stop"

$createdAt = [DateTimeOffset]::UtcNow
$snapshotName = $createdAt.ToString("yyyy-MM-ddTHHmmssZ")
$root = [System.IO.Path]::GetFullPath($OutputRoot)
$snapshot = Join-Path $root $snapshotName
New-Item -ItemType Directory -Path $snapshot -Force | Out-Null

$apiRoot = "https://api.github.com"
$issuesQuery = "$apiRoot/repos/$Repository/issues?state=all&per_page=100"
$pullsQuery = "$apiRoot/repos/$Repository/pulls?state=all&per_page=100"
$headers = @{
  Accept = "application/vnd.github+json"
  "User-Agent" = "voicebox-ecosystem-research"
  "X-GitHub-Api-Version" = "2022-11-28"
}
$rateLimit = [ordered]@{}

function Invoke-PaginatedArray([string]$Endpoint) {
  $records = [System.Collections.Generic.List[object]]::new()
  $next = $Endpoint
  while ($next) {
    $response = Invoke-WebRequest -Uri $next -Headers $headers -Method Get
    foreach ($record in @($response.Content | ConvertFrom-Json)) { $records.Add($record) }
    $rateLimit.limit = [string]$response.Headers["x-ratelimit-limit"]
    $rateLimit.remaining = [string]$response.Headers["x-ratelimit-remaining"]
    $rateLimit.reset = [string]$response.Headers["x-ratelimit-reset"]
    $link = [string]$response.Headers["Link"]
    $nextMatch = [regex]::Match($link, '<([^>]+)>;\s*rel="next"')
    $next = if ($nextMatch.Success) { $nextMatch.Groups[1].Value } else { $null }
  }
  return @($records)
}

$allIssueRecords = @(Invoke-PaginatedArray $issuesQuery)
$issues = @($allIssueRecords | Where-Object { -not $_.pull_request })
$pulls = @(Invoke-PaginatedArray $pullsQuery)

$repo = (Invoke-WebRequest -Uri "$apiRoot/repos/$Repository" -Headers $headers).Content | ConvertFrom-Json
$branch = (Invoke-WebRequest -Uri "$apiRoot/repos/$Repository/branches/$($repo.default_branch)" -Headers $headers).Content | ConvertFrom-Json

$issuesPath = Join-Path $snapshot "issues.json"
$pullsPath = Join-Path $snapshot "pull-requests.json"
$issues | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $issuesPath -Encoding utf8
$pulls | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $pullsPath -Encoding utf8

$manifest = [ordered]@{
  schema_version = 1
  created_at = $createdAt.ToString("o")
  upstream = $Repository
  upstream_head = $branch.commit.sha
  queries = @($issuesQuery, $pullsQuery)
  files = @("issues.json", "pull-requests.json")
  failures = @()
  counts = [ordered]@{
    issues = $issues.Count
    pull_requests = $pulls.Count
  }
  rate_limit_at_completion = $rateLimit
}
$manifest | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $snapshot "manifest.json") -Encoding utf8

Write-Host "Snapshot: $snapshot"
Write-Host "Issues: $($issues.Count)"
Write-Host "Pull requests: $($pulls.Count)"

