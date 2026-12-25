# Docker lab guidance

## Scope and decisions

- The user requested guidance in AGENTS.md for a three-part Docker lab and its companion website in this repository.
- AGENTS.md sections “Minimal Change and Scope Control” and “Task decisions and completion” call for preserving unrelated instructions and recording this change.
- The repository had no established layout. Use numbered lab directories and a separate website directory so learners can locate each exercise and site authors can reuse its instructions. Part topics and website technology remain open.

## Verification

- Reviewed AGENTS.md lines 3–10 for the three parts, website navigation, shared instructions, learner checks and cleanup.
- `sed '3,10d' AGENTS.md | shasum -a 256` matched the original SHA-256 digest `c287224c86d0f14ec3261a483e1b28cceebf3a4ef67b103eb72d46a29b72a46f`. The first commit includes the original untracked instructions.
- Only guidance and this record changed. No lab, website, build configuration, or test entry points exist yet, so unit, E2E and downstream execution checks do not apply.
