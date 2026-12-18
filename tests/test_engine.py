"""Automated backend tests verifying ETL role inference, Fearless lockout, win-rate engine, and API."""
from __future__ import annotations

import pathlib
import sqlite3

from fastapi.testclient import TestClient

import backend.app as backend_app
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


def _insert_history_game(
    conn: sqlite3.Connection,
    series_index: int,
    game_number: int,
    missing_draft: bool = False,
) -> None:
    game = dict(conn.execute("SELECT * FROM games WHERE game_id = 'demo-s1-g1'").fetchone())
    game_id = f"history-s{series_index}-g{game_number}"
    blue_team_id = "9001" if game_number == 1 else "9002"
    red_team_id = "9002" if blue_team_id == "9001" else "9001"
    game.update({
        "series_id": f"history-s{series_index}",
        "game_id": game_id,
        "game_number": game_number,
        "event": "History Test Cup",
        "started_at": f"2026-09-{series_index:02d}T{17 + game_number:02d}:00:00Z",
        "winner_team_id": blue_team_id,
        "blue_team_id": blue_team_id,
        "blue_team_name": "Demo Squad Alpha" if blue_team_id == "9001" else "Demo Rivals Beta",
        "red_team_id": red_team_id,
        "red_team_name": "Demo Squad Alpha" if red_team_id == "9001" else "Demo Rivals Beta",
    })
    columns = list(game)
    conn.execute(
        f"INSERT INTO games ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
        tuple(game[column] for column in columns),
    )

    if missing_draft:
        return

    team_side = "blue" if blue_team_id == "9001" else "red"
    opponent_id = "9002" if blue_team_id == "9001" else "9001"
    opponent_side = "red" if team_side == "blue" else "blue"
    actions = [
        (8, "ban", "Ban Z", "9001", team_side),
        (2, "ban", "Ban A", "9001", team_side),
        (14, "pick", "Pick Z", "9001", team_side),
        (7, "pick", "Pick A", "9001", team_side),
        (1, "ban", "Opponent Ban", opponent_id, opponent_side),
    ]
    conn.executemany(
        "INSERT INTO draft_actions VALUES (?,?,?,?,?,?,?,?)",
        [
            (f"history-s{series_index}", game_id, game_number, seq, action, team_id, side, champion)
            for seq, action, champion, team_id, side in actions
        ],
    )


def _build_history_test_db(db_path: pathlib.Path) -> pathlib.Path:
    build_synthetic_db(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    for series_index in range(5, 11):
        game_count = 2 if series_index == 10 else 1
        for game_number in range(1, game_count + 1):
            _insert_history_game(
                conn,
                series_index,
                game_number,
                missing_draft=series_index == 9,
            )

    placeholder_game = dict(conn.execute("SELECT * FROM games WHERE game_id = 'demo-s1-g1'").fetchone())
    placeholder_game.update({
        "series_id": "placeholder-series",
        "game_id": "placeholder-g1",
        "started_at": "2026-09-11T18:00:00Z",
        "winner_team_id": "9004",
        "blue_team_id": "9003",
        "blue_team_name": "Placeholder Account Team",
        "red_team_id": "9004",
        "red_team_name": "Placeholder Opponent",
    })
    columns = list(placeholder_game)
    conn.execute(
        f"INSERT INTO games ({', '.join(columns)}) VALUES ({', '.join('?' for _ in columns)})",
        tuple(placeholder_game[column] for column in columns),
    )

    source_player = dict(conn.execute("SELECT * FROM player_games LIMIT 1").fetchone())
    for player_id, player_name, role in (
        ("test-account", "Test Placeholder", "TOP"),
        ("regular-account", "Regular Starter", "TOP"),
        ("lectest-account", "LECTest Placeholder", "JGL"),
    ):
        player = dict(source_player)
        player.update({
            "series_id": "placeholder-series",
            "game_id": "placeholder-g1",
            "game_number": 1,
            "team_id": "9003",
            "team_name": "Placeholder Account Team",
            "side": "blue",
            "player_id": player_id,
            "player_name": player_name,
            "role": role,
            "champion": "Gnar",
            "won": 0,
        })
        player_columns = list(player)
        conn.execute(
            f"INSERT INTO player_games ({', '.join(player_columns)}) "
            f"VALUES ({', '.join('?' for _ in player_columns)})",
            tuple(player[column] for column in player_columns),
        )

    conn.commit()
    conn.close()
    return db_path


def test_team_series_history_api_returns_recent_games_and_drafts(tmp_path: pathlib.Path, monkeypatch):
    db = _build_history_test_db(tmp_path / "history.sqlite")
    monkeypatch.setattr(backend_app, "engine", DraftForgeEngine(db))

    response = client.get("/api/teams/9001/series-history")
    assert response.status_code == 200
    body = response.json()
    assert body["team_id"] == "9001"
    assert body["team_name"] == "Demo Squad Alpha"
    series = body["series"]
    assert len(series) == 8
    assert [item["series_id"] for item in series] == [
        "history-s10", "history-s9", "history-s8", "history-s7",
        "history-s6", "history-s5", "demo-s4", "demo-s3",
    ]

    latest_games = series[0]["games"]
    assert [game["game_number"] for game in latest_games] == [1, 2]
    assert [game["side"] for game in latest_games] == ["blue", "red"]
    assert [game["opponent"] for game in latest_games] == ["Demo Rivals Beta"] * 2
    assert [game["won"] for game in latest_games] == [True, False]
    assert latest_games[0]["bans"] == ["Ban A", "Ban Z"]
    assert latest_games[0]["picks"] == ["Pick A", "Pick Z"]

    game_without_draft = series[1]["games"][0]
    assert game_without_draft["bans"] == []
    assert game_without_draft["picks"] == []


def test_team_series_history_api_rejects_unknown_team(tmp_path: pathlib.Path, monkeypatch):
    db = _build_history_test_db(tmp_path / "history.sqlite")
    monkeypatch.setattr(backend_app, "engine", DraftForgeEngine(db))

    response = client.get("/api/teams/missing-team/series-history")
    assert response.status_code == 404


def test_starters_exclude_test_accounts_even_when_a_role_has_only_placeholders(
    tmp_path: pathlib.Path,
    monkeypatch,
):
    db = _build_history_test_db(tmp_path / "history.sqlite")
    monkeypatch.setattr(backend_app, "engine", DraftForgeEngine(db))

    response = client.get("/api/teams/9003/scouting")
    assert response.status_code == 200
    starters = response.json()["roster"]
    assert [(starter["role"], starter["player_name"]) for starter in starters] == [
        ("TOP", "Regular Starter"),
    ]
    assert all(
        not starter["player_name"].lower().startswith(("test", "lectest"))
        for starter in starters
    )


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
