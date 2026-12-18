"""DraftForge FastAPI backend serving Fearless Draft, Macro Scouting, and AI Coach Briefings."""
from __future__ import annotations

import json
import os
import pathlib
import urllib.request
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.demo_seed import build_synthetic_db
from backend.engine import DRAFT_SEQUENCE, DraftForgeEngine

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE_DB = pathlib.Path(os.environ.get("DRAFTFORGE_DB", str(ROOT / ".cache" / "draftforge.sqlite")))
FRONTEND_DIST = ROOT / "frontend" / "dist"


def _init_engine() -> tuple[DraftForgeEngine, str]:
    if CACHE_DB.is_file():
        return DraftForgeEngine(CACHE_DB), "grid-local"
    synth = ROOT / ".cache" / "synthetic-demo.sqlite"
    build_synthetic_db(synth)
    return DraftForgeEngine(synth), "synthetic-demo"


engine, data_mode = _init_engine()

app = FastAPI(
    title="DraftForge — Fearless Draft & Macro War Room",
    version="1.0.0",
    description="Pro League of Legends Fearless Draft simulator and GRID macro scouting platform.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class DraftEvalRequest(BaseModel):
    blue_team_id: str
    red_team_id: str
    game_number: int = Field(default=1, ge=1, le=5)
    fearless_locked: List[str] = Field(default_factory=list)
    bans_blue: List[str] = Field(default_factory=list)
    bans_red: List[str] = Field(default_factory=list)
    picks_blue: List[str] = Field(default_factory=list)
    picks_red: List[str] = Field(default_factory=list)
    perspective_side: str = Field(default="blue", pattern="^(blue|red)$")


class BriefingRequest(BaseModel):
    our_team_id: str
    enemy_team_id: str
    game_number: int = Field(default=1, ge=1, le=5)
    fearless_locked: List[str] = Field(default_factory=list)
    use_llm: bool = False


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "data_mode": data_mode,
        "series_indexed": engine.total_series,
        "games_indexed": engine.total_games,
        "teams": len(engine.teams),
        "champions": len(engine.champions),
    }


@app.get("/api/meta")
def meta() -> dict:
    return {
        "data_mode": data_mode,
        "series_indexed": engine.total_series,
        "games_indexed": engine.total_games,
        "teams_count": len(engine.teams),
        "champions_count": len(engine.champions),
        "draft_sequence": [
            {"seq": s, "side": side, "action": act, "label": lbl}
            for s, side, act, lbl in DRAFT_SEQUENCE
        ],
    }


@app.get("/api/teams")
def list_teams() -> dict:
    return {"teams": engine.list_teams()}


@app.get("/api/champions")
def list_champions() -> dict:
    return {"champions": engine.list_champions()}


@app.get("/api/teams/{team_id}/scouting")
def team_scouting(team_id: str) -> dict:
    try:
        return engine.get_team_scouting(team_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/teams/{team_id}/series-history")
def team_series_history(team_id: str) -> dict:
    try:
        return engine.get_team_series_history(team_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/matchup/pinch")
def series_pinch(
    enemy_team_id: str = Query(...),
    locked: str = Query(default=""),
) -> dict:
    locked_list = [c.strip() for c in locked.split(",") if c.strip()]
    try:
        return engine.compute_series_pinch(enemy_team_id, locked_list)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/draft/evaluate")
def evaluate_draft(req: DraftEvalRequest) -> dict:
    if req.blue_team_id not in engine.teams or req.red_team_id not in engine.teams:
        raise HTTPException(status_code=404, detail="Unknown blue_team_id or red_team_id")
    return engine.evaluate_draft(
        blue_team_id=req.blue_team_id,
        red_team_id=req.red_team_id,
        game_number=req.game_number,
        fearless_locked=req.fearless_locked,
        bans_blue=req.bans_blue,
        bans_red=req.bans_red,
        picks_blue=req.picks_blue,
        picks_red=req.picks_red,
        perspective_side=req.perspective_side,
    )


@app.post("/api/briefing")
def generate_briefing(req: BriefingRequest) -> dict:
    if req.our_team_id not in engine.teams or req.enemy_team_id not in engine.teams:
        raise HTTPException(status_code=404, detail="Unknown team_id")
    ours = engine.get_team_scouting(req.our_team_id)
    enemy = engine.get_team_scouting(req.enemy_team_id)
    pinch = engine.compute_series_pinch(req.enemy_team_id, req.fearless_locked)

    top_target = pinch["priority_target"]
    e_team = enemy["team"]
    o_team = ours["team"]
    e_macro = enemy["macro"]

    # Deterministic, instant 10-second stage briefing (works 100% offline, zero cost)
    bullets = [
        f"MATCHUP: {o_team['name']} ({int(o_team['win_rate']*100)}% WR, n={o_team['games']}) vs {e_team['name']} ({int(e_team['win_rate']*100)}% WR, n={e_team['games']}) — Fearless Game {req.game_number}.",
        f"PRIORITY BAN TARGETS: {', '.join(c['champion'] for c in enemy['top_picks'][:3])} (enemy highest-volume comfort picks).",
    ]
    if top_target:
        bullets.append(
            f"SERIES PINCH TARGET: {top_target['player_name']} ({top_target['role']}) — collapse risk {top_target['collapse_risk']}/100. {top_target['coach_note']}"
        )
    top_sc = int(round(e_macro["scuttle_top_share"] * 100))
    bullets.append(
        f"EARLY MACRO SCRIPT: Enemy secures {top_sc}% Topside / {100-top_sc}% Botside scuttles (n={e_macro['scuttle_n']}), "
        f"First Voidgrubs {int(e_macro['first_voidgrub_rate']*100)}% vs First Dragon {int(e_macro['first_dragon_rate']*100)}%, "
        f"avg game {e_macro['avg_duration_min']}m."
    )
    for ins in enemy["insights"][:2]:
        bullets.append(f"{ins['tag']}: {ins['title']} — {ins['detail']}")

    llm_summary: Optional[str] = None
    api_key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if req.use_llm and api_key:
        try:
            prompt = (
                "You are an LCS League of Legends Head Coach assistant. Using ONLY these aggregate stats, "
                "write a crisp 4-sentence pre-stage Fearless Draft & Macro game plan:\n" + "\n".join(bullets)
            )
            payload = json.dumps({
                "model": os.environ.get("OPENROUTER_MODEL", "z-ai/glm-5.3:free"),
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 220,
            }).encode("utf-8")
            http_req = urllib.request.Request(
                "https://openrouter.ai/api/v1/chat/completions",
                data=payload,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(http_req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                llm_summary = data["choices"][0]["message"]["content"].strip()
        except Exception:
            llm_summary = None

    return {
        "our_team": o_team["name"],
        "enemy_team": e_team["name"],
        "game_number": req.game_number,
        "locked_count": len(req.fearless_locked),
        "bullets": bullets,
        "llm_summary": llm_summary,
    }


if FRONTEND_DIST.is_dir():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
