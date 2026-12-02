# Downstream fork policy

This fork keeps Voicebox's upstream architecture while developing a local Reference Lab and
selectively adopting well-supported fixes from the surrounding ecosystem.

## Sources of change

| Source | Treatment |
|---|---|
| `upstream/main` | Reconcile deliberately; classify changes before merging. |
| Upstream pull requests | Read-only evidence until a change is independently approved. |
| Upstream issues | Problem reports and reproduction leads, not verified diagnoses. |
| Named forks | Compare unique commits against current upstream and preserve provenance. |
| Local work | Protected downstream behavior; document why it differs from upstream. |

## Reconciliation

1. Require a clean tree.
2. Run `scripts/maintenance/upstream-status.ps1`.
3. Create and verify a dated backup branch before an approved merge.
4. Classify incoming work:
   - **Take:** compatible bug fix, security fix, or upstream feature.
   - **Adapt:** useful intent that overlaps downstream code or needs a current implementation.
   - **Refuse:** conflicts with a deliberate downstream invariant.
   - **Unclear:** requires a product or architecture decision.
5. Review collision paths by intent; never resolve conflicts by accepting one side wholesale.
6. Run the checks appropriate to every affected language and recheck downstream invariants.
7. Record refused behavior so it is not silently reconsidered at every sync.

## Ecosystem promotion gate

A fork or pull-request change is eligible only when its source, author, exact SHA, license,
current applicability, test evidence, collision paths, and maintenance cost are known. Popularity
and activity can order discovery but cannot establish correctness.

Code derived from another contributor retains credit through commit trailers or another durable
attribution appropriate to the amount incorporated. Ideas reimplemented independently still keep
a source link in the triage record.

## External authority

Local analysis is read-only by default. Pushing branches, opening pull requests, commenting,
closing issues, or changing labels requires explicit authorization.

