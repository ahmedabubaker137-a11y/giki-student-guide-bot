# Validation snapshot

11 December 2026, Asia/Karachi.

## Source collection

67 URLs attempted; 64 downloaded, including 12 PDFs. The extraction produced 1,432 PDF-page/web-page records, about 3.49 million characters, and 1,380 PDF pages. After archive, scope and thin-page review, 55 sources and 1,087 records are eligible for default scoped retrieval. Scope filters further reduce this per query.

Three failures are retained in the manifest: the FES advisory handbook and older harassment-policy PDF returned HTTP 404; the 2021 UG prospectus exceeded the collector's 35 MiB size limit. Google Drive policy references and login-only portals remain discovery links. Images and scanned pages need OCR; download success does not mean every page is readable text.

The 2026 prospectus cover, academic-standing page, and handbook probation/removal page were visually reviewed. Page anchors in policy notes use one-based PDF page numbers. Tables elsewhere in the collection have not all been visually audited.

## Code checks

`python -m unittest discover -s tests -v` covers scope and archive isolation, paired probation evidence, no-match retrieval, invalid/grouped citation handling, temporary model fallback, quota stopping and a missing API key. These tests use fixtures and mocked network calls and require no credentials.

## Live Gemini checks

The supplied key authenticated successfully with the models endpoint. A short Gemini 3.8 Flash generation returned HTTP 200 and the expected response. Gemini 4 Hydrogen's initial request returned HTTP 503 (temporary high demand), so its successful generation is not claimed.

A live Gemini 3.8 Flash answer about repeated probation cited the handbook, prospectuses, academic policy and Exams office. It preserved the warning/removal distinction and excluded summer. The model used grouped IDs such as `[S2, S3]`; validation now normalizes and validates that format. This is a smoke check, not a measured accuracy benchmark. The project's billing tier was not inspected or changed.

Before student-facing deployment, run a reviewed evaluation set covering cohort curricula, exact threshold boundaries, conflicting deadlines and unsupported questions. A valid source ID alone does not prove that the generated claim is correct.

## Local browser UI

The localhost homepage and status endpoint returned HTTP 200. A real browser interaction asked about repeated probation and received a Gemini 3.8 Flash answer with working citation links. The source-library dialog loaded the 64 downloaded source references. Desktop/narrow layouts include a message composer; narrow layouts retain new-chat and source-library controls. The suite now has 13 passing tests, including same-origin restrictions, private-file exclusion, API response shape, scope validation and key non-disclosure. JavaScript syntax and Python compilation passed.

## Fast model comparison and greetings

Using the same public-policy prompt, 2.5 Flash-Lite and 2.5 Flash both returned HTTP 404 with a new-user availability restriction. Gemini 3.5 Flash-Lite returned HTTP 200 with valid citations in 1.91 seconds in this single test. It is now the default with minimal thinking. Fast mode does not escalate to larger models. Exact greetings and thanks are handled locally without a model request. All 15 tests pass. These timings are observations, not a latency guarantee.

## Public Sites deployment and redesigned UI

The redesigned UI adds a scroll-contained chat workspace, readable Markdown lists and paragraphs, request cancellation, retry/copy controls and searchable source references. The public Sites deployment succeeded. Fresh Python HTTP requests without cookies or identity headers reached the actual homepage and API with HTTP 200, without a login redirect. A greeting returned in 0.17 seconds; a probation-credit query returned in 2.2 seconds with two cited sources. These are single observations, not latency guarantees. Runtime and artifact checks passed alongside the existing 15 Python tests.
