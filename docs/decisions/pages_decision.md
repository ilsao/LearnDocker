# GitHub Pages student release

The user requested automatic CI on pushes and merges to main, with instructor materials and solutions available from README only. This supersedes the solution and teacher downloads in WEB-2 and the old six-ZIP test expectation. Keep the existing validation suites and use the existing static builder. The student transfer assignment stays in the course, separated from the instructor directory. The repository is public, so exclusion from Pages does not restrict source access.

[GitHub Pages workflows](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages) and the [official static template](https://github.com/actions/starter-workflows/blob/main/pages/static.yml) support uploading only dist and deploying it in a separate github-pages job. Prefer this to copying a publication branch. Use the push event for direct and merged changes and validate PRs without deployment. The repository API reported main, public and no existing Pages site (404). Verified both Pages actions' v5.0.1 tags via the GitHub API.

## Student build

WEB-2 tests first failed on the former six ZIPs and missing README links. The browser saw six downloads instead of three. After removing the instructor input and solution branch, the managed dist upgrade retired only known obsolete outputs and still rejected unrelated files. The transfer exercise moved unchanged to transfer.md. Updated the integration fixture path. `make check` passed 16 tests including byte comparison with three starter exports. `make browser` passed four journeys including 404 for six old paths under a subdirectory. The Docker transfer fixture passed in 3.042 s. Teaching resources and all three solution instructions are linked from README, with no access control implied.

## Existing deployment test failure

[Hosted run 51779987445](https://github.com/ilsao/LearnDocker/actions/runs/51779987445) passed 12 Docker tests but returned 404 instead of 200 on /api/probe-deploy after an implicit rebuild and update. The trace does not identify which image or container was running. Keep the original negative and positive HTTP assertions, explicitly build and replace only the API, check both IDs change and compare the deployed source. This preserves APP-4 and COURSE-5 and avoids a silent stale deployment. The targeted Docker test `tests.integration.DockerLab.test_lab3_gateway_browser_and_recovery` passed locally in 61.109 s. A subsequent hosted run is required to confirm behavior on Ubuntu.

## Workflow and delivery

CHECK-5 initially failed because the validation-only workflow had no main filter or deployment. The workflow now serializes main runs, validates PRs, and restricts upload and deployment to main pushes. Only the deploy job can write Pages or request an OIDC token. Verified action inputs and page_url against the pinned action.yml files. Set [Pages build_type](https://docs.github.com/en/rest/pages/pages#create-a-github-pages-site) to workflow. A second GET confirmed workflow, https://ilsao.github.io/LearnDocker/ and no deployment yet.

`go run github.com/rhysd/actionlint/cmd/actionlint@v1.7.9 .github/workflows/course.yml` exited 0. `make check && make browser` passed 17 tests and 4 Chromium journeys. Replayed the two affected Docker tests above, not all 13. No test containers, networks or volumes remained. OrbStack returned to Stopped. Independent review confirmed student-only output and identified the CHECK-3 wording, now clarified. Reviewed scope, staged changes and validation against the user request. No push, merge or hosted publication performed. Human merge review and the first hosted run are outstanding.
