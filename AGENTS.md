# Agent Instructions

## LearnDocker

This repository contains a hands-on Docker lab in three parts and a companion website that guides learners through them in order.

- Keep each part's instructions, starter files, and examples together under `labs/` as defined in [the architecture](docs/specs/architecture.md). State what learners will be able to do, what they need from earlier parts, and where to run each command. Include an observable success check and cleanup steps scoped to resources created by the exercise.
- Keep the website source in `website/`. Use the same part numbers and titles in navigation. Render or link to the instructions in `labs/` so each exercise has one authoritative copy.
- When a part changes, follow the website links to its materials, run the documented steps from the stated starting conditions, and verify the expected result and cleanup. Preserve resources needed by later parts and explain when to remove them.

## Execution boundaries

Run tests on local fixtures or authorized compute resources. Keep generated programs isolated, enforce resource limits and restrict their access to the test inputs and files they need. Keep credentials and unrelated data outside the test environment.

Do not write to Notion unless the user explicitly requests the specific Notion action. A request to create or update documentation or specifications does not authorize a Notion write.

## Component responsibilities

Read the architecture specification and the relevant component specifications before changing component boundaries or shared interfaces. Keep components independently testable and use approved interfaces for cross-component data.

## Spec-Anchored Development

Spec-Anchored is a form of Spec-Driven Development (SDD) that uses the approved specifications as the shared source of truth for engineers and agents. Before development, agree on requirements, design, and expected behavior. During development, the agent implements the approved specifications while engineers review, make decisions, and verify the work. After development, keep the specifications and code in sync through reviewed changes.

Maintain one authoritative specification per component directly under `docs/specs/` as `docs/specs/<component_name>.md`. Use lowercase names with underscores. A specification may cover multiple implementation files.

The headings **Requirements** and **Design** are optional. When either heading appears, interpret that section according to the corresponding definition below. If either or both headings are absent, read the specification as written. Do not flag a missing heading as a gap or require the content to be split into separate sections.

- **Requirements** define the component's purpose, observable behavior, and acceptance criteria. Give functional requirements stable IDs such as `FR-1`. Document public interfaces with type annotations and docstrings, including preconditions, return values, and expected exceptions where applicable. Include relevant constraints, invariants, and an end-to-end example.
- **Design** describes the technical approach and execution flow. Link design decisions to the applicable requirement IDs. Include data structures, algorithms, internal interfaces, and dependencies where they clarify the implementation.
- **Humans author and approve specifications.** Agents may review human-authored drafts and flag gaps or inconsistencies.
- **Before each implementation task**, verify that every affected component has a human-reviewed and approved specification at `docs/specs/<component_name>.md`. Report any missing, unreviewed, or conflicting specifications and identify the affected behavior and files. Resolve these issues through human review before implementing the affected behavior.

## Research Before Implementation

