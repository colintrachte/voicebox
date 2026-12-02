# Voicebox ecosystem evidence

This directory separates reproducible metadata collection from reviewed engineering decisions.

- `schema/` contains stable record contracts.
- `fixtures/` contains small synthetic or frozen test inputs.
- `snapshots/` contains generated live GitHub responses and is ignored.
- `normalized/` contains generated joined records and is ignored.
- `reports/` contains reviewed, source-linked conclusions suitable for version control.

Live collection uses GitHub's unauthenticated public REST API and never needs a token. It reads
up to 100 records per request, follows pagination, and records the remaining public rate budget.
External GitHub mutations are outside the collector's scope.

```powershell
# Current downstream/upstream state
.\scripts\maintenance\upstream-status.ps1

# Three approved reference forks
.\scripts\ecosystem\compare-named-forks.ps1 -OutputDirectory .\research\ecosystem\snapshots\named-forks

# Upstream issue and pull-request inventory
.\scripts\ecosystem\harvest-upstream.ps1

# Validate a snapshot
.\scripts\ecosystem\verify-harvest.ps1 -SnapshotDirectory <snapshot-directory>
```

