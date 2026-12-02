# Research brief: Reference Lab readiness and ecosystem triage

**Status:** Independent research and static-code audit; implementation recommendation corrected by
Voice AI Study `ADR-002-reference-lab-project-boundary.md`  
**Date:** 2026-11-07  
**Question:** Which upstream and fork changes remain necessary before Voicebox can support a
controlled, local Qwen voice-reference study?  
**Method:** Collected every public upstream issue and pull request through GitHub's anonymous REST
API, reviewed the three approved forks, grouped the inventory around reference input,
transcription, model lifecycle, generation state and Qwen quality, and traced the strongest
candidates through current `main`. No dependencies, builds, models or application processes were
used.

## Executive finding

The initial fork shortlist substantially overstates the amount of old code worth importing.
Current Voicebox already contains server-side reference validation, reference preprocessing,
long-form PyTorch Whisper handling, upload transcoding, generation cleanup and several Qwen
runaway protections. Those historical patches are evidence and attribution sources, not viable
cherry-picks.

Three gaps remain relevant to the external Reference Lab, but they do not imply that the lab belongs
inside Voicebox:

1. The ordinary `/transcribe` path falls back to the currently instantiated Whisper backend,
   while Capture endpoints resolve the saved STT setting. `SampleUpload` calls this ordinary path
   without a model. The intent of fork commit `6ad7f05` therefore remains valid, but its old patch
   should be adapted to current settings and API boundaries.
2. Voicebox validation is intentionally product-focused. Study measurements, immutable sources and
   transcript confirmation belong to Voice AI Study rather than new Voicebox tables.
3. Current profile prompt creation combines attached samples. The external adapter must therefore
   execute each candidate independently and promote only the selected winner.

