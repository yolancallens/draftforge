# How I Built DraftForge with PyCharm, JetBrains Air, and Junie

Bonus prize story for Sky's The Limit 2026 (Category 2: League of Legends).
Project repo: https://github.com/yolancallens/draftforge
Tools used: PyCharm 2026.3.2 on Apple Silicon, JetBrains Air (bundled EAP), JetBrains Air IDE MCP (16 tools), and Junie.

## Why I needed help across two languages

DraftForge has a Python FastAPI backend reading a local SQLite index of 728 GRID pro LoL series (1,697 games, 33,922 draft actions, 10,910 early kills) and a React + TypeScript frontend built with Vite. Whenever I changed an API response in Python, I also had to update the TypeScript interfaces, the API client, the React component, and the tests without breaking anything or accidentally staging the 10 MB local SQLite database built from GRID data.

Doing that across both stacks inside PyCharm with JetBrains Air and Junie turned out to be way faster than switching back and forth manually, once I got past one very real setup snag.

## The first snag: opening PyCharm on the Home screen

When I first installed PyCharm 2026.3.2, added Junie, and sent my first task through JetBrains Air, Junie immediately paused and asked:

"Where can I access the project containing the backend, tests, and local SQLite database?"

I had left PyCharm sitting on the welcome/Home screen instead of opening the actual `draftforge` folder, so the agent had no project workspace attached. Once I used File -> Open to open the `draftforge` directory directly, JetBrains Air IDE MCP connected right away and reported 16 IDE tools available. From that point on, Junie could inspect Python files, search across the repo, edit backend and frontend code cleanly, and run `.venv/bin/pytest` in place.

![JetBrains Air IDE MCP enabling 16 tools and running Junie on DraftForge](docs/jetbrains-air-mcp-session.jpg)

## Moment 1: The backend prompt that worked (and locking down a weird GRID bug)

Earlier in the build, while reviewing screenshots of the Series Pinch opponent dossier on G2 Esports, I spotted something strange: a Riot broadcast test account named `LECTest1` was showing up as G2's starting top laner because it appeared in raw tournament feed logs. I had patched the starter filter in `backend/engine.py`, but I did not want a subtle data bug like that to silently creep back in later, and I still needed a way for coaches to inspect a team's actual recent Bo5 Fearless draft history.

So I gave Junie this exact prompt inside JetBrains Air:

> Add a new endpoint GET /api/teams/{team_id}/series-history in engine.py and app.py that returns the team's 8 most recent pro series with per-game game_number, side, opponent, won, bans, and picks (read from the existing local SQLite DB - never commit any .sqlite or GRID files). Also add a pytest test in test_engine.py verifying /api/teams/{team_id}/series-history and confirming no test placeholder accounts appear in starters, then run .venv/bin/pytest -v.

Junie inspected the SQLite schema and existing routes through Air IDE MCP, added `get_team_series_history` in `backend/engine.py` and the FastAPI route in `backend/app.py` (including proper 404 handling for unknown teams), and wrote three new tests in `tests/test_engine.py`:
- verifying recent series ordering, sides, wins/losses, bans, and picks
- verifying an unknown team ID returns 404
- verifying placeholder accounts like `LECTest1` stay excluded from starters even if a role only contains placeholder entries

Then it ran `.venv/bin/pytest -v` right inside the IDE and got 6/6 tests passing in under a second.

## Moment 2: Keeping the React frontend in lockstep

Next, I wanted coaches to actually use that new endpoint on screen and be able to copy their generated pre-stage coach brief straight into Discord or team notes. I gave Junie a second prompt targeting the TypeScript side:

> In frontend/src/types.ts, frontend/src/api.ts, and frontend/src/components/SeriesPinchView.tsx, add: (1) a 'Copy Brief (Markdown)' button next to 'Generate 10-Sec Coach Brief' that copies the bulleted Game briefing to the clipboard with a 'Copied!' confirmation state, and (2) a clean 'Recent Pro Series (Fearless History)' panel below the roster cards that fetches GET /api/teams/{team_id}/series-history and shows each series' Game 1/2/3/4/5 bans and picks. Run npm run build in frontend/ and verify TypeScript compiles cleanly with zero errors.

Junie added the `SeriesHistoryGame` and `TeamSeriesHistory` types, wired `api.seriesHistory`, implemented both UI features in `SeriesPinchView.tsx` with matching dark-mode styling in `styles.css`, and ran `tsc -b && vite build` with zero TypeScript errors.

Everything from both sessions landed cleanly in a single reviewed commit (`931677d`):

```text
 backend/app.py                              |   8 ++
 backend/engine.py                           |  65 ++++++++++-
 frontend/src/api.ts                         |   2 +
 frontend/src/components/SeriesPinchView.tsx | 111 +++++++++++++++++-
 frontend/src/styles.css                     |  21 ++++
 frontend/src/types.ts                       |  23 ++++
 tests/test_engine.py                        | 172 ++++++++++++++++++++++++++++
 7 files changed, 397 insertions(+), 5 deletions(-)
```

## What I double-checked and refused to leave to chance

Using coding agents saved hours, but I kept two strict manual gates on every change:

1. Zero GRID data leaks. Because the GRID starter license forbids committing raw `.jsonl.zst` files or derived `.sqlite` caches, I never trusted a prompt instruction alone. After every Junie run I checked `git status` and ran `bash scripts/verify_no_data_leak.sh` (which also runs in GitHub Actions) before committing.
2. Visual verification of the real UI. After building the static synthetic fallback for GitHub Pages (`frontend/src/syntheticClient.ts`), inspecting the rendered screenshots caught a scale mismatch where my static preview initially used 0 to 100 percentages and raw map coordinates instead of the 0 to 1 fractions used by the FastAPI backend. Fixing that before publishing kept the live GitHub Pages demo identical in behavior to the local 728-series GRID app.

## Final verification results

- `.venv/bin/pytest -v`: 6/6 passing
- `cd frontend && npm run build`: 0 TypeScript errors
- `bash scripts/verify_no_data_leak.sh`: 0 GRID data files or caches tracked in Git
- Headless Playwright walkthrough across all 3 tabs on 728 GRID series: 0 console errors
