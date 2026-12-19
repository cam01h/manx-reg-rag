# Testing and CI

## Which tests run where

| Command | What runs | Needs |
| --- | --- | --- |
| `uv run pytest` | everything except the `browser` tests (set in `pyproject.toml`) | nothing: no API key, no Qdrant, no model downloads |
| `uv run pytest -m browser` | the `web/` front end in a real headless Chromium, against canned server replies | `uv run playwright install chromium` once |

`-m` on the command line replaces the `not browser` in `addopts`, so `-m browser` runs only the browser tests.

## What the processed-data tests catch

`tests/extraction_ops/test_jsonl_invariants.py` notices that the jsonl is **invalid**: an unknown sector name, an empty sector list, a url that is not https, a blank body, a duplicate `chunk_id`, a missing definitions file, or a jsonl file with no toolbelt. A failure names the document and lists the first few offending chunks.

To see what **changed** after a re-ingest, use git: `git diff --stat data/processed/` shows which documents changed and by how many lines (one line per chunk or definition), and `git diff data/processed/chunks/<key>.jsonl` shows the chunks themselves.

## The app's startup check

When the app starts it compares Qdrant with the chunk jsonl (`check_index_matches_data` in `app/startup_checks.py`, using `db_ops/verify.py`). If the point count or the collection config doesn't match, it refuses to start and says to run `mrr embed`. That catches a deploy that pulled new jsonl but skipped the embed. A missing sectors index only logs a warning.

## Browser tests (`tests/browser`)

These load the real `web/index.html` and `web/app.js` in a headless Chromium and use the page the way a person does: type a question, click a citation, click Reset. The server is not started. `tests/browser/fake_api.py` answers the four requests the page makes (`/query`, `/reset`, `/sectors`, `/documents`) with canned replies and records what the page sent, and anything else the page tries to load is blocked. So they need no API key, Qdrant or models, and the whole set takes under a minute.

```bash
uv run playwright install chromium     # once per machine, about 150 MB
uv run pytest -m browser               # headless
uv run pytest -m browser --headed -k reset --slowmo 500   # watch one test
```

What they cover, deliberately kept to the main paths: a question streaming in with progress, markdown and citations; an https citation opening safely in a new tab; an error putting the question back; Reset; and markup in a question or citation shown as text rather than run.

Things to know:

- **Hooks.** Elements are found by the ids in `index.html` or by `data-testid` attributes (`user-turn`, `assistant-turn`, `citation`, `progress`, `error`) that `app.js` now sets, not by styling classes, so a restyle does not break the tests. If you rebuild the page (htmx, say), keep those attributes and the tests still apply.
- **`marked` is vendored.** The page loads the markdown library from a CDN. The tests serve `tests/browser/vendor/marked.umd.js` (MIT, version in its header) instead, so results do not depend on what the CDN serves. The CDN link in `index.html` is not pinned to a version; the tests cannot see a change in what it serves.
- **Known gap, marked `xfail`.** `test_html_in_an_answer_does_not_run` shows that HTML in an answer runs, because `app.js` sets `innerHTML` from `marked.parse(...)` without sanitising it. The test is `xfail(strict=True)`: it reports as expected-failure now, and fails loudly once the page is fixed so that the marker gets removed.
- **After editing `app.js`**, bump the `?v=` on its script tag in `index.html` as usual; the tests do not care.

## CI (GitHub Actions)

The workflows are in `.github/workflows/`.

**`ci.yml`** has two jobs that run side by side on fresh Linux machines. `checks` runs `ruff check`, `ruff format --check`, `pyright` and the default `pytest`. `browser` installs Chromium and runs `pytest -m browser`; when it fails, the run page keeps screenshots and Playwright traces of the failures for 14 days (download the `browser-test-results` artifact, and open a trace at <https://trace.playwright.dev> to replay what the page did). It runs:

- on every pull request (each push to the PR's branch runs it again)
- on every push to `main`, which also covers a local merge pushed straight to `main`
- on demand: Actions tab, CI, Run workflow, pick a branch

Pushes to other branches run nothing, so half-finished work can be pushed freely. To get a branch checked early, open it as a draft pull request. Adding `[skip ci]` to a commit message skips the run for that commit.

The result is a green tick or red cross on the commit and on the pull request. Click it, then the failed step, for the same output you get locally. A failed run emails you. It does not stop a push, and it only stops a merge if you turn on branch protection and require the `checks` and `browser` jobs (Settings, Rules or Branches; the check only appears in that list after it has run once).

## Changing a pinned dependency or the Python version

CI installs exactly what `uv.lock` says (`uv sync --frozen`) and the Python version in `.python-version`, so updating either is the same change locally and in CI.