An open Qwen report describes the last one to two seconds of reference audio leaking into output
[#604][1]. Static inspection finds no Voicebox-specific leading-reference trim in the current Qwen
adapters, but the report is platform-specific and the underlying library owns decoding. Treat it
as a mandatory later reproduction and benchmark assertion, not a confirmed static defect.

## Inventory coverage

The frozen snapshot contains 756 issues (403 open, 353 closed) and 465 pull requests (131 open,
334 closed), all at upstream head `8af7efe62fab8d33e2a5dfbedabaa45f68a5184f`. Collection used 13
anonymous requests and completed with 47 of 60 requests remaining. The manifest reports no
retrieval failures.

Keyword counts are discovery signals, not dispositions: 157 issues mention Qwen, 167 mention
audio, 185 mention generation, 75 mention transcription and 272 mention a model. These sets
overlap heavily, demonstrating why popularity or raw keyword counts cannot drive implementation.

## Current-code findings

### Reference validation: present, but insufficient for a study

`backend/utils/audio.py:324` decodes, preprocesses and checks duration and RMS.
`backend/services/profiles.py:233` performs that work off the event loop before saving a sample.
Current upstream also contains the Python 3.13 validation repair from [#853][2] and preprocessing
work from [#502][3]. This supersedes the core safety purpose of ChristianLempa commits `b6655f1`
and `98d5a20`.

The ChristianLempa UI series still exposes useful UX requirements—prevent stale asynchronous
validation, reset the dialog reliably and block submission while analysis is pending—but its
browser duration decoder and browser-side WAV conversion duplicate backend authority. Rebuild the
UX around a backend analysis response rather than porting those commits.

### STT selection: partially fixed

Capture creation resolves `stt_model` from saved settings at `backend/routes/captures.py:42`, and
capture retranscription does the same at line 228. In contrast, the generic transcription route
uses the request model or the backend object's current size at
`backend/routes/transcription.py:58`. `SampleUpload` passes only file and language at
`app/src/components/VoiceProfiles/SampleUpload.tsx:157`.

This is a confirmed current inconsistency. Adapt the intent of `voicebox-ai` commit `6ad7f05`, but
make model resolution an explicit shared service instead of adding another route-local fallback.

### Long-form Whisper: superseded

The PyTorch backend detects input beyond Whisper's 30-second window and uses non-truncating inputs
at `backend/backends/pytorch_backend.py:362`. Current history contains the upstream implementation
and its short-clip compatibility follow-up. Closed reports [#609][4] and [#626][5] and PR [#832][6]
remain useful regression history, but fork commit `d033d0f` should not be imported.

### Model and generation reliability: mostly present; do not port the old fail-fast patch

The old `7ff0c48` patch called private backend cache methods inside generation and swallowed
unexpected signature failures. Current code has centralized cache readiness at
`backend/backends/__init__.py:644`, generation cleanup at `backend/services/generation.py:30`, and
runaway policy wiring at line 98. Upstream has also addressed the unbounded-memory report
[#923][7].

The Reference Lab should call a public readiness check before starting an experiment and report a
terminal precondition failure. It should not globally change Voicebox's existing behavior of
allowing ordinary generation to initiate a model download.

### Profile storage: incompatible with experimental candidates

At `backend/services/profiles.py:636`, a single sample is used directly. Multiple samples are
combined at line 656. This is reasonable normal-profile behavior but invalidates controlled A/B
comparison if candidate clips are attached to one profile. Reference Lab needs its own records,
then promotes one selected candidate into a normal one-sample profile.

### Qwen reference/output integrity: unresolved until runtime verification

Qwen's official implementation requires reference text for its ICL cloning path and constructs
the cloning prompt from both reference speech tokens and speaker embedding [8]. Voicebox therefore
must preserve exact reference transcript provenance rather than treating Whisper output as ground
truth. The open leakage report [#604][1] and the broader quality regression report [#515][9] are
high-value benchmark cases, but static review cannot establish their current runtime status.

## Prioritized decisions

| Priority | Candidate | Decision | Reason |
|---|---|---|---|
| P0 | Separate study-owned storage and promotion receipts | Implement in Voice AI Study | Required for valid independent comparisons; normal Voicebox profiles combine samples. |
| P0 | Shared explicit STT-model resolution | Adapt `6ad7f05` intent | Current generic transcription and Capture paths differ. |
| P0 | Immutable source plus derived-analysis metadata | Implement in Voice AI Study | Voicebox preprocessing is product behavior, not study provenance. |
| P0 | Exact transcript confirmation | Implement in Voice AI Study | Qwen ICL uses reference text as conditioning input [8]. |
| P0-runtime | Reference-prefix leakage assertion | Reproduce later | High-impact open report, not statically proven. |
| P1 | Backend-driven preflight analysis UI | Reimplement | Retains ChristianLempa UX lessons without duplicating decoder authority. |
| P1 | Model-readiness gate per experiment | Implement | Prevents ambiguous experiments without changing global download semantics. |
| P1-runtime | Qwen loop/artifact subchanges from #1048 | Evaluate separately | Bundled PR; only isolated reproducible fixes qualify. |
| P2-runtime | 48 kHz tokenizer | Benchmark only | Quality and compatibility claims require controlled audio comparison. |
| Defer | LoRA, streaming LLM→TTS, prosody architecture | Observe | Not prerequisites for a zero-shot reference study. |
| Reject | Fork version bumps, changelogs and formatting | Reject | No product value and damages downstream identity/history. |

## Corrected implementation boundaries

The first implementation batch belongs in Voice AI Study, not the Voicebox backend:

1. Define study-owned manifests for master, candidate, probe, trial, rating and promotion receipts.
2. Add deterministic preparation and validation tools that never mutate the master.
3. Define a narrow Voicebox loopback adapter and record both repository revisions.
4. Fix shared STT selection in Voicebox as an independent general-purpose defect.
5. Add deterministic tests for source immutability, candidate independence and receipt integrity.

Voicebox receives no Reference Lab database or UI. Qwen inference, model downloads and perceptual
evaluation remain deferred to the final runtime-validation phase.

## Contradictions and uncertainty

- Upstream documentation recommends roughly 3–30 seconds of reference audio, while the study goal
  is to select the best segment from a longer master. This is not a conflict if the master remains
  separate and each derived candidate respects the engine input limit.
- The Qwen leakage report attributes the failure to returned reference-plus-output audio, but the
  current upstream Qwen API accepts prepared prompt items and returns generated waveforms. The bug
  may be MLX-specific, version-specific or already changed downstream; only a later controlled
  reproduction can decide.
- Closed PRs do not consistently mean “merged.” Several fork commits appear only on audit refs even
  when current upstream independently contains equivalent behavior. Current-code behavior, not PR
  state, determines supersession.
- The complete inventory is collected, but the long tail has not received human disposition. The
  reviewed critical path is bounded to Reference Lab prerequisites and Qwen quality; unrelated
  platform and engine work remains searchable evidence rather than a fake fully-reviewed backlog.

## Suggested decision

Use Voice AI Study ADR-002 as the active boundary. Do not approve old fork cherry-picks or a
Voicebox-embedded laboratory. Preserve the complete snapshot as cold evidence, and promote backlog
items only when they are independently useful to Voicebox or block the external adapter.

## Sources

1. [Voicebox issue #604: reference-audio prefix leakage](https://github.com/jamiepine/voicebox/issues/604)
2. [Voicebox PR #853: Python 3.13 sample validation](https://github.com/jamiepine/voicebox/pull/853)
3. [Voicebox PR #502: reference-audio preprocessing](https://github.com/jamiepine/voicebox/pull/502)
4. [Voicebox issue #609: Capture 30-second cutoff](https://github.com/jamiepine/voicebox/issues/609)
5. [Voicebox issue #626: imported WAV cutoff](https://github.com/jamiepine/voicebox/issues/626)
6. [Voicebox PR #832: long-audio Whisper chunks](https://github.com/jamiepine/voicebox/pull/832)
7. [Voicebox issue #923: generation memory growth](https://github.com/jamiepine/voicebox/issues/923)
8. [Official Qwen3-TTS voice-clone prompt implementation](https://github.com/QwenLM/Qwen3-TTS/blob/main/qwen_tts/inference/qwen3_tts_model.py)
9. [Voicebox issue #515: Qwen cloning-quality regression](https://github.com/jamiepine/voicebox/issues/515)

[1]: https://github.com/jamiepine/voicebox/issues/604
[2]: https://github.com/jamiepine/voicebox/pull/853
[3]: https://github.com/jamiepine/voicebox/pull/502
[4]: https://github.com/jamiepine/voicebox/issues/609
[5]: https://github.com/jamiepine/voicebox/issues/626
[6]: https://github.com/jamiepine/voicebox/pull/832
[7]: https://github.com/jamiepine/voicebox/issues/923
[8]: https://github.com/QwenLM/Qwen3-TTS/blob/main/qwen_tts/inference/qwen3_tts_model.py
[9]: https://github.com/jamiepine/voicebox/issues/515
