# DraftForge — Pro LoL Fearless Draft & Macro War Room

> **Category 2 (League of Legends): Macro Scouting & Draft Management System**
> Built for the **Sky's The Limit 2026 — Cloud9 × JetBrains Hackathon**

- **YouTube Demo Video (<3 min, running live on 728 GRID Series):** https://youtu.be/w-k54V6u4FQ
- **Live Interactive Demo (100% Synthetic Data, No Login Required):** https://yolancallens.github.io/draftforge/
- **JetBrains + AI Workflow Story (\$1,000 Bonus Prize):** [AI_SHOWCASE.md](AI_SHOWCASE.md)
- **License:** [MIT](LICENSE)

**DraftForge** is a coach-first League of Legends pre-match war room designed to replace spreadsheet chaos with an instant, explainable **Bo5 Fearless Draft Simulator**, a **5-Role Series Pinch Pool-Collapse Analyzer**, and a **GRID-Powered Early-Game Macro Tactical Schematic**.

---

## Why DraftForge Stands Out (Beyond the Blueprint)

1. **Live 20-Step Bo5 Fearless Draft Simulator & Transparent Win-Rate Impact**
   - Full pro draft sequence (`BB1–RB5` / `BP1–RP5`) with automatic multi-game **Fearless Lockouts** across Games 1–5 and a 1-click **Sim G3 Fearless** preset.
   - Real-time predicted win-rate gauge backed by an **explainable 5-factor empirical-Bayes model** (Team/Side Baseline, Player-Champion Mastery, Ally Synergy Pairs, Lane/Cross-Map Counter Matchups, and Unfilled-Role Fearless Pool Depth) — coaches always see *why* the probability shifted and the exact `n=` sample size.
   - Instant Top-4 Ban/Pick recommendations on every turn with plain-English coaching rationales.
2. **Original Twist #1 — "Series Pinch" Fearless Pool Collapse Simulator**
   - Looks ahead across an entire Bo5 to answer *"Which enemy role collapses first in Games 3–5 if we pinch their top comfort picks?"*
   - Scores all 5 enemy starters (`0–100` Collapse Risk) using Top-2 comfort concentration, **Comfort vs Off-Comfort Win-Rate Cliff**, and remaining proven picks (`n >= 2`), with 1-click interactive lockout stress-testing.
   - Generates a **10-Second Pre-Stage Coach Brief** with 1-click **Copy Brief (Markdown)** export and a collapsible **Recent Pro Series (Fearless History)** panel (`GET /api/teams/{team_id}/series-history`) built via **JetBrains Air IDE MCP + Junie**.
3. **Original Twist #2 — Draft-to-Macro Tactical Schematic (Custom Vector SVG)**
   - Streams real GRID event telemetry across all **728 valid pro LoL series (1,697 games, 33,922 draft actions, 10,910 early-game kills)** covering LCK, LEC, LTA, and LCS (2025–2026).
   - Plots opponent early kills (≤15 min), First Blood coordinates, **3:30 Topside vs Botside Scuttle pathing bias**, First Voidgrubs vs First Dragon share, and Top/Mid/Bot turret plate pressure on a clean original vector schematic, tied directly to actionable draft advice.

---

## Architecture & Data License Compliance

```text
draftforge/
├── etl/
│   ├── roles.py                 # Telemetry + champion-prior 5-man role inference (TOP/JGL/MID/BOT/SUP)
│   └── build_index.py           # Multiprocessing streaming parser for GRID .jsonl.zst feeds
├── backend/
│   ├── engine.py                # Fearless Draft evaluator, Series Pinch, series-history, macro insights
│   ├── app.py                   # FastAPI REST API + SPA static server
│   └── demo_seed.py             # Synthetic fallback DB so fresh clones & tests run without GRID files
├── frontend/                    # React 18 + TypeScript + Vite war room (+ static synthetic mode for GitHub Pages)
├── tests/                       # Automated pytest suite (role inference, Fearless lockouts, series history, API E2E)
├── scripts/
│   └── verify_no_data_leak.sh   # Pre-commit guard ensuring zero GRID files enter Git
├── docs/
│   └── jetbrains-air-mcp-session.jpg  # Real JetBrains PyCharm + Air IDE MCP + Junie session capture
├── LICENSE                      # MIT License
└── AI_SHOWCASE.md               # JetBrains + AI-Powered Workflow Story (Bonus Prize write-up)
```

> **GRID Data Notice:** Per `LICENSE.md` of `stl-hackathon-2026-grid-starter`, **zero** raw GRID `.zst`/`.jsonl` files, `meta/` tables, or derived SQLite caches are committed to this repository or hosted on GitHub Pages. The live web demo runs on 100% synthetic squads; `etl/build_index.py` reads from a local clone pointed to by `STL_DATA_DIR` and writes to the gitignored `.cache/` directory. Match data is provided by GRID. League of Legends is a trademark of Riot Games, Inc. This project is not endorsed by Riot Games.

---

## Quick Start

### 1. Run Locally (Synthetic Demo Mode — No GRID Data Required)
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cd frontend && npm install && npm run build && cd ..
.venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8055
```
Open `http://127.0.0.1:8055`.

### 2. Load All 728 Official Pro LoL Series (GRID Starter Repo)
Clone `stl-hackathon-2026-grid-starter` alongside this repository (never inside it), then build the local gitignored index:
```bash
STL_DATA_DIR=../stl-hackathon-2026-grid-starter .venv/bin/python -m etl.build_index
.venv/bin/uvicorn backend.app:app --host 127.0.0.1 --port 8055
```

### 3. API Endpoints
- `GET /api/health` · `GET /api/meta`
- `GET /api/teams` · `GET /api/champions`
- `GET /api/teams/{team_id}/scouting`
- `GET /api/teams/{team_id}/series-history`
- `GET /api/matchup/pinch?enemy_team_id=...&locked=...`
- `POST /api/draft/evaluate` · `POST /api/briefing`

### 4. Run Automated Tests & Data-Leak Verification
```bash
.venv/bin/pytest -v
bash scripts/verify_no_data_leak.sh
```

---

## Methodology
- **Role Inference (`etl/roles.py`):** GRID `rosters.csv` does not guarantee lane ordering. We solve a 5-role optimal assignment per game using real GRID telemetry (Scuttler/Voidgrub/Dragon slays → `JGL`, lowest earned gold + high assist share → `SUP`, lane turret plates + champion priors → `TOP`/`MID`/`BOT`) and stabilize each `player_id` via majority vote across all games while filtering out broadcast placeholder accounts (`LECTest*`).
- **Empirical-Bayes Win-Rate Shrinkage (`backend/engine.py`):** Every champion, player, synergy pair, and lane matchup uses Bayesian shrinkage `(wins + k·prior) / (games + k)` to prevent 1-game 100% distortions while surfacing exact `n=` sample sizes to coaches.
- **Fearless Pool Collapse Risk (`compute_series_pinch`):** Quantifies per-role vulnerability from four coach-interpretable terms: Top-2 comfort share, active lockout hit rate, comfort-vs-off-comfort win-rate cliff, and remaining proven champion count (`n >= 2`).
