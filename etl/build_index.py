"""Streaming ETL that parses all valid GRID LoL .jsonl.zst series into a local .cache SQLite DB.

Strictly obeys LICENSE.md:
- Reads from STL_DATA_DIR (kept outside this repository).
- Writes derived SQLite index into .cache/draftforge.sqlite (gitignored).
- Never modifies or copies raw GRID files into this repository.
"""
from __future__ import annotations

import csv
import json
import os
import pathlib
import sqlite3
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from typing import Any, Dict, List, Optional, Tuple

import zstandard

from etl.roles import ROLES, infer_team_roles

DEFAULT_DATA_DIRS = [
    os.environ.get("STL_DATA_DIR", ""),
    str(pathlib.Path(__file__).resolve().parents[2] / "stl-hackathon-2026-grid-starter"),
    str(pathlib.Path(__file__).resolve().parents[2] / "grid-starter"),
]


def resolve_data_dir(cli_path: Optional[str] = None) -> pathlib.Path:
    candidates = ([cli_path] if cli_path else []) + DEFAULT_DATA_DIRS
    for c in candidates:
        if c and (pathlib.Path(c) / "meta" / "games.csv").is_file():
            return pathlib.Path(c)
    raise FileNotFoundError(
        "GRID starter dataset not found. Set STL_DATA_DIR to your local clone of "
        "stl-hackathon-2026-grid-starter."
    )


def _extract_game_id_from_event(ev: dict) -> Optional[str]:
    ss = ev.get("seriesState")
    if isinstance(ss, dict):
        games = ss.get("games")
        if isinstance(games, list) and games:
            return games[-1].get("id")
    delta = ev.get("seriesStateDelta")
    if isinstance(delta, dict):
        games = delta.get("games")
        if isinstance(games, list) and games:
            return games[-1].get("id")
    return None


def _extract_clock_sec(ev: dict) -> Optional[int]:
    ss = ev.get("seriesState")
    if isinstance(ss, dict):
        games = ss.get("games")
        if isinstance(games, list) and games:
            clk = games[-1].get("clock")
            if isinstance(clk, dict) and clk.get("currentSeconds") is not None:
                return int(clk["currentSeconds"])
    return None


