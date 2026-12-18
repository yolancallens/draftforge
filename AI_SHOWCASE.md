# AI_SHOWCASE.md — Building DraftForge with JetBrains PyCharm, Air IDE MCP & Junie

> **Bonus Prize Entry: Best AI-Powered Workflow Story**
> **Project:** DraftForge — Pro LoL Fearless Draft & Macro War Room (Category 2: League of Legends)
> **Repository:** `https://github.com/yolancallens/draftforge`
> **Tooling Used:** **JetBrains PyCharm 2026.3.2 (Pro, Apple Silicon)**, **JetBrains Air (Bundled EAP `263.9005.85-mac-arm64`)**, **JetBrains Air IDE MCP (16 tools)**, and **Junie**

---

## 1. The Engineering Challenge & Hybrid AI Workflow

Building a production-grade esports drafting tool on **728 real GRID `.jsonl.zst` pro LoL series (1,697 games, 33,922 ordered draft actions, 10,910 early-game kills)** creates two classic failure modes for AI coding workflows:

1. **Cross-layer contract drift** between a Python FastAPI/SQLite analytics engine (`backend/engine.py`, `backend/app.py`) and a strict TypeScript/React 18 UI (`frontend/src/types.ts`, `frontend/src/components/`).
2. **Strict data-license & data-hygiene hazards** — GRID raw feeds and derived SQLite caches must *never* be committed to Git (`LICENSE.md`), while real broadcast data contains dirty edge cases (such as Riot test accounts like `LECTest1` appearing inside tournament rosters).

To solve both without sacrificing velocity, we paired **JetBrains PyCharm 2026.3.2** with **JetBrains Air** and **Junie** directly inside the IDE, backed by a zero-compromise verification gate (`pytest`, `tsc -b && vite build`, headless Playwright E2E, and `scripts/verify_no_data_leak.sh`).

---

## 2. Live JetBrains Air IDE MCP + Junie Session

With the `draftforge` repository open in PyCharm 2026.3.2, **JetBrains Air IDE MCP** automatically enabled **16 IDE-native tools** (symbol search, Python interpreter inspection, diff review, and in-IDE test execution) for **Junie**:

![JetBrains Air IDE MCP + Junie executing a live backend & test task on DraftForge](docs/jetbrains-air-mcp-session.jpg)

### Two Concrete Agentic Tasks Shipped via JetBrains Air + Junie (Commit [`931677d`](https://github.com/yolancallens/draftforge/commit/931677d))

#### Task 1 — Backend Fearless Series-History API + Roster-Hygiene Regression Tests
- **Prompt given to Junie inside JetBrains Air:**
  > *"Add a new endpoint `GET /api/teams/{team_id}/series-history` in `engine.py` and `app.py` that returns the team's 8 most recent pro series with per-game `game_number`, `side`, `opponent`, `won`, `bans`, and `picks` (read from the existing local SQLite DB — never commit any `.sqlite` or GRID files). Also add a pytest test in `test_engine.py` verifying `/api/teams/{team_id}/series-history` and confirming no test placeholder accounts appear in starters, then run `.venv/bin/pytest -v`."*
- **What Junie + JetBrains Air did autonomously:**
  - Used Air IDE MCP tools to inspect `backend/engine.py`, `backend/app.py`, and the SQLite schema without touching or staging `.cache/draftforge.sqlite`.
  - Implemented `get_team_series_history(team_id, limit=8)` in `backend/engine.py` and wired `GET /api/teams/{team_id}/series-history` in `backend/app.py` (with proper `404` handling for unknown teams).
  - Wrote **3 new regression tests** in `tests/test_engine.py` (+172 lines) verifying ordered per-series/per-game Fearless bans & picks, unknown team `404` responses, and guaranteed exclusion of `LECTest*` / placeholder broadcast accounts from inferred starters.
  - Executed `.venv/bin/pytest -v` directly in the workspace and confirmed **6/6 tests passing**.

#### Task 2 — Coach-Ready Markdown Brief Export + Recent Pro Series Panel
- **Prompt given to Junie inside JetBrains Air:**
  > *"In `frontend/src/types.ts`, `frontend/src/api.ts`, and `frontend/src/components/SeriesPinchView.tsx`, add: (1) a 'Copy Brief (Markdown)' button next to 'Generate 10-Sec Coach Brief' that copies the bulleted Game briefing to the clipboard with a 'Copied!' confirmation state, and (2) a clean 'Recent Pro Series (Fearless History)' collapsible panel below the roster cards that fetches `GET /api/teams/{team_id}/series-history` and shows each series' Game 1/2/3/4/5 bans and picks. Run `npm run build` in `frontend/` and verify TypeScript compiles cleanly with zero errors."*
- **What Junie + JetBrains Air did autonomously:**
  - Extended `frontend/src/types.ts` (`SeriesHistoryGame`, `TeamSeriesHistory`) and `frontend/src/api.ts` (`api.seriesHistory`) in lockstep with the FastAPI response contract.
  - Added the 1-click **Copy Brief (Markdown)** button with clipboard feedback and the collapsible **Recent Pro Series (Fearless History)** panel in `frontend/src/components/SeriesPinchView.tsx` (+111 lines) plus matching dark-theme styles in `frontend/src/styles.css`.
  - Verified clean compilation via `tsc -b && vite build` (0 TypeScript errors).

### Verified Git Diff Footprint (`git show 931677d --stat`)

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

---

## 3. What Worked Best & Lessons Learned

1. **Project Context Matters for IDE MCP:** Opening the exact repository root (`/Users/.../draftforge`) rather than the IDE welcome screen immediately activated all **16 JetBrains Air IDE MCP tools**, allowing Junie to navigate Python and TypeScript symbols accurately and invoke `.venv/bin/pytest` cleanly on the first pass.
2. **Test-First Guardrails Beat Prompt-Only Rules:** Telling Junie *"never commit `.sqlite` or GRID files"* worked hand-in-hand with our deterministic `scripts/verify_no_data_leak.sh` script and `tests/test_engine.py` suite. AI generates code fast; automated verification guarantees judge-ready reliability.
3. **Human-in-the-Loop Visual QA Catches Real Data Dirtiness:** Reviewing rendered Playwright screenshots of the War Room uncovered a real-world broadcast placeholder (`LECTest1`) appearing as a G2 Esports top-lane starter in raw tournament feeds. Turning that visual catch into a Junie-authored regression test locked the fix in permanently across all 44 pro teams.

---

## 4. Verification Summary

| Gate | Command | Result |
| --- | --- | --- |
| Backend & API Tests | `.venv/bin/pytest -v` | **6/6 PASS** (`0.86s`) |
| Frontend Typecheck & Bundle | `cd frontend && npm run build` | **PASS** (`0` TS errors, `57.24 kB` gzip) |
| GRID Data-License Leak Guard | `bash scripts/verify_no_data_leak.sh` | **PASS** (`0` tracked GRID/cache files) |
| Live Browser E2E (All 3 Tabs) | Headless Playwright Chromium on `728` GRID series | **PASS** (`0` console/page errors) |
