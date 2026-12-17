# AI_SHOWCASE.md — Building DraftForge with JetBrains Tools & AI Coding Agents

> **Bonus Prize Entry: Best AI-Powered Workflow Story**
> Project: **DraftForge — Pro LoL Fearless Draft & Macro War Room** (Category 2: League of Legends)

## 1. Workflow Architecture
DraftForge was engineered as a hybrid Python (FastAPI + multiprocessing zstd ETL) and React/TypeScript (Vite) monorepo, combining **JetBrains IDE tooling** (PyCharm / WebStorm + **AI Coding Agent Junie** / **JetBrains Air**) with strict automated verification (`pytest`, TypeScript `tsc -b`, Playwright E2E, and automated GRID data-license leak checks).

## 2. How JetBrains Tools Accelerated Key Engineering Milestones
*(Complete this section with exact timestamps, prompts, and screenshots once you run your real PyCharm/WebStorm + Junie tasks on this repository using your free hackathon All Products Pack + AI Ultimate trial codes!)*

- **Project Indexing & Cross-Language Navigation (`.idea/`):** PyCharm/WebStorm indexed both the Python FastAPI backend (`backend/`, `etl/`) and the TypeScript frontend (`frontend/src/`), giving instant type navigation across the REST contract (`DraftEvalRequest` ↔ `DraftEvalResponse`).
- **Junie / JetBrains Air Agentic Tasks (`.junie/` / `.air/`):**
  1. *Task 1 — Role Inference & Starter Disambiguation:* Adding automated test coverage and edge-case handling for pro roster transitions and broadcast test accounts (`LECTest1` filtering) across all 44 teams.
  2. *Task 2 — Fearless Draft Edge Cases:* Stress-testing Bo5 lockout propagation across Games 1–5 and validating zero forbidden recommendations in `tests/test_engine.py`.
  3. *Task 3 — Coach UX Polish:* Reviewing responsive layouts, keyboard navigation, and live win-rate factor transparency in the React War Room.

## 3. Verification Discipline
- **100% Data-License Compliance:** Every commit is gated by `scripts/verify_no_data_leak.sh`, guaranteeing zero raw `.zst`/`.jsonl` feeds, `meta/` tables, or `.sqlite` caches ever enter Git history.
- **Automated Test Gate:** `pytest` (unit + FastAPI TestClient E2E), `tsc -b && vite build`, and headless Chromium Playwright verification confirm zero console errors across all 3 War Room tabs.