def parse_series_file(args: Tuple[str, str, Dict[str, dict]]) -> Dict[str, Any]:
    """Parse one .jsonl.zst LoL series feed by streaming line-by-line."""
    series_id, file_path, valid_games_meta = args
    path = pathlib.Path(file_path)
    if not path.is_file():
        return {"series_id": series_id, "games": [], "drafts": [], "player_games": [], "early_kills": []}

    # Track per-game macro events keyed by game_id
    macro: Dict[str, dict] = {}
    early_kills_by_game: Dict[str, List[dict]] = defaultdict(list)
    player_obj_counts: Dict[str, Dict[str, dict]] = defaultdict(
        lambda: defaultdict(lambda: {"jungle_objectives": 0, "scuttle_top": 0, "scuttle_bot": 0, "plates_top": 0, "plates_mid": 0, "plates_bot": 0, "fb_kill": 0})
    )
    rolled_back_games = set()
    final_games_state: Dict[str, dict] = {}
    current_game_id: Optional[str] = None

    def get_macro(gid: str) -> dict:
        m = macro.get(gid)
        if m is None:
            m = {
                "first_blood_team_id": None,
                "first_blood_x": None,
                "first_blood_y": None,
                "first_blood_sec": None,
                "first_dragon_team_id": None,
                "first_voidgrub_team_id": None,
                "dragons": Counter(),
                "voidgrubs": Counter(),
                "heralds": Counter(),
                "barons": Counter(),
                "scuttle_top": Counter(),
                "scuttle_bot": Counter(),
                "plates_top": Counter(),
                "plates_mid": Counter(),
                "plates_bot": Counter(),
            }
            macro[gid] = m
        return m

    with zstandard.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            env = json.loads(line)
            for ev in env.get("events", []):
                etype = ev.get("type", "")
                if etype == "series-!started-game":
                    tid = (ev.get("target") or {}).get("id")
                    if tid:
                        rolled_back_games.add(tid)
                    continue

                if etype == "series-started-game":
                    gid = (ev.get("target") or {}).get("id") or _extract_game_id_from_event(ev)
                    if gid:
                        current_game_id = gid

                # Capture full game snapshots (the latest valid full snapshot per game has box score + draftActions)
                if ev.get("includesFullState") and isinstance(ev.get("seriesState"), dict):
                    ss = ev["seriesState"]
                    if ss.get("valid", True) is not False:
                        for g in ss.get("games") or []:
                            gid = g.get("id")
                            if gid and gid in valid_games_meta:
                                final_games_state[gid] = g

                gid = _extract_game_id_from_event(ev) or current_game_id
                if not gid or gid in rolled_back_games:
                    continue

                actor = ev.get("actor") or {}
                actor_state = actor.get("state") or {}
                team_id = actor_state.get("teamId")
                player_id = actor.get("id") if actor.get("type") == "player" else None

                if etype == "player-killed-player" and team_id:
                    m = get_macro(gid)
                    sec = _extract_clock_sec(ev)
                    ag = actor_state.get("game") or {}
                    tg = (ev.get("target") or {}).get("state", {}).get("game") or {}
                    pos = tg.get("position") or ag.get("position") or {}
                    px, py = pos.get("x"), pos.get("y")
                    is_fb = bool(ag.get("firstKill")) or (m["first_blood_team_id"] is None)
                    if is_fb and m["first_blood_team_id"] is None:
                        m["first_blood_team_id"] = str(team_id)
                        m["first_blood_x"] = px
                        m["first_blood_y"] = py
                        m["first_blood_sec"] = sec
                        if player_id:
                            player_obj_counts[gid][str(player_id)]["fb_kill"] = 1
                    if sec is not None and sec <= 900 and px is not None and py is not None:
                        early_kills_by_game[gid].append({
                            "series_id": series_id,
                            "game_id": gid,
                            "team_id": str(team_id),
                            "side": actor_state.get("side", ""),
                            "game_sec": sec,
                            "x": float(px),
                            "y": float(py),
                            "is_first_blood": 1 if is_fb else 0,
                        })

                elif etype == "player-completed-slayDragon" and team_id:
                    m = get_macro(gid)
                    m["dragons"][str(team_id)] += 1
                    if m["first_dragon_team_id"] is None:
                        m["first_dragon_team_id"] = str(team_id)
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["jungle_objectives"] += 1

                elif etype == "player-completed-slayVoidGrub" and team_id:
                    m = get_macro(gid)
                    m["voidgrubs"][str(team_id)] += 1
                    if m["first_voidgrub_team_id"] is None:
                        m["first_voidgrub_team_id"] = str(team_id)
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["jungle_objectives"] += 1

                elif etype == "player-completed-slayRiftHerald" and team_id:
                    m = get_macro(gid)
                    m["heralds"][str(team_id)] += 1
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["jungle_objectives"] += 1

                elif etype == "player-completed-slayBaron" and team_id:
                    m = get_macro(gid)
                    m["barons"][str(team_id)] += 1
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["jungle_objectives"] += 1

                elif etype == "player-completed-slayRiftScuttlerTop" and team_id:
                    m = get_macro(gid)
                    m["scuttle_top"][str(team_id)] += 1
                    if player_id:
                        pinfo = player_obj_counts[gid][str(player_id)]
                        pinfo["jungle_objectives"] += 2
                        pinfo["scuttle_top"] += 1

                elif etype == "player-completed-slayRiftScuttlerBot" and team_id:
                    m = get_macro(gid)
                    m["scuttle_bot"][str(team_id)] += 1
                    if player_id:
                        pinfo = player_obj_counts[gid][str(player_id)]
                        pinfo["jungle_objectives"] += 2
                        pinfo["scuttle_bot"] += 1

                elif etype.startswith("player-completed-destroyTurretPlateTop") and team_id:
                    get_macro(gid)["plates_top"][str(team_id)] += 1
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["plates_top"] += 1
                elif etype.startswith("player-completed-destroyTurretPlateMid") and team_id:
                    get_macro(gid)["plates_mid"][str(team_id)] += 1
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["plates_mid"] += 1
                elif etype.startswith("player-completed-destroyTurretPlateBot") and team_id:
                    get_macro(gid)["plates_bot"][str(team_id)] += 1
                    if player_id:
                        player_obj_counts[gid][str(player_id)]["plates_bot"] += 1

    games_out: List[dict] = []
    drafts_out: List[dict] = []
    pg_out: List[dict] = []
    kills_out: List[dict] = []

    for gid, gmeta in valid_games_meta.items():
        if gid in rolled_back_games:
            continue
        gstate = final_games_state.get(gid)
        if not gstate:
            continue

        teams = gstate.get("teams") or []
        blue = next((t for t in teams if t.get("side") == "blue"), None)
        red = next((t for t in teams if t.get("side") == "red"), None)
        if not blue or not red:
            continue

        blue_id, red_id = str(blue["id"]), str(red["id"])
        winner_id = gmeta["winner_team_id"]
        if not winner_id:
            winner_id = blue_id if blue.get("won") else (red_id if red.get("won") else "")
        if not winner_id:
            continue

        m = get_macro(gid)
        dur = (gstate.get("clock") or {}).get("currentSeconds") or 0
        gnum = int(gmeta["game_number"])

        games_out.append({
            "series_id": series_id,
            "game_id": gid,
            "game_number": gnum,
            "patch": gmeta["patch"],
            "event": gmeta["event"],
            "stage": gmeta["stage"],
            "started_at": gmeta["started_at"],
            "duration_s": int(dur),
            "winner_team_id": str(winner_id),
            "blue_team_id": blue_id,
            "blue_team_name": gmeta["blue_name"],
            "red_team_id": red_id,
            "red_team_name": gmeta["red_name"],
            "first_blood_team_id": m["first_blood_team_id"] or "",
            "first_blood_x": m["first_blood_x"],
            "first_blood_y": m["first_blood_y"],
            "first_blood_sec": m["first_blood_sec"],
            "first_dragon_team_id": m["first_dragon_team_id"] or "",
            "first_voidgrub_team_id": m["first_voidgrub_team_id"] or "",
            "blue_dragons": m["dragons"][blue_id],
            "red_dragons": m["dragons"][red_id],
            "blue_voidgrubs": m["voidgrubs"][blue_id],
            "red_voidgrubs": m["voidgrubs"][red_id],
            "blue_heralds": m["heralds"][blue_id],
            "red_heralds": m["heralds"][red_id],
            "blue_barons": m["barons"][blue_id],
            "red_barons": m["barons"][red_id],
            "blue_scuttle_top": m["scuttle_top"][blue_id],
            "blue_scuttle_bot": m["scuttle_bot"][blue_id],
            "red_scuttle_top": m["scuttle_top"][red_id],
            "red_scuttle_bot": m["scuttle_bot"][red_id],
            "blue_plates_top": m["plates_top"][blue_id],
            "blue_plates_mid": m["plates_mid"][blue_id],
            "blue_plates_bot": m["plates_bot"][blue_id],
            "red_plates_top": m["plates_top"][red_id],
            "red_plates_mid": m["plates_mid"][red_id],
            "red_plates_bot": m["plates_bot"][red_id],
            "blue_kills": int(blue.get("kills") or blue.get("score") or 0),
            "red_kills": int(red.get("kills") or red.get("score") or 0),
            "blue_gold": int(blue.get("netWorth") or blue.get("money") or 0),
            "red_gold": int(red.get("netWorth") or red.get("money") or 0),
        })

        # Ordered draft actions (seq 1..20)
        side_by_team = {blue_id: "blue", red_id: "red"}
        for da in gstate.get("draftActions") or []:
            drafter_id = str((da.get("drafter") or {}).get("id") or "")
            champ = (da.get("draftable") or {}).get("name") or ""
            if drafter_id and champ:
                drafts_out.append({
                    "series_id": series_id,
                    "game_id": gid,
                    "game_number": gnum,
                    "seq": int(da.get("sequenceNumber") or 0),
                    "action_type": str(da.get("type") or ""),
                    "team_id": drafter_id,
                    "side": side_by_team.get(drafter_id, ""),
                    "champion": champ,
                })

        # Player rows + per-game role inference
        for t, tname in ((blue, gmeta["blue_name"]), (red, gmeta["red_name"])):
            tid = str(t["id"])
            side = t.get("side", "")
            won = 1 if tid == str(winner_id) else 0
            plist = []
            for p in t.get("players") or []:
                pid = str(p.get("id") or "")
                ch = (p.get("character") or {}).get("name") or ""
                if not pid or not ch:
                    continue
                pobj = player_obj_counts[gid].get(pid, {})
                plist.append({
                    "player_id": pid,
                    "player_name": (p.get("name") or "").strip(),
                    "champion": ch,
                    "kills": int(p.get("kills") or 0),
                    "deaths": int(p.get("deaths") or 0),
                    "assists": int(p.get("killAssistsGiven") or 0),
                    "gold": int(p.get("totalMoneyEarned") or p.get("netWorth") or p.get("money") or 0),
                    "jungle_objectives": pobj.get("jungle_objectives", 0),
                    "scuttle_top": pobj.get("scuttle_top", 0),
                    "scuttle_bot": pobj.get("scuttle_bot", 0),
                    "plates_top": pobj.get("plates_top", 0),
                    "plates_mid": pobj.get("plates_mid", 0),
                    "plates_bot": pobj.get("plates_bot", 0),
                    "fb_kill": pobj.get("fb_kill", 0),
                })
            roles_map = infer_team_roles(plist)
            for p in plist:
                pg_out.append({
                    "series_id": series_id,
                    "game_id": gid,
                    "game_number": gnum,
                    "team_id": tid,
                    "team_name": tname,
                    "side": side,
                    "player_id": p["player_id"],
                    "player_name": p["player_name"],
                    "role": roles_map.get(p["player_id"], "MID"),
                    "champion": p["champion"],
                    "won": won,
                    "kills": p["kills"],
                    "deaths": p["deaths"],
                    "assists": p["assists"],
                    "gold": p["gold"],
                    "fb_kill": p["fb_kill"],
                    "scuttle_top": p["scuttle_top"],
                    "scuttle_bot": p["scuttle_bot"],
                })

        kills_out.extend(early_kills_by_game.get(gid, []))

    return {
        "series_id": series_id,
        "games": games_out,
        "drafts": drafts_out,
        "player_games": pg_out,
        "early_kills": kills_out,
    }


