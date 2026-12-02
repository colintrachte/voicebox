# Upstream backlog pilot

**Date:** 2026-11-07
**Status:** Historical calibration sample; superseded by the complete inventory and
`reference-lab-readiness-audit-2026-11-07.md`

The connected GitHub search was used to inspect high-interaction open pull requests while the local
GitHub CLI login was unavailable. The pilot confirms that the queue contains large, overlapping
feature branches and cannot be handled with the upstream project's release-speedrun merge policy.

| PR | Topic | Initial disposition | Reason |
|---|---|---|---|
| [#1036](https://github.com/jamiepine/voicebox/pull/1036) | Pronunciation dictionary and prosody pipeline | Observe | Large architectural addition with extensive claimed tests; potentially useful after Reference Lab, not a prerequisite. |
| [#948](https://github.com/jamiepine/voicebox/pull/948) | Streaming LLM-to-TTS | Observe | Valuable latency work but depends on another PR and includes unverified browser behavior. |
| [#195](https://github.com/jamiepine/voicebox/pull/195) | Per-profile LoRA training | Reject for current milestone | Adds training, dependencies and many endpoints; explicitly outside zero-shot Reference Lab scope. |
| [#1048](https://github.com/jamiepine/voicebox/pull/1048) | MP3, paragraph pauses, Qwen artifact fixes, OpenVoice and web fixes | Adapt by sub-change only | Several unrelated changes are bundled; Qwen loop/artifact diagnosis may be valuable but must be isolated and reproduced. |
| [#253](https://github.com/jamiepine/voicebox/pull/253) | Optional 48 kHz Qwen tokenizer | Observe | Quality claim requires primary model/license review and a controlled listening benchmark. |

## Calibration decisions

- Do not equate reactions, comments, stars, or large test counts with correctness.
- Split bundled PRs into independently reviewable problem statements.
- Link each PR to issues, fork-equivalent commits and current-code behavior before promotion.
- Prioritize data loss, security, Reference Lab prerequisites, Qwen reliability and Windows/CUDA.
- Preserve closed PRs in the eventual inventory because rejection may reflect timing or scope rather
  than an invalid diagnosis.

## Limitation

This pilot remains intentionally narrow. A later anonymous public-API collection captured all 756
issues and 465 pull requests without authentication. No GitHub state was modified.

