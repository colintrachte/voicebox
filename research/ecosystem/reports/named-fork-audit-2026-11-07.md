# Named Voicebox fork audit

**Date:** 2026-11-07
**Upstream head:** `8af7efe62fab8d33e2a5dfbedabaa45f68a5184f`
**Method:** GitHub compare metadata followed by read-only fetches into `refs/remotes/audit/*`,
merge-base measurement, commit enumeration, path statistics, and stable patch-equivalence checks
through `git cherry`.

## Summary

| Fork | Merge base | Ahead | Behind | Disposition |
|---|---|---:|---:|---|
| `voicebox-ai/voicebox` | `b35b909` | 20 commits, 12 non-merge entries | 225 | Review individual fixes; refuse version/release identity changes. |
| `ChristianLempa/voicebox` | `b35b909` | 7 commits, 4 non-merge entries | 225 | Highest-priority source review for sample validation and generation stability. |
| `syntax-syndicate/voicebox-voice-cloning` | current fork head | 0 | 576 | Superseded on its default branch; historical UX prior art only. |

`git cherry` found no patch-identical copy of the divergent non-merge commits on current upstream.
This does **not** prove the behaviors are absent: upstream may have reimplemented them differently.
Each candidate therefore remains `adapt` or `observe` until current-code review and reproduction.

## voicebox-ai candidates

| Commit | Initial disposition | Rationale |
|---|---|---|
| `e2fee82` CUDA downloads on unsupported platforms | Observe | Relevant to Windows/CUDA robustness; compare with current platform gating before adapting. |
| `50bda45` Linux dictate-pill abort | Observe | Platform-specific and outside the Reference Lab milestone. |
| `7ff0c48` fail fast when model is not downloaded | Adapt candidate | Prevents retry loops; verify current task/download state machine first. |
| `d033d0f` long-form Whisper on PyTorch | Adapt candidate | Potentially useful for reference preparation; verify current Whisper pipeline and memory behavior. |
| `109b255` avatar upload size/extension validation | Observe | Security hardening but unrelated to current feature; current routes may already validate differently. |
| `592174d` timezone-aware datetime conversion | Observe | Broad mechanical patch; accept only remaining current defects, not the historical diff wholesale. |
| `35d9e19` selected refinement model for personality | Observe | Useful correctness fix if still reproducible; unrelated to Reference Lab. |
| `2f337c6` changelog | Reject | Fork-specific historical release narrative. |
| `28b7aab` import formatting | Reject | Formatting-only historical patch. |
| `556c4c1` mixed review fixes | Adapt only by defect | Bundled concerns require independent current-code review. |
| `6ad7f05` transcription reads configured STT model | Adapt candidate | Directly relevant to controlled transcription; verify current route/service wiring. |
| `a780075` version bump | Reject | Fork release identity must not be imported. |

## ChristianLempa candidates

| Commit | Initial disposition | Rationale |
|---|---|---|
| `a477482` harden mac generation status and MLX threading | Observe | Valuable platform reliability work, but requires macOS/MLX verification unavailable on this Windows host. |
| `609606a` reduce generation status noise | Adapt candidate | Review state-machine semantics and testability against current progress handling. |
| `b6655f1` validate added audio samples | Adapt candidate | Direct Reference Lab prerequisite; inspect duration, decoding, async race and error-recovery behavior. |
| `98d5a20` guard sample validation state | Adapt candidate | Follow-up to `b6655f1`; review as one logical patch series. |

## Syntax Syndicate

The named default branch is an ancestor of current upstream and has no unique commit. Its historical
delivery-instruction and floating-generation UX work may already be upstream. Do not fetch or port
code unless a specific current UX decision needs historical context.

## Next review order

1. ChristianLempa sample validation series: `b6655f1`, `98d5a20`.
2. `voicebox-ai` configured STT selection: `6ad7f05`.
3. `voicebox-ai` long-form PyTorch Whisper: `d033d0f`.
4. Model-download fail-fast behavior: `7ff0c48`.
5. Remaining platform and unrelated correctness fixes.

No candidate has been merged or copied. These are evidence queues, not implementation approvals.

## Sources

- https://github.com/voicebox-ai/voicebox
- https://github.com/ChristianLempa/voicebox
- https://github.com/syntax-syndicate/voicebox-voice-cloning
- https://github.com/jamiepine/voicebox

