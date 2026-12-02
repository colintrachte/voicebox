# Fork setup baseline — 2026-11-07

This report records the local verification boundary after the selective Dev Setup Kit
adaptation. It does not claim application runtime or model-quality validation.

## Confirmed repository state

- The working repository is the maintained fork `colintrachte/voicebox`.
- `upstream` resolves to `jamiepine/voicebox`.
- The current downstream and fetched upstream `main` refs have the same merge base and are
  zero commits ahead and behind as of this setup pass.
- Existing Voicebox authorities remain in place: `.agents/skills/`, `CONTRIBUTING.md`, the
  `justfile`, `backend/pyproject.toml`, `biome.json`, and `.github/workflows/`.

## Deterministic checks completed

- Parsed all four new PowerShell scripts with the PowerShell language parser.
- Parsed `.devkit.json`, both ecosystem schemas, both fixture files, and the workspace project
  registry as JSON.
- Confirmed `upstream-status.ps1` emits valid JSON.
- Verified the frozen example snapshot with `verify-harvest.ps1`.
- Confirmed the collectors parse correctly; they use public, unauthenticated GitHub endpoints.
- Ran `git diff --check`; it reported no whitespace errors. Git emitted only its Windows line
  ending advisory for `.gitignore`.

## Checks not run

- The Bun typecheck and web build were not run. The repository declares Bun 1.3.8, but `bun`
  is not installed in the current environment.
- Backend lint and tests were not run. Voicebox requires Python `>=3.12,<3.13`; the available
  interpreter is Python 3.14.3 and no project `.venv` exists.
- Live ecosystem harvesting subsequently completed through anonymous public endpoints: 756 issues
  and 465 pull requests were collected without building or running Voicebox.
- Model downloads, GPU execution, voice cloning, and subjective audio evaluation were not run.

## Required follow-up

After the upgrade is complete, install the repository-declared Bun and Python 3.12 toolchain
through the existing Voicebox setup flow, then run its authoritative checks. Ecosystem snapshots
can be generated before that point without authentication. These are environment actions, not
repository policy changes.