def build_sqlite(data_dir: pathlib.Path, out_db: pathlib.Path, workers: int = 6) -> dict:
    t0 = time.time()
    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()

    # Load series metadata (event, stage, file)
    series_meta: Dict[str, dict] = {}
    with open(data_dir / "lol" / "series.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            series_meta[r["series_id"]] = r

    # Canonical latest team names from meta/teams.csv
    team_names: Dict[str, str] = {}
    with open(data_dir / "meta" / "teams.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] == "lol":
                team_names[r["team_id"]] = r["name"]

    # Group valid finished LoL games by series_id
    by_series: Dict[str, Dict[str, dict]] = defaultdict(dict)
    with open(data_dir / "meta" / "games.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["title"] != "lol" or r["session_valid"] != "True" or r["finished"] != "True":
                continue
            sid = r["series_id"]
            if sid not in series_meta:
                continue
            t1_id, t2_id = r["team1_id"], r["team2_id"]
            if r["team1_side"] == "blue":
                b_id, r_id = t1_id, t2_id
                b_name = team_names.get(b_id, r["team1_name"])
                r_name = team_names.get(r_id, r["team2_name"])
            else:
                b_id, r_id = t2_id, t1_id
                b_name = team_names.get(b_id, r["team2_name"])
                r_name = team_names.get(r_id, r["team1_name"])
            by_series[sid][r["game_id"]] = {
                "game_number": r["game_number"],
                "patch": r["patch"],
                "started_at": r["started_at"],
                "winner_team_id": r["winner_team_id"],
                "blue_name": b_name,
                "red_name": r_name,
                "event": series_meta[sid]["event"],
                "stage": series_meta[sid]["stage"],
            }

    tasks = [
        (sid, str(data_dir / series_meta[sid]["file"]), gmap)
        for sid, gmap in sorted(by_series.items())
    ]

    all_games: List[dict] = []
    all_drafts: List[dict] = []
    all_pgs: List[dict] = []
    all_kills: List[dict] = []

    with ProcessPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(parse_series_file, tasks, chunksize=8):
            all_games.extend(res["games"])
            all_drafts.extend(res["drafts"])
            all_pgs.extend(res["player_games"])
            all_kills.extend(res["early_kills"])

    # Stabilize every player's primary role using majority vote across all games
    player_role_votes: Dict[str, Counter] = defaultdict(Counter)
    for pg in all_pgs:
        player_role_votes[pg["player_id"]][pg["role"]] += 1
    canonical_role = {
        pid: votes.most_common(1)[0][0] for pid, votes in player_role_votes.items()
    }
    # Re-resolve per-game team roles preferring canonical player roles so roles stay consistent
    games_pgs: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
    for pg in all_pgs:
        games_pgs[(pg["game_id"], pg["team_id"])].append(pg)
    for (_gid, _tid), roster in games_pgs.items():
        if len(roster) == 5:
            votes = [canonical_role.get(p["player_id"], p["role"]) for p in roster]
            if len(set(votes)) == 5:
                for p, r in zip(roster, votes):
                    p["role"] = r

    conn = sqlite3.connect(out_db)
    conn.executescript("""
        PRAGMA journal_mode=WAL;
        CREATE TABLE games (
            series_id TEXT, game_id TEXT PRIMARY KEY, game_number INTEGER,
            patch TEXT, event TEXT, stage TEXT, started_at TEXT, duration_s INTEGER,
            winner_team_id TEXT, blue_team_id TEXT, blue_team_name TEXT,
            red_team_id TEXT, red_team_name TEXT,
            first_blood_team_id TEXT, first_blood_x REAL, first_blood_y REAL, first_blood_sec INTEGER,
            first_dragon_team_id TEXT, first_voidgrub_team_id TEXT,
            blue_dragons INTEGER, red_dragons INTEGER,
            blue_voidgrubs INTEGER, red_voidgrubs INTEGER,
            blue_heralds INTEGER, red_heralds INTEGER,
            blue_barons INTEGER, red_barons INTEGER,
            blue_scuttle_top INTEGER, blue_scuttle_bot INTEGER,
            red_scuttle_top INTEGER, red_scuttle_bot INTEGER,
            blue_plates_top INTEGER, blue_plates_mid INTEGER, blue_plates_bot INTEGER,
            red_plates_top INTEGER, red_plates_mid INTEGER, red_plates_bot INTEGER,
            blue_kills INTEGER, red_kills INTEGER, blue_gold INTEGER, red_gold INTEGER
        );
        CREATE TABLE draft_actions (
            series_id TEXT, game_id TEXT, game_number INTEGER, seq INTEGER,
            action_type TEXT, team_id TEXT, side TEXT, champion TEXT
        );
        CREATE TABLE player_games (
            series_id TEXT, game_id TEXT, game_number INTEGER,
            team_id TEXT, team_name TEXT, side TEXT,
            player_id TEXT, player_name TEXT, role TEXT, champion TEXT,
            won INTEGER, kills INTEGER, deaths INTEGER, assists INTEGER,
            gold INTEGER, fb_kill INTEGER, scuttle_top INTEGER, scuttle_bot INTEGER
        );
        CREATE TABLE early_kills (
            series_id TEXT, game_id TEXT, team_id TEXT, side TEXT,
            game_sec INTEGER, x REAL, y REAL, is_first_blood INTEGER
        );
        CREATE INDEX idx_games_blue ON games(blue_team_id);
        CREATE INDEX idx_games_red ON games(red_team_id);
        CREATE INDEX idx_games_series ON games(series_id);
        CREATE INDEX idx_draft_game ON draft_actions(game_id);
        CREATE INDEX idx_draft_team ON draft_actions(team_id, action_type, champion);
        CREATE INDEX idx_pg_team ON player_games(team_id, role, champion);
        CREATE INDEX idx_pg_player ON player_games(player_id, champion);
        CREATE INDEX idx_pg_game ON player_games(game_id);
        CREATE INDEX idx_kills_team ON early_kills(team_id);
    """)

    if all_games:
        cols = list(all_games[0].keys())
        conn.executemany(
            f"INSERT INTO games ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            [[g[c] for c in cols] for g in all_games],
        )
    if all_drafts:
        cols = list(all_drafts[0].keys())
        conn.executemany(
            f"INSERT INTO draft_actions ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            [[d[c] for c in cols] for d in all_drafts],
        )
    if all_pgs:
        cols = list(all_pgs[0].keys())
        conn.executemany(
            f"INSERT INTO player_games ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            [[p[c] for c in cols] for p in all_pgs],
        )
    if all_kills:
        cols = list(all_kills[0].keys())
        conn.executemany(
            f"INSERT INTO early_kills ({','.join(cols)}) VALUES ({','.join('?' for _ in cols)})",
            [[k[c] for c in cols] for k in all_kills],
        )

    conn.commit()
    conn.close()
    elapsed = time.time() - t0
    return {
        "series": len(by_series),
        "games": len(all_games),
        "draft_actions": len(all_drafts),
        "player_games": len(all_pgs),
        "early_kills": len(all_kills),
        "elapsed_s": round(elapsed, 2),
        "db_path": str(out_db),
    }


if __name__ == "__main__":
    data_dir = resolve_data_dir()
    out_db = pathlib.Path(__file__).resolve().parents[1] / ".cache" / "draftforge.sqlite"
    stats = build_sqlite(data_dir, out_db)
    print(json.dumps(stats, indent=2))
