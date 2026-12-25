# LearnDocker course, website and repository checks

## Scope

- User request and attached course plan (2026-12-25) — review and correct the plan, build the three labs and their website, and replace enforceable agent guidance with engineering checks.
- Inherited from AGENTS.md at 8a227b8 — human approval of component specifications, prior research, tests first, fresh review, local isolation, scope control, incremental commits, decision and verification records. There was no implementation, test suite, build configuration, or remote.
- The attachment names labs by topic, superseding the provisional part directories in docker_lab_guidance_decision.md. Preserve a single source for website and repository instructions.

## Initial review

The pasted network diagrams lost edge information. The final smoke test appears both as starter code and learner work. Secrets and restore first appear as independent work without prior practice. A running process alone cannot certify readiness. Clarify these distinctions and preserve the 120 + 150 + 180 + 30 minute budget as a target pending learner trials.

## Approval and design

The user explicitly approved organizing their supplied plan into docs/specs and implementing the corrections, separated solutions and instructor resources, Traditional Chinese static site with common source, downloads, local progress, tests and CI. The requirements are recorded in architecture.md, course.md, application.md, website.md and checks.md under docs/specs. No deployment or push is requested.

- [Docker learning path](https://docs.docker.com/learn/paths/get-started-with-docker-containers/), [cache](https://docs.docker.com/build/cache/optimize/) and [storage](https://docs.docker.com/engine/storage/) support controlled comparisons. Separate the observed installation step from elapsed time, and volume reuse from backup. Use learner worksheets and a separate transfer assessment.
- [Bridge DNS](https://docs.docker.com/engine/network/drivers/bridge/), [publishing](https://docs.docker.com/engine/network/port-publishing/) and [awesome-compose](https://github.com/docker/awesome-compose/tree/master/nginx-flask-mysql) inform explicit bidirectional network membership tests. Keep only loopback publishing and select PostgreSQL as requested. [Nginx resolution](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass) matters after API replacement.
- [Compose model](https://docs.docker.com/compose/intro/compose-application-model/), [startup](https://docs.docker.com/compose/how-tos/startup-order/), [up](https://docs.docker.com/reference/cli/docker/compose/up/), [secrets](https://docs.docker.com/compose/how-tos/use-secrets/) and [deployment overrides](https://docs.docker.com/compose/how-tos/production/) motivate a schema query over TCP, independent live and ready checks, file grants and thin overrides. The base must work by itself. [Official image initialization](https://github.com/docker-library/docs/blob/master/postgres/README.md) only runs on a fresh data directory. Use an independent restore and [strict restore errors](https://www.postgresql.org/docs/17/backup-dump.html).
- [MkDocs](https://github.com/mkdocs/mkdocs) demonstrates static generation. A small [Markdown renderer with HTML off](https://markdown-it-py.readthedocs.io/en/latest/security.html) plus [ZIP packaging](https://docs.python.org/3/library/zipfile.html) allows task controls and exact download lists without an SPA or theme dependency. [Storage exceptions](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage) require fallback. [Playwright](https://playwright.dev/python/docs/library), [Git hooks](https://git-scm.com/docs/githooks) and [Actions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow) enable repeatable checks.
- Inspect the repository as a clean checkout, keep student state outside tracked files, use isolated per-run resources and record each validation result. OrbStack was initially stopped. The local engine reports 29.4.0 Linux aarch64 with Compose v5.1.2. Pulled tagged images for the lab fixtures.

## Baseline environment

Specs commit 7114d23 established 25 numbered criteria across five files. Verified file presence and `git diff --cached --check`. Maintainer tools use Python 3.13–3.14, uv.lock, unittest, Ruff, markdown-it-py and Playwright. `uv sync --locked` installed 14 packages under Python 3.14.6, import checks passed. `git check-ignore` excludes work, secrets, .env and backups while allowing .env.example. Learners do not install these tools.

## Application and packaging baseline

Reviewed APP-1..6, ARCH-2..4, COURSE-2..6 and CHECK-2 against the tests before implementation. `.venv/bin/python -m unittest discover` reported one failure and four errors (absent exporter and starters). The negative export case explicitly checks the entry point to avoid a false pass on missing commands. `.venv/bin/python -m unittest tests.integration -v` initially could not bind inside the sandbox. With loopback access all three reached the missing exporter (exit 127). Ruff passed. Frozen cases cover invalid payloads, secret file preference, isolated downloads, HTTP including failures, real DB, network inspection, browser use, two modes and independent recovery. Playwright's installer automatically removed an unused v1232 cache. Reinstalled the exact v1232 headless shell and use PLAYWRIGHT_SKIP_BROWSER_GC for later installs.

## Starter applications

`.venv/bin/python -m unittest tests.test_application -v` passed three tests. Ruff check and format check passed. `docker build` of the Lab 2 API installed all eleven pinned runtime packages (uv pip compile for Linux 3.13) and the temporary image tag was removed. The supplied Flask 3.1.2 starter is preserved. Use a new bounded connection per request for observable failure recovery and parameterized SQL. The same-origin frontend accepts simple key identifiers and keeps note values as text. Browser and stack tests depend on the reference deployment below.

## Curriculum baseline

`.venv/bin/python -m unittest tests.test_course` initially failed on the missing overview and all three missing guides. Before authoring, froze checks for the nine sections, 18 ordered time boxes, worksheet evidence, 14 capstone requirements, 13 checks and grading weights (COURSE-1..6).

Extended the frozen suite before implementing Lab 2 tooling. Both CLI replacement and six delayed-start trials fail at the missing exporter (127). The test compares observable readiness and a lower bound for intentional delay, not an exact wall time.

## Lab 1 and workspace export

Use `sh scripts/prepare.sh 1 NEW_DIRECTORY [--solution]`. A strict allowlist excludes ambient files. Destinations are new directories. The invalid-selection and overwrite test passed. Public smoke scripts accept loopback only, check status, and parse JSON with a resource-limited networkless Python container. The same exporter supports Labs 2 and 3 as their materials land.

`.venv/bin/python -m unittest tests.integration.DockerLab.test_lab1_identity_and_config -v` passed (38.278 s). Additional Docker tests for lifecycle and build cache passed (2 in 34.606 s). Actual install hits A/B were miss/miss, hit/hit, miss/hit, miss/miss. Builds used unique inputs and cache-only output, no global prune. Lab 1 timing and worksheet checks passed. Labs 2 and 3 still pending at this commit. `sh -n` and Ruff passed.

## Lab 2 evidence and corrected network assumption

`.venv/bin/python -m unittest` with tests.integration.DockerLab cases test_lab2_cli_before_compose, test_lab2_schema_outage_and_replacement and test_lab2_delayed_start passed (91.998 s including six 10-second delayed starts). The CLI recipe is separate from the Compose answer. Restore probes follow a write with a read before any further write. HTTPError handles now close explicitly. The storage matrix passed with a temporary bind directory and named volume.

The added network test caught a real difference on OrbStack. Plain bridge B could reach A by IP despite a DNS failure. An [internal network](https://docs.docker.com/reference/cli/docker/network/create/) on the **client** blocked the outbound route. Updated the teaching fixture and test setup together, preserving every name/IP, join and loopback assertion. Both network and graceful CLI replacement tests passed on rerun (9.226 s). Kept the original ordinary-bridge experiment as a comparison. With only the target internal, a separate fixture still reached its IP. [Isolated gateway mode](https://docs.docker.com/engine/network/port-publishing/) introduced in [Engine 28](https://docs.docker.com/engine/release-notes/28/) on an internal target blocked that path while allowing a joined client, so use this for Lab 3 and require Engine 28+ for the reference stack. This is evidence for these fixtures, not a guarantee on all hosts. No host network settings changed. Only the scoped test objects were removed.

## Independent capstone

`.venv/bin/python -m unittest tests.integration.DockerLab.test_lab3_gateway_browser_and_recovery -v` passed first in 62.867 s, then in 59.860 s with extra checks of the solution acceptance entry point, reverse network edges and distinct volume names. Browser wrote and reloaded Unicode and literal markup. Tested 503 on DB loss, gateway 502, replacement, stack recreation, backup refusal to overwrite, restore refusal to reuse a project, full JSON row equality after restore, reload without rebuild and deploy after rebuild. Existing image config and history checks are partial evidence, not an exhaustive secret audit.

Use a dedicated frontend build context to avoid sending secrets. Both builds are allowlisted. Gateway serves static assets and re-resolves the API via Docker DNS. Dev uses Gunicorn reload and verbose logging with read-only source mounts. Deploy uses the base WSGI image and adds restart policies. A shared classroom bootstrap DB account is deliberately limited to dummy local data. The reference manual discloses its privileges. `sh tests/acceptance.sh` in the solution adds checks without editing the shared HTTP harness. Packaging and course checks passed for all three guides and six bundles.

## Teaching package

Added prerequisites, syllabus, instructor guidance, 100-point rubric and a separate 20-minute transfer challenge. `.venv/bin/python -m unittest discover -q` passed 7 tests. The transfer test extracted the exact student code, observed live 200 while writes failed on read-only storage, then 204 and correct data after replacement on writable storage (2.089 s). Verified Docker context template and Compose wait flags locally. No timed learner cohort or independent human handoff was available. The estimate excludes setup and extra practice, and a brief transfer exercise cannot certify production competence.

## Website design review before implementation

Palette: ink #102845, link and action #075DE3, pale sky #EDF6FF, harbor #81BCF6, signal yellow #FFBE34, paper #FFFFFF. Use a heavy sans display face (Avenir Next / Arial), PingFang TC or system sans for reading, and system monospace for commands. A chronological left rail remains visible beside long tasks on wide screens and collapses on phones.

```text
Brand         overview   syllabus   resources             progress
Course hours and scope                 hand-drawn container ship
Docker & Docker Compose                cargo and dock cranes
Start    Environment
Three sequential labs with individual illustrations and progress

Lab index     |  Lesson, ZIP, worksheet
Task anchors  |  experiment / code / evidence / self-check
```

Chose a port scene and three related instructional diagrams over a generic terminal screenshot. Keep the illustration in the introduction, use a quiet reading surface for experiments. Left-align task text, retain desktop context on small screens via scrollable tables and local anchors. No registration, analytics, CDN or automated grading of personal answers.

## Website baseline

Before implementation, `.venv/bin/python -m unittest tests.test_site` failed twice on missing website.build. `.venv/bin/python -m unittest tests.browser -v` had two failures and one error because the built pages, headings and controls did not exist. Frozen WEB-1..5 checks cover non-root hosting, constrained ZIP contents, safe rendering, invalid links, keyboard-accessible inputs, progress fallback, no-script reading, clipboard, mobile and desktop navigation.

## Website verification

The initial browser run revealed that the progress initializer had been defined without invocation. Invoking it fixed the missing task and copy controls. Reviewed rendered 1280 × 720 and 390 × 844 screens via Playwright CLI. The 13 evidence items now have an independent counter and keyboard support. Added this case before extending the UI (expected 13, observed 0), plus individual worksheet downloads. `.venv/bin/python -m website.build` generates 14 pages, 6 deterministic archives and 3 Markdown worksheets from an allowlist. `.venv/bin/python -m unittest discover -q` passed 9 tests including archive byte comparisons, and `.venv/bin/python -m unittest tests.browser -v` passed 4 browser journeys (2.527 s), including 360 px readings, disabled storage and JavaScript, subpath hosting, downloads, clipboard and reloading progress. Ruff and node --check passed. The site has no Docker access. Only 127.0.0.1:4173 is used for the local preview.

## Policy baseline

CHECK-1..4 baseline `.venv/bin/python -m unittest tests.test_policy -q` failed four cases before the policy entry point existed. Isolated Git fixtures cover staged content distinct from worktree content, permitted and prohibited paths, first push, missing decision record, invalid subjects and actual execution targets. CI design follows [checkout history settings](https://github.com/actions/checkout) and [uv's pinned Actions examples](https://docs.astral.sh/uv/guides/integration/github/). Human judgement remains necessary for English imperative meaning, a valid approval, test quality, relevance, deletion and merge decisions.

## Executable repository checks

Replaced the long procedural and unrelated experiment template with a 2,536-byte AGENTS.md (original 16,282 bytes). Retained human approval, scope, test-first review, safety, audit and Git boundaries. `make hooks` activated .githooks via this clone's core.hooksPath after confirming no configured hooks. Hook checks reject reserved paths, nonempty sensitive .env.example assignments, malformed spec or log paths, whitespace and invalid commit subjects. They do not claim to detect arbitrary credentials or judge English semantics. `python3 scripts/policy.py range 8a227b8 HEAD` and the initial zero-SHA range passed. An invalid subject was rejected. CI checks a decision log per change set, allowing incremental commits.

`make check` passed 13 tests and static checks, `make browser` passed four tests, and `go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.9 .github/workflows/course.yml` exited 0. Integration now refuses non-Unix Docker contexts and requires Linux Engine 28+ before creating fixtures. Running the end-to-end suite separately. No remote was configured so no hosted CI or deployment has run.

## Review corrections — Git history

Fresh review identified a range-check blind spot. Three two-commit reproductions (deleted .env, populated .env.example, dump) passed incorrectly. The range checker now inspects changed paths and example blobs in every introduced revision, including merges, without printing secret values. `.venv/bin/python -m unittest tests.test_policy -q` passed five cases and `python3 scripts/policy.py range 0000000000000000000000000000000000000000 HEAD` passed.

## Review corrections — course navigation

Reproduced both missing-heading regressions by turning a milestone and an ordinary section into paragraph text. The build now checks actual Markdown heading tokens, order, nesting and count before creating links or downloads. `.venv/bin/python -m unittest tests.test_site -q` passed three tests including both negative inputs. The 14-page build passed again.

## Review corrections — manual resource ownership

The new second-workspace test confirmed that recreate succeeded against another lab using the same LD_PROJECT. Now each successful manual up creates a random local marker excluded from distribution and version control. Recreate and down require a matching per-run label. `.venv/bin/python -m unittest tests.integration.DockerLab.test_lab2_cli_before_compose -v` passed (3.626 s), including a competing workspace's up, recreate and down attempts, same-note checks and normal owner replacement. Only temporary fixture data was used.

## Review corrections — failed publishing

First full `make integration` passed ten tests in 270.055 s. Review identified a possible leak between container creation and a failed port bind. A new failing-start fixture first failed on the missing helper. Lab 1 and transfer tests now create named containers, register exact-ID cleanup before start and remove the failed container immediately. `.venv/bin/python -m unittest tests.integration.DockerLab.test_failed_publish_cleanup tests.integration.DockerLab.test_transfer -v` passed both in 3.501 s. Verified the original port owner stayed running.

## Review corrections — handoff

Listed the complete tests/ directory for each submission so the HTTP and Notes helpers travel with smoke-test.sh. Included 8083 in Lab 1 prerequisites and fault-container cleanup. Chained the Lab 3 initial secret creation, permission setting and startup with &&. A temporary existing secret fixture verified a nonzero exit and unchanged value and mode 0600. `.venv/bin/python -m unittest tests.test_course tests.test_workspace -q` passed four cases. The independent review covered the user plan, approved specs, code and tests through 666b0a8. All five reported areas have corresponding corrections above.

## Fault coverage

Extended the experiments after review to exercise the written diagnosis tasks. `.venv/bin/python -m unittest tests.integration.DockerLab.test_lab1_faults tests.integration.DockerLab.test_lab2_faults -v` passed in 15.463 s. Verified internal HTTP versus external publishing, unchanged image after host edit, distinct startup path and missing module errors, localhost and password failures, disconnected networking, incorrect health port and a misplaced new volume via actual Docker mounts. The control row remained unchanged. Port conflict is covered separately. These fixtures probe consequences without changing learner files or shared images.

## Shell and browser audit

ShellCheck identified implicit prefix sharing between sourced scripts and ambiguous empty assignments. Expose check_notes with an explicit route prefix and quote the timing fields. ShellCheck 0.11.0.1 is locked for maintainers and runs at warning level alongside sh -n in `make check`. That target passed 15 cases, including the new history and heading regressions. The fresh reviewer rechecked all five areas through 3897f55 and found no remaining material issue.

With Playwright's Chromium and WebKit, visited 14 pages each at 320, 390, 768, 1024 and 1440 px on 127.0.0.1:4173. All 140 page-width checks passed without horizontal overflow, failed images or page errors. Both engines completed all 18 controls and reached transfer.html. `make serve PORT=4174` served the title and a lab3.zip identical to the generated file (curl and cmp). Stopped that test server and verified no listener on 4174. The main preview remains on 4173.

## Verification and resource audit

`make check` passed 15 tests plus Ruff, ShellCheck, shell syntax, static links and ZIP checks. `make browser` passed 4 Chromium journeys in 2.677 s. `make integration` passed 13 Docker tests in 405.324 s including the three labs, ten diagnostic scenarios, recovery and transfer exercise. `git diff --check 8a227b8 HEAD` and the Git range checks passed. Local engine and browsers were tested. Hosted Actions, real learners' timing, independent human deployment and public hosting remain unverified. This repository has no configured remote and nothing was pushed.

The final resource audit found no remaining test containers, networks, named volumes or tagged images. Four prior capstone rebuilds left superseded untagged API images (ff77ad6dc91b, 93e7a7c7f18f, 443506e2af8b, 7f8fb896fa11). Confirmed each test project label, API service, empty tag list and zero dependent containers with image inspect and ps --filter ancestor. Removed just these IDs. Added scoped post-down cleanup using the unique Compose project label, without force or global prune. Retained shared base images and BuildKit cache. Removed four unreferenced Playwright CLI snapshots and its temporary metadata after closing the browser, plus the redundant viewport-only overview. The full desktop, phone, lesson and task screenshots remain locally in output/playwright/.

After the scoped cleanup change, `.venv/bin/python -m unittest tests.integration.DockerLab.test_lab3_gateway_browser_and_recovery tests.integration.DockerLab.test_lab2_schema_outage_and_replacement -v` passed both tests in 168.824 s. Both finalizers verified that the project had no remaining untagged images. Restored OrbStack to its original state (`orbctl status` reported Stopped). HTTP on 127.0.0.1:4173 still served the overview and resources pages. Final `make check && make browser` rebuilt all 14 pages and six archives, passed 15 tests in 16.436 s and passed four browser journeys in 3.796 s. Reviewed the diff against the approved three labs, website and repository safeguards. No scope decisions remain pending. Human merge review and the classroom evidence above are still outstanding.
