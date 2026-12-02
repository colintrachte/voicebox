<#
.SYNOPSIS
  Report downstream/upstream divergence and collision paths without modifying the worktree.
#>
param(
  [string]$Repo = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path,
  [string]$Remote = "upstream",
  [switch]$Fetch
)
$ErrorActionPreference = "Stop"

if (-not (Test-Path -LiteralPath $Repo -PathType Container)) {
  throw "Repository directory does not exist: $Repo"
}
$Repo = (Resolve-Path -LiteralPath $Repo).Path
git -C $Repo rev-parse --git-dir 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Not a Git repository: $Repo" }

$remotes = @(git -C $Repo remote)
if ($remotes -notcontains $Remote) { throw "Remote '$Remote' is not configured." }

$branch = git -C $Repo branch --show-current
if (-not $branch) { throw "Detached HEAD is not supported by this report." }
$upstreamRef = "$Remote/$branch"

if ($Fetch) {
  git -C $Repo fetch $Remote --prune
  if ($LASTEXITCODE -ne 0) { throw "Fetching '$Remote' failed." }
}

git -C $Repo rev-parse --verify $upstreamRef 2>$null | Out-Null
if ($LASTEXITCODE -ne 0) { throw "Cannot resolve '$upstreamRef'. Fetch the remote first." }

$dirty = @(git -C $Repo status --porcelain)
$base = git -C $Repo merge-base HEAD $upstreamRef
$ahead = git -C $Repo rev-list --count "$upstreamRef..HEAD"
$behind = git -C $Repo rev-list --count "HEAD..$upstreamRef"
$mine = if ($base) { @(git -C $Repo diff --name-only $base HEAD) } else { @() }
$theirs = if ($base) { @(git -C $Repo diff --name-only $base $upstreamRef) } else { @() }
$collisions = @($mine | Where-Object { $theirs -contains $_ } | Sort-Object -Unique)

[pscustomobject]@{
  repository = $Repo
  branch = $branch
  upstream_ref = $upstreamRef
  clean = ($dirty.Count -eq 0)
  uncommitted_count = $dirty.Count
  merge_base = $base
  ahead = [int]$ahead
  behind = [int]$behind
  local_paths = $mine
  incoming_paths = $theirs
  collision_paths = $collisions
  backup_branch_suggestion = "backup/pre-upstream-merge-$(Get-Date -Format 'yyyy-MM-dd')"
} | ConvertTo-Json -Depth 5