- Before designing or implementing any new feature, actively consult relevant official documentation, authoritative tutorials, mature products, and established open-source implementations.
- Evaluate alternatives, trade-offs, and project compatibility. Adopt proven practices without blindly copying implementations, reinventing existing solutions, or introducing unnecessary complexity.
- Record key references, findings, and resulting decisions in the corresponding [task decision document](#task-decisions-and-completion). Scale research depth to task complexity, disclose unavailable resources, and never fabricate references.

## Minimal Change and Scope Control

- Make the smallest sufficient change necessary to satisfy the user's request.
- Treat the requested scope as a strict boundary, not a suggestion.
- Preserve existing content, structure, terminology, formatting, interfaces, and behavior unless changing them is necessary for the requested task.
- Do not rewrite entire files when localized edits are sufficient.
- Do not perform unsolicited refactoring, renaming, reformatting, cleanup, or architectural changes.
- Do not modify unrelated files or sections, even if you identify potential improvements. Report such improvements separately.
- For documentation and academic writing, preserve the original wording and organization of all unaffected sections.
- If satisfying the request requires substantial changes beyond the original scope, explain why and obtain explicit approval before proceeding.
- Before completing the task, inspect the diff and revert any unnecessary changes introduced by the current task. Preserve pre-existing user changes.
- Record nontrivial assumptions, decisions, and deviations in the corresponding `[TaskName]_decision.md`.

Every changed line must have a clear justification directly related to the user's request.

## Experiment Artifact Lifecycle Management

- Maintain a single authoritative version of the experimental implementation, configuration, and corresponding results.
- After modifying the implementation, experimental methodology, configuration, or evaluation protocol, audit all existing experimental artifacts for consistency with the current version.
- Proactively identify and remove obsolete or redundant experimental artifacts, including outdated results, logs, checkpoints, intermediate files, temporary scripts, and generated reports, when they satisfy all of the following conditions:
  - They are no longer consistent with the current experimental implementation or methodology, or have been superseded by equivalent validated artifacts.
  - They are no longer referenced by active experiments, analysis scripts, reports, or documentation.
  - They are not required for reproducibility, historical comparisons, regression testing, or future experiments.
- Do not retain obsolete artifacts merely for archival purposes unless explicitly requested.
- Before deletion, verify artifact dependencies and ensure that no active or pending experiment relies on them. If an artifact's future usefulness cannot be confidently determined, ask for clarification before deleting it.
- Record all cleanup decisions in the corresponding `[TaskName]_decision.md`, including:
  - Which artifacts were removed.
  - Why they were considered obsolete or redundant.
  - How their lack of remaining dependencies was verified.
- Perform this audit and cleanup as part of task completion, rather than waiting for an explicit cleanup request.

## Task decisions and completion

For **every user-requested implementation or modification**, create and maintain `docs/decisions/[TaskName]_decision.md`. Replace `[TaskName]` with a descriptive task name. Start the log when work begins and update it as evidence, scope, and implementation change.

- Separate explicit user requirements, inherited decisions (cite their source), and newly introduced assumptions or independent decisions.
- Document all material assumptions, independent decisions, design changes, and deviations from the original requirements. For each decision explain the rationale, consequences, and affected components or workflows. Record what superseded a decision if it changed.
- Keep the log synchronized with the final implementation, including actual entry points and verification results. Report unresolved assumptions and decisions requiring user confirmation to the user.

### One canonical implementation

When optimizing, improving, or refactoring, modify the current implementation by default. Avoid permanent parallel copies such as `v1`, `v2`, and `v3`. Temporary implementations are permitted for development, experimentation, and evaluation.

Use stable names that describe the component or its behavior across code, public interfaces, configuration, specifications, documentation, and operational workflows. Keep temporary experiment IDs, optimization rounds, internal version labels, and codenames out of canonical names and defaults.

- Once a final implementation is selected, consolidate it into one canonical implementation. Remove obsolete implementations, redundant configurations, temporary names and entry points, and stale references. Preserve historical implementations through Git history.
- Update every affected caller, experiment runner, script, configuration, test, and document. Check actual imports, command resolution, defaults, and overrides. Verify that someone unfamiliar with the experiments can configure, run, document, and explain the canonical implementation. A missing or invalid selection must never silently run an obsolete implementation.
- Keep explicitly required experimental baselines and ablations. Name each by its purpose or how it differs from the canonical implementation and document how to select it.
- In user-facing communication, reports, and decision logs, describe experiments by purpose, workload, and relevant settings. Include historical labels only when needed to locate or distinguish evidence.
- Preserve original artifacts, execution records, and evidence references without renaming or rewriting them for consistency. Retain identifiers needed for reproducibility, including framework versions, requirement IDs, Git revisions, and job IDs.
- If existing decisions and experimental evidence do not determine the intended implementation, ask the user before selecting or removing one.

### Completion checks

Before declaring the task complete, verify all four items and record concrete evidence in the decision log and completion report.

1. Check functional correctness with relevant unit and end-to-end tests.
2. Match the final behavior against the original user requirements and disclose any deviations.
3. Trace and exercise affected downstream workflows and execution entry points, including default, explicit, and invalid selections where applicable.
4. Compare the decision and assumption log with the final diff, configuration, and observed behavior. Resolve discrepancies and identify any pending confirmations.

Give commands, observed outcomes, and relevant paths or job IDs. Identify skipped or unavailable checks and their impact. Plans, prior reasoning, and expected behavior alone do not establish completion.

## Git Commit Policy

### Atomic Commits

- Automatically create a Git commit whenever a small, logically complete unit of work is finished, without waiting for explicit user approval.
- Do not postpone all commits until the entire task is completed.
- Each commit must represent a single coherent change and be independently understandable and reviewable.
- Separate unrelated changes into different commits.
- Before committing, review the staged diff and run relevant tests or validation checks.
- Do not commit incomplete implementations, temporary debugging code, obsolete experimental artifacts, or unrelated user changes.
- Do not amend, squash, or rewrite existing commits unless explicitly requested.
- Do not push commits to a remote repository unless explicitly requested.

### Commit Message Convention

All commit messages must follow the format:

`<type>(<optional-scope>): <description>`

Supported commit types:

- `feat`: Introduce new functionality.
- `fix`: Fix bugs or incorrect behavior.
- `perf`: Improve performance or resource efficiency.
- `refactor`: Restructure code without changing intended behavior.
- `test`: Add or modify tests.
- `docs`: Add or update documentation.
- `style`: Apply formatting changes without affecting behavior.
- `build`: Modify build systems or dependencies.
- `ci`: Modify CI/CD configurations or workflows.
- `chore`: Perform repository maintenance or housekeeping.
- `revert`: Revert a previous commit.

Commit messages must:

- Be written in English.
- Use the imperative mood.
- Be concise, specific, and descriptive.
- Avoid vague descriptions such as `update code`, `fix issues`, or `make improvements`.
- Include a commit body when the motivation, design decision, or behavioral change requires additional explanation.

### Commit Granularity

For multi-step tasks, commit incrementally after each independently meaningful change. Do not combine implementation, optimization, testing, documentation, and repository cleanup into a single commit when they can be separated logically.

At the end of each task, report the commits created, including their short commit hashes and commit messages, along with any uncommitted changes or outstanding validation issues.

## Development Workflow

1. **Confirm specifications and scope.** For new features, follow [Research Before Implementation](#research-before-implementation) before design or implementation. Read the approved component specifications, shared interfaces, existing implementation, and tests. Identify the affected requirements and state the planned changes, files, and checks before editing. Obtain approval for scope expansion, including changes to shared contracts, dependencies, or repository configuration.
2. **Write unit and end-to-end tests before implementation.** Follow the [Testing](#testing) requirements for coverage, input selection, and expected results.
3. **Validate and freeze the test baseline.** Verify the test baseline against the approved specifications before implementation and follow the test change rules below.
4. **Implement against the fixed baseline.** Follow the approved design and iterate on the implementation until all tests pass. Preserve behavior outside the approved scope. Use descriptive names, type annotations on public interfaces, and comments that explain invariants or domain-specific decisions.
5. **Refactor and rerun the tests.** Simplify syntax and remove redundant checks while preserving observable behavior and public interfaces. Rerun the suite after refactoring.
6. **Review in a fresh agent session.** Have the reviewer use the approved specifications, tests, and implementation diff to check behavior, coverage, and design compliance. Address findings within the approved scope and rerun the affected checks.
7. **Obtain final human review before merging.** Report the requirements covered, actual test results, skipped or unavailable checks, and unresolved findings. Route specification changes through human review and keep the approved specifications in `docs/specs/` synchronized with the code.

## Testing

Write both unit tests and end-to-end (E2E) tests for the affected behavior before implementation. Map each test to the component, requirement ID, and acceptance criterion in the approved specification under `docs/specs/`. Derive expected results and failure conditions from those criteria.

- **Unit tests** exercise a component's public behavior in isolation. Check the relevant inputs, outputs, errors, and invariants.
- **E2E tests** exercise an affected workflow through its public entry point. Include failure outcomes required by the specification and verify saved records or replay when they are part of the acceptance criteria.
- **Input space partitioning** starts with the dimensions and constraints in the requirements. Identify valid and invalid equivalence classes by expected behavior and select representative inputs from each relevant class. Add edge cases at boundaries and exceptional conditions. Cover combinations when the requirements depend on their interaction.
- **Baseline review** checks the selected cases, expected results, and assertions against the acceptance criteria. Run the new tests before implementation and verify that any expected failures come from missing behavior.
- **Changes to existing tests** are permitted when a test contradicts approved expectations or conflicts with approved new behavior. Document the justification and verify the changes against the approved specifications. Otherwise, extend coverage by adding tests. Apply this rule to removals and to changes in assertions, fixtures, tolerances, and configuration that affect existing test behavior.
- **Execution and reporting** use the repository's configured test tools. Run the unit and E2E suites after implementation and again after refactoring. Report the commands, actual outcomes, and any checks skipped or blocked by unavailable resources or dependencies.

## Repository and Validation

- Read the repository's environment and build configuration before running development and validation commands.
- Keep generated experiment outputs and credentials out of source changes.
