# Release 0.1.0 · 22 December 2026

**Decision** Local evaluation only. No hosted deployments, third-party model calls, real orders or live trades were made. The rows below were recorded with the original 0.1.0 files. The section after the table covers this edition.

| Check | Status | Evidence and remaining work |
|---|---|---|
| Local Python logic | Passed | Python 3.12.16. All 19 unittest cases passed. Includes default inputs, access controls, unsupported sources, holdout separation, linear SHAP reconstruction, A/B validation, trade timing and duplicate returns. |
| Preview logic | Passed | Node 24.24.0 ran all ten embedded sample views with in-memory DOM and canvas substitutes. The test caught an absent form definition in the preview. It passed after the fix. |
| Form integration | Passed | All ten JavaScript form handlers sent inputs to a local Uvicorn process on 127.0.0.1 port 8176 through a simulated DOM. Changing the B conversions reversed the test decision. No browser rendering is implied. |
| PDF and vision | Passed locally | The supplied one-page PDF yielded selectable text in a Linux child process. An 80-frame synthetic grayscale stream produced two rightward crossings and one leftward crossing. Real footage, codec compatibility and browser decoding remain unverified. |
| Private profile | Passed locally | A disposable private instance on 127.0.0.1 port 8177 rejected anonymous access and accepted authenticated access. Access across two mock customer IDs was rejected by tests. TLS termination was not exercised. |
| Small concurrency check | Passed locally | 32 authenticated A/B requests across four concurrent client threads. 32 HTTP 200 responses in 0.46 seconds, observed p95 85.16 ms. No external spend. This single-machine check does not establish production capacity. |
| Database | Passed locally | SQLite backup and restore to fresh paths preserved a sample receipt. Overwriting an existing copy was rejected. Encrypted offsite recovery remains unverified. |
| Model and order adapters | Blocked for live verification | HTTP responses were mocked. Operator must provide credentials, compatible sandbox URLs and test identities, then verify output quality, failure handling, usage limits and idempotency with the actual services. |
| Browser rendering and accessibility | Blocked | The connected browser could not reach the isolated development server. No browser screenshots or device coverage. Check keyboard, focus, screen reader, charts, file imports, exports, browser history and overflow at 320, 360, 390, 768, 1024 and 1440 pixels. Include Safari, Firefox, Chrome, Edge and real mobile devices. |
| Packaging and deployment | Partly verified | Dependency versions reflect the working environment. Fresh installs, Windows/macOS launchers, Docker image and hosted CI need verification. Docker was unavailable in the workspace. Starlette warns that the test client's httpx integration is deprecated. Revisit when upgrading dependencies. |
| Launch operations | Blocked | No domain, production identity gateway, qualified data, legal review, provider budget, monitoring or operator assigned. Verify dependency and licence reviews, upload isolation, model privacy, abuse limits, backup scheduling, alerts, restoration and rollback. Measure Lighthouse and field performance after staging access. |
| Marketing, checkout and indexing | Not applicable | Private analysis tools with no public sales pages, checkout, marketing tracking or payment execution. |

## Rechecked for this edition

The look, page title, footer and README changed. The Python code did not.

- A fresh install of requirements.txt on Linux with Python 3.12, then all 19 Python tests, passed.
- The interface tests passed for all ten tools on Node 22, with a simulated page.
- All ten tools opened in Chromium at 1440 and 390 pixels wide with their sample data, with no script errors and no sideways scrolling.

Safari, Firefox, Edge, real phones, screen readers, file imports and the Docker image were not checked by hand.

## Before allowing customer traffic

The product owner chooses the identity, intended users, service providers, data rights and support process. Engineering then verifies deployment, service credentials, isolated access, real input quality, browser behavior and operations. The supplied sample outputs establish functionality on synthetic inputs only.
