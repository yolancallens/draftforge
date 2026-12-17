"""Automated backend tests verifying ETL role inference, Fearless lockout, win-rate engine, and API."""
from __future__ import annotations

import pathlib

from fastapi.testclient import TestClient

from backend.app import app
from backend.demo_seed import build_synthetic_db
from backend.engine import DraftForgeEngine
from etl.roles import infer_team_roles

client = TestClient(app)


def test_role_inference_uses_telemetry_and_priors():
    roster = [
        {"player_id": "1", "champion": "K'Sante", "gold": 13200, "jungle_objectives": 0, "plates_top": 3, "plates_mid": 0, "plates_bot": 0, "kills": 3, "assists": 4},
        {"player_id": "2", "champion": "Naafiri", "gold": 11900, "jungle_objectives": 7, "plates_top": 0, "plates_mid": 0, "plates_bot": 0, "kills": 5, "assists": 6},
        {"player_id": "3", "champion": "Orianna", "gold": 14100, "jungle_objectives": 0, "plates_top": 0, "plates_mid": 3, "plates_bot": 0, "kills": 4, "assists": 8},
        {"player_id": "4", "champion": "Ezreal", "gold": 15400, "jungle_objectives": 0, "plates_top": 0, "plates_mid": 0, "plates_bot": 3, "kills": 7, "assists": 5},
        {"player_id": "5", "champion": "Karma", "gold": 8100, "jungle_objectives": 0, "plates_top": 0, "plates_mid": 0, "plates_bot": 0, "kills": 0, "assists": 15},
    ]
    roles = infer_team_roles(roster)
    assert roles == {"1": "TOP", "2": "JGL", "3": "MID", "4": "BOT", "5": "SUP"}


def test_synthetic_engine_and_fearless_pinch(tmp_path: pathlib.Path):
    db = build_synthetic_db(tmp_path / "synth.sqlite")
    eng = DraftForgeEngine(db)
    assert eng.total_games == 12
    pinch_g1 = eng.compute_series_pinch("9002", [])
    pinch_g3 = eng.compute_series_pinch("9002", ["Ornn", "Gwen", "Skarner", "Ryze", "Varus"])
    assert pinch_g1["locked_count"] == 0
    assert pinch_g3["locked_count"] == 5
    # Locking comfort picks should never reduce average collapse risk
    avg_g1 = sum(r["collapse_risk"] for r in pinch_g1["roles"]) / len(pinch_g1["roles"])
    avg_g3 = sum(r["collapse_risk"] for r in pinch_g3["roles"]) / len(pinch_g3["roles"])
    assert avg_g3 > avg_g1


def test_api_endpoints_end_to_end():
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["status"] == "ok"

    teams = client.get("/api/teams").json()["teams"]
    assert len(teams) >= 2
    t1, t2 = teams[0]["team_id"], teams[1]["team_id"]

    scout = client.get(f"/api/teams/{t1}/scouting")
    assert scout.status_code == 200
    body = scout.json()
    assert len(body["roster"]) == 5
    assert "macro" in body and "insights" in body

    locked = ["Azir", "Orianna", "K'Sante", "Vi", "Sejuani"]
    ev = client.post(
        "/api/draft/evaluate",
        json={
            "blue_team_id": t1,
            "red_team_id": t2,
            "game_number": 3,
            "fearless_locked": locked,
            "bans_blue": ["Rumble"],
            "bans_red": ["Renekton"],
            "picks_blue": [],
            "picks_red": [],
            "perspective_side": "blue",
        },
    )
    assert ev.status_code == 200
    data = ev.json()
    assert 0.0 < data["blue_win_prob"] < 100.0
    assert abs(data["blue_win_prob"] + data["red_win_prob"] - 100.0) <= 0.2
    # Recommendations must NEVER suggest a Fearless-locked or already-banned champion
    forbidden = set(locked) | {"Rumble", "Renekton"}
    for rec in data["recommendations"]:
        assert rec["champion"] not in forbidden

    brief = client.post(
        "/api/briefing",
        json={"our_team_id": t1, "enemy_team_id": t2, "game_number": 3, "fearless_locked": locked},
    )
    assert brief.status_code == 200
    assert len(brief.json()["bullets"]) >= 3
