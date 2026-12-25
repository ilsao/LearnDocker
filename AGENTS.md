# LearnDocker

Maintain the three-part Docker and Compose course and its Traditional Chinese website. Follow the [architecture](docs/specs/architecture.md) and the affected [specifications](docs/specs/). Keep the learning sequence intact. Students predict before observing, deploy with the CLI before using Compose, then design their own capstone. Keep solutions out of starters and write instructions once in the lab guides.

## Human decisions

- Humans author and approve specs. Before implementation confirm scope and approval, identify affected requirements, files and checks. Report missing, conflicting or unreviewed specs and resolve them with the user. Read shared contracts before changing boundaries. Get approval for scope expansion.
- Research new features using primary docs and mature examples. Record sources, alternatives, consequences and verification in `docs/decisions/<task>_decision.md` from the start of each task. Distinguish explicit requests, inherited constraints and new assumptions.
- Add unit and end-to-end tests first. Map them to requirements, cover boundaries and failures, verify the baseline, and keep existing assertions unless approved behavior requires a documented change. Preserve unrelated work. Keep a single implementation and update callers, examples and evidence together.
- Use isolated, bounded local fixtures or authorized compute only. Keep credentials and unrelated data outside tests. Remove only verified obsolete, unreferenced artifacts, preserve reproducibility evidence and log cleanup. Never write to Notion without a specific user request.

## Verification and delivery

- Read the [setup guide](README.md). Use `make hooks` once per clone for staged-file and commit checks. The [workflow](.github/workflows/course.yml) runs the checks below and publishes student-only dist/ after successful main pushes. Keep teaching resources and solution links in README.
- `make check` validates the checkout, tests, static build, downloads and links. `make browser` runs Chromium. `make integration` exercises isolated Docker workflows. Replay affected learner steps including failures and cleanup. Rerun after refactoring.
- Review staged diffs and commit each coherent tested unit promptly with an imperative English subject. Never amend, rewrite history or push without explicit permission. Have a fresh agent review specs, tests and changes. Obtain human review before merging.
- Reconcile this guide, decision record, diff and actual behavior. Report commands and results, deviations, skipped checks, unresolved decisions, commit hashes and messages, and remaining changes.
