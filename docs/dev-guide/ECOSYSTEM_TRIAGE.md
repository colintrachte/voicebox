# Ecosystem triage

The downstream review covers all upstream issues and pull requests, plus these named forks:

- `voicebox-ai/voicebox`
- `syntax-syndicate/voicebox-voice-cloning`
- `ChristianLempa/voicebox`

Generated snapshots live under `research/ecosystem/snapshots/` and are ignored by default.
Schemas, small fixtures, reviewed decisions, and human-readable reports may be committed.

## Candidate dispositions

- **Adopt:** current, cohesive and supportable as written.
- **Adapt:** valuable intent, but reimplement against current architecture.
- **Observe:** relevant but not sufficiently proven or not part of the active milestone.
- **Superseded:** already present or covered by a stronger candidate.
- **Reject:** incorrect, unsafe, incompatible, unlicensed, or outside product direction.
- **Unclear:** needs a user or architecture decision.

## Required evidence

Every reviewed candidate records its source URL, repository, author, SHA or issue/PR number,
retrieval date, changed paths, license, tests/checks, linked reports, duplicate relationships,
collision paths, disposition, and rationale. Automated rankings are advisory. Human review owns
promotion into production code.

## Review queues

1. Security and data integrity.
2. Reference Lab prerequisites.
3. Qwen quality and reliability.
4. Windows and CUDA compatibility.
5. Architecture and dependencies.
6. Remaining enhancements.

The existing `.agents/skills/triage-prs` workflow is intended for upstream maintainers clearing a
release queue. Do not use its merge/close loop from this downstream fork. Its warnings about stale
branch diffs, merge bases, tests, partial application, and contributor credit remain applicable.

