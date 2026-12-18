"""Fearless Draft & Macro Scouting Analytics Engine over GRID pro LoL telemetry.

Loads derived statistics from the gitignored local SQLite cache (.cache/draftforge.sqlite)
built by etl/build_index.py, with transparent Bayesian shrinkage, exact sample sizes (n=),
and zero black-box weights.
"""
from __future__ import annotations

import math
import pathlib
import sqlite3
from collections import Counter, defaultdict
from typing import Any, Dict, List, Optional, Set, Tuple

from etl.roles import CHAMPION_ROLES, ROLES

DDRAGON_VERSION = "15.20.1"

DDRAGON_KEY_OVERRIDES: Dict[str, str] = {
    "Aurelion Sol": "AurelionSol",
    "Bel'Veth": "Belveth",
    "Cho'Gath": "Chogath",
    "Dr. Mundo": "DrMundo",
    "Fiddlesticks": "Fiddlesticks",
    "Jarvan IV": "JarvanIV",
    "Kai'Sa": "Kaisa",
    "Kha'Zix": "Khazix",
    "Kog'Maw": "KogMaw",
    "K'Sante": "KSante",
    "LeBlanc": "Leblanc",
    "Lee Sin": "LeeSin",
    "Master Yi": "MasterYi",
    "Miss Fortune": "MissFortune",
    "Nunu & Willump": "Nunu",
    "Rek'Sai": "RekSai",
    "Renata Glasc": "Renata",
    "Tahm Kench": "TahmKench",
    "Twisted Fate": "TwistedFate",
    "Vel'Koz": "Velkoz",
    "Wukong": "MonkeyKing",
    "Xin Zhao": "XinZhao",
}

# Authentic 20-step League of Legends pro draft sequence
DRAFT_SEQUENCE: List[Tuple[int, str, str, str]] = [
    (1, "blue", "ban", "BB1"), (2, "red", "ban", "RB1"),
    (3, "blue", "ban", "BB2"), (4, "red", "ban", "RB2"),
    (5, "blue", "ban", "BB3"), (6, "red", "ban", "RB3"),
    (7, "blue", "pick", "BP1"), (8, "red", "pick", "RP1"),
    (9, "red", "pick", "RP2"), (10, "blue", "pick", "BP2"),
    (11, "blue", "pick", "BP3"), (12, "red", "pick", "RP3"),
    (13, "red", "ban", "RB4"), (14, "blue", "ban", "BB4"),
    (15, "red", "ban", "RB5"), (16, "blue", "ban", "BB5"),
    (17, "red", "pick", "RP4"), (18, "blue", "pick", "BP4"),
    (19, "blue", "pick", "BP5"), (20, "red", "pick", "RP5"),
]


def champion_icon_url(name: str) -> str:
    key = DDRAGON_KEY_OVERRIDES.get(name)
    if not key:
        key = "".join(ch for ch in name if ch.isalnum())
    return f"https://ddragon.leagueoflegends.com/cdn/{DDRAGON_VERSION}/img/champion/{key}.png"


def shrink_rate(wins: float, games: float, prior: float = 0.50, k: float = 6.0) -> float:
    """Empirical-Bayes smoothed win rate preventing 1-game 100% distortions."""
    return (wins + k * prior) / (games + k) if (games + k) > 0 else prior


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-12.0, min(12.0, x))))


class DraftForgeEngine:
    def __init__(self, db_path: pathlib.Path):
        self.db_path = db_path
        self.total_games = 0
        self.total_series = 0
        self.teams: Dict[str, dict] = {}
        self.team_series_history: Dict[str, List[dict]] = {}
        self.champions: Dict[str, dict] = {}
        self.team_rosters: Dict[str, Dict[str, dict]] = {}
        self.team_champ_stats: Dict[str, Dict[str, dict]] = defaultdict(dict)
        self.team_ban_by: Dict[str, Counter] = defaultdict(Counter)
        self.team_ban_against: Dict[str, Counter] = defaultdict(Counter)
        self.team_first_picks: Dict[str, Counter] = defaultdict(Counter)
        self.team_fearless_split: Dict[str, dict] = {}
        self.team_macro: Dict[str, dict] = {}
        self.team_kill_points: Dict[str, List[dict]] = defaultdict(list)
        self.synergy: Dict[Tuple[str, str], List[int]] = defaultdict(lambda: [0, 0])  # [wins, games]
        self.matchup: Dict[Tuple[str, str], List[int]] = defaultdict(lambda: [0, 0])  # (c1, c2) -> c1 wins vs c2
        self.role_matchup: Dict[Tuple[str, str, str], List[int]] = defaultdict(lambda: [0, 0])  # (role, c1, c2)
        self._load()

    def _load(self) -> None:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        games = [dict(r) for r in cur.execute("SELECT * FROM games ORDER BY started_at ASC").fetchall()]
        drafts = [dict(r) for r in cur.execute("SELECT * FROM draft_actions").fetchall()]
        pgs = [dict(r) for r in cur.execute("SELECT * FROM player_games").fetchall()]
        kills = [dict(r) for r in cur.execute("SELECT * FROM early_kills").fetchall()]
        conn.close()

        self.total_games = len(games)
        self.total_series = len({g["series_id"] for g in games})
        game_by_id = {g["game_id"]: g for g in games}

        drafts_by_game_team: Dict[Tuple[str, str], List[dict]] = defaultdict(list)
        for draft in drafts:
            drafts_by_game_team[(draft["game_id"], draft["team_id"])].append(draft)

        series_by_team: Dict[str, Dict[str, dict]] = defaultdict(dict)
        for game in games:
            for team_id, side, opponent_id, opponent_name in (
                (game["blue_team_id"], "blue", game["red_team_id"], game["red_team_name"]),
                (game["red_team_id"], "red", game["blue_team_id"], game["blue_team_name"]),
            ):
                series_id = game["series_id"]
                series = series_by_team[team_id].setdefault(series_id, {
                    "series_id": series_id,
                    "started_at": game["started_at"] or "",
                    "event": game["event"],
                    "games": [],
                })
                started_at = game["started_at"] or ""
                if started_at >= series["started_at"]:
                    series["started_at"] = started_at
                    series["event"] = game["event"]

                actions = sorted(
                    drafts_by_game_team.get((game["game_id"], team_id), []),
                    key=lambda action: (action["seq"] is None, action["seq"] or 0),
                )
                series["games"].append({
                    "game_id": game["game_id"],
                    "game_number": int(game["game_number"]),
                    "started_at": started_at,
                    "side": side,
                    "opponent_id": opponent_id,
                    "opponent": opponent_name,
                    "won": game["winner_team_id"] == team_id,
                    "bans": [action["champion"] for action in actions if action["action_type"] == "ban"],
                    "picks": [action["champion"] for action in actions if action["action_type"] == "pick"],
                })

        self.team_series_history = {}
        for team_id, team_series in series_by_team.items():
            sorted_series = list(team_series.values())
            for series in sorted_series:
                series["games"].sort(
                    key=lambda game: (game["game_number"], game["started_at"], game["game_id"])
                )
            sorted_series.sort(
                key=lambda series: (series["started_at"], series["series_id"]),
                reverse=True,
            )
            self.team_series_history[team_id] = sorted_series

        # 1. Team summaries, side splits, macro stats, fearless game splits
        t_acc: Dict[str, dict] = defaultdict(lambda: {
            "team_id": "", "name": "", "games": 0, "wins": 0, "series_ids": set(),
            "blue_games": 0, "blue_wins": 0, "red_games": 0, "red_wins": 0,
            "g12_games": 0, "g12_wins": 0, "g3p_games": 0, "g3p_wins": 0,
            "events": Counter(), "latest_date": "", "latest_event": "",
            "fb_wins": 0, "fb_sec_sum": 0, "fb_sec_n": 0,
            "first_dragon": 0, "first_voidgrub": 0,
            "dragons_sum": 0, "voidgrubs_sum": 0, "heralds_sum": 0, "barons_sum": 0,
            "scuttle_top": 0, "scuttle_bot": 0,
            "plates_top": 0, "plates_mid": 0, "plates_bot": 0,
            "dur_sum": 0, "short_games": 0, "short_wins": 0, "long_games": 0, "long_wins": 0,
            "kills_sum": 0, "deaths_sum": 0,
        })

        for g in games:
            for side, tid_k, name_k, opp_kills_k in (
                ("blue", "blue_team_id", "blue_team_name", "red_kills"),
                ("red", "red_team_id", "red_team_name", "blue_kills"),
            ):
                tid = g[tid_k]
                a = t_acc[tid]
                a["team_id"] = tid
                a["name"] = g[name_k]
                a["games"] += 1
                a["series_ids"].add(g["series_id"])
                won = 1 if g["winner_team_id"] == tid else 0
                a["wins"] += won
                if side == "blue":
                    a["blue_games"] += 1
                    a["blue_wins"] += won
                else:
                    a["red_games"] += 1
                    a["red_wins"] += won
                if g["game_number"] <= 2:
                    a["g12_games"] += 1
                    a["g12_wins"] += won
                else:
                    a["g3p_games"] += 1
                    a["g3p_wins"] += won
                a["events"][g["event"]] += 1
                if g["started_at"] >= a["latest_date"]:
                    a["latest_date"] = g["started_at"]
                    a["latest_event"] = g["event"]
                if g["first_blood_team_id"] == tid:
                    a["fb_wins"] += 1
                    if g["first_blood_sec"]:
                        a["fb_sec_sum"] += g["first_blood_sec"]
                        a["fb_sec_n"] += 1
                if g["first_dragon_team_id"] == tid:
                    a["first_dragon"] += 1
                if g["first_voidgrub_team_id"] == tid:
                    a["first_voidgrub"] += 1
                a["dragons_sum"] += g[f"{side}_dragons"]
                a["voidgrubs_sum"] += g[f"{side}_voidgrubs"]
                a["heralds_sum"] += g[f"{side}_heralds"]
                a["barons_sum"] += g[f"{side}_barons"]
                a["scuttle_top"] += g[f"{side}_scuttle_top"]
                a["scuttle_bot"] += g[f"{side}_scuttle_bot"]
                a["plates_top"] += g[f"{side}_plates_top"]
                a["plates_mid"] += g[f"{side}_plates_mid"]
                a["plates_bot"] += g[f"{side}_plates_bot"]
                a["kills_sum"] += g[f"{side}_kills"]
                a["deaths_sum"] += g[opp_kills_k]
                dur = g["duration_s"] or 1800
                a["dur_sum"] += dur
                if dur <= 1740:  # <= 29m
                    a["short_games"] += 1
                    a["short_wins"] += won
                elif dur >= 2040:  # >= 34m
                    a["long_games"] += 1
                    a["long_wins"] += won

        for tid, a in t_acc.items():
            n = max(1, a["games"])
            st_tot = a["scuttle_top"] + a["scuttle_bot"]
            pl_tot = a["plates_top"] + a["plates_mid"] + a["plates_bot"]
            self.teams[tid] = {
                "team_id": tid,
                "name": a["name"],
                "games": a["games"],
                "series": len(a["series_ids"]),
                "wins": a["wins"],
                "win_rate": round(a["wins"] / n, 4),
                "blue_games": a["blue_games"],
                "blue_wr": round(a["blue_wins"] / max(1, a["blue_games"]), 4),
                "red_games": a["red_games"],
                "red_wr": round(a["red_wins"] / max(1, a["red_games"]), 4),
                "g12_games": a["g12_games"],
                "g12_wr": round(a["g12_wins"] / max(1, a["g12_games"]), 4),
                "g3p_games": a["g3p_games"],
                "g3p_wr": round(a["g3p_wins"] / max(1, a["g3p_games"]), 4) if a["g3p_games"] else None,
                "latest_event": a["latest_event"],
                "latest_date": a["latest_date"][:10],
                "is_c9": "cloud9" in a["name"].lower(),
            }
            self.team_macro[tid] = {
                "games": a["games"],
                "first_blood_rate": round(a["fb_wins"] / n, 4),
                "avg_fb_sec": round(a["fb_sec_sum"] / a["fb_sec_n"], 1) if a["fb_sec_n"] else None,
                "first_dragon_rate": round(a["first_dragon"] / n, 4),
                "first_voidgrub_rate": round(a["first_voidgrub"] / n, 4),
                "avg_dragons": round(a["dragons_sum"] / n, 2),
                "avg_voidgrubs": round(a["voidgrubs_sum"] / n, 2),
                "avg_heralds": round(a["heralds_sum"] / n, 2),
                "avg_barons": round(a["barons_sum"] / n, 2),
                "scuttle_top_share": round(a["scuttle_top"] / st_tot, 4) if st_tot else 0.5,
                "scuttle_bot_share": round(a["scuttle_bot"] / st_tot, 4) if st_tot else 0.5,
                "scuttle_n": st_tot,
                "plates_top_share": round(a["plates_top"] / pl_tot, 4) if pl_tot else 0.33,
                "plates_mid_share": round(a["plates_mid"] / pl_tot, 4) if pl_tot else 0.33,
                "plates_bot_share": round(a["plates_bot"] / pl_tot, 4) if pl_tot else 0.34,
                "plates_n": pl_tot,
                "avg_duration_min": round(a["dur_sum"] / n / 60.0, 1),
                "early_wr": round(a["short_wins"] / a["short_games"], 4) if a["short_games"] else None,
                "early_n": a["short_games"],
                "late_wr": round(a["long_wins"] / a["long_games"], 4) if a["long_games"] else None,
                "late_n": a["long_games"],
                "avg_kills": round(a["kills_sum"] / n, 1),
                "avg_deaths": round(a["deaths_sum"] / n, 1),
            }

        # 2. Early kill heatmap points per team (capped to latest 160 points per team for fast rendering)
        kills_by_team: Dict[str, List[dict]] = defaultdict(list)
        for k in kills:
            # Normalize Summoner's Rift coordinates (~0..15000) to [0..1]
            nx = max(0.0, min(1.0, k["x"] / 15000.0))
            ny = max(0.0, min(1.0, k["y"] / 15000.0))
            kills_by_team[k["team_id"]].append({
                "x": round(nx, 3),
                "y": round(ny, 3),
                "sec": k["game_sec"],
                "fb": bool(k["is_first_blood"]),
            })
        for tid, pts in kills_by_team.items():
            self.team_kill_points[tid] = pts[-180:]

        # 3. Draft bans / first-pick priority + global champion ban counts
        champ_bans = Counter()
        for d in drafts:
            g = game_by_id.get(d["game_id"])
            if not g:
                continue
            tid = d["team_id"]
            opp_id = g["red_team_id"] if tid == g["blue_team_id"] else g["blue_team_id"]
            ch = d["champion"]
            if d["action_type"] == "ban":
                champ_bans[ch] += 1
                self.team_ban_by[tid][ch] += 1
                self.team_ban_against[opp_id][ch] += 1
            elif d["action_type"] == "pick" and d["seq"] in (7, 8, 9):
                self.team_first_picks[tid][ch] += 1

        # 4. Player-game stats, champion meta, synergies, counter matchups, fearless pools
        champ_picks = Counter()
        champ_wins = Counter()
        champ_role_counts: Dict[str, Counter] = defaultdict(Counter)
        champ_g12 = Counter()
        champ_g3p = Counter()

        by_game_side: Dict[str, Dict[str, List[dict]]] = defaultdict(lambda: {"blue": [], "red": []})
        team_player_champs: Dict[str, Dict[str, Dict[str, dict]]] = defaultdict(lambda: defaultdict(dict))
        team_player_meta: Dict[str, Dict[str, dict]] = defaultdict(dict)
        team_champ_acc: Dict[str, Dict[str, dict]] = defaultdict(lambda: defaultdict(lambda: {"games": 0, "wins": 0, "g12": 0, "g3p": 0, "roles": Counter()}))

        for pg in pgs:
            g = game_by_id.get(pg["game_id"])
            if not g:
                continue
            ch = pg["champion"]
            role = pg["role"]
            tid = pg["team_id"]
            pid = pg["player_id"]
            won = int(pg["won"])
            gnum = int(pg["game_number"])

            champ_picks[ch] += 1
            champ_wins[ch] += won
            champ_role_counts[ch][role] += 1
            if gnum <= 2:
                champ_g12[ch] += 1
            else:
                champ_g3p[ch] += 1

            by_game_side[pg["game_id"]][pg["side"]].append(pg)

            tc = team_champ_acc[tid][ch]
            tc["games"] += 1
            tc["wins"] += won
            if gnum <= 2:
                tc["g12"] += 1
            else:
                tc["g3p"] += 1
            tc["roles"][role] += 1

            pm = team_player_meta[tid].get(pid)
            if pm is None:
                pm = {"player_id": pid, "player_name": pg["player_name"], "role_counts": Counter(), "games": 0, "wins": 0, "latest_at": ""}
                team_player_meta[tid][pid] = pm
            pm["role_counts"][role] += 1
            pm["games"] += 1
            pm["wins"] += won
            if g["started_at"] >= pm["latest_at"]:
                pm["latest_at"] = g["started_at"]
                pm["player_name"] = pg["player_name"]

            pc = team_player_champs[tid][pid].get(ch)
            if pc is None:
                pc = {"champion": ch, "games": 0, "wins": 0, "kills": 0, "deaths": 0, "assists": 0, "g12_games": 0, "g3p_games": 0, "g3p_wins": 0}
                team_player_champs[tid][pid][ch] = pc
            pc["games"] += 1
            pc["wins"] += won
            pc["kills"] += pg["kills"]
            pc["deaths"] += pg["deaths"]
            pc["assists"] += pg["assists"]
            if gnum <= 2:
                pc["g12_games"] += 1
            else:
                pc["g3p_games"] += 1
                pc["g3p_wins"] += won

        # Build synergy & counter matchup tables
        for _gid, sides in by_game_side.items():
            for sname, opp_sname in (("blue", "red"), ("red", "blue")):
                mine = sides[sname]
                theirs = sides[opp_sname]
                if len(mine) != 5 or len(theirs) != 5:
                    continue
                won = int(mine[0]["won"])
                # Ally synergies (unordered pair)
                for i in range(5):
                    for j in range(i + 1, 5):
                        c1, c2 = sorted((mine[i]["champion"], mine[j]["champion"]))
                        entry = self.synergy[(c1, c2)]
                        entry[0] += won
                        entry[1] += 1
                # Direct matchups (all pairs + same-role lane matchups)
                their_by_role = {p["role"]: p["champion"] for p in theirs}
                for p in mine:
                    c1 = p["champion"]
                    opp_lane = their_by_role.get(p["role"])
                    if opp_lane and opp_lane != c1:
                        rm = self.role_matchup[(p["role"], c1, opp_lane)]
                        rm[0] += won
                        rm[1] += 1
                    for q in theirs:
                        c2 = q["champion"]
                        if c1 != c2:
                            m = self.matchup[(c1, c2)]
                            m[0] += won
                            m[1] += 1

        # Global champion catalog
        all_champs = set(champ_picks.keys()) | set(champ_bans.keys())
        tot_g = max(1, self.total_games)
        for ch in sorted(all_champs):
            p_cnt = champ_picks[ch]
            b_cnt = champ_bans[ch]
            w_cnt = champ_wins[ch]
            rc = champ_role_counts[ch]
            if rc:
                primary_role = rc.most_common(1)[0][0]
                flex_roles = [r for r, c in rc.most_common() if c >= max(2, int(p_cnt * 0.12))]
                if primary_role not in flex_roles:
                    flex_roles.insert(0, primary_role)
            else:
                pri = CHAMPION_ROLES.get(ch, ["MID"])
                primary_role = pri[0]
                flex_roles = list(pri)

            self.champions[ch] = {
                "name": ch,
                "icon": champion_icon_url(ch),
                "primary_role": primary_role,
                "roles": flex_roles,
                "picks": p_cnt,
                "bans": b_cnt,
                "wins": w_cnt,
                "win_rate": round(w_cnt / p_cnt, 4) if p_cnt else 0.5,
                "presence": round((p_cnt + b_cnt) / tot_g, 4),
                "g12_picks": champ_g12[ch],
                "g3p_picks": champ_g3p[ch],
                "fearless_surge": round((champ_g3p[ch] / max(1, p_cnt)), 3),
            }

        # Store per-team champion stats & active 5-man rosters (latest player per role)
        for tid, cmap in team_champ_acc.items():
            for ch, st in cmap.items():
                self.team_champ_stats[tid][ch] = {
                    "champion": ch,
                    "icon": champion_icon_url(ch),
                    "games": st["games"],
                    "wins": st["wins"],
                    "win_rate": round(st["wins"] / st["games"], 4),
                    "g12_games": st["g12"],
                    "g3p_games": st["g3p"],
                    "role": st["roles"].most_common(1)[0][0] if st["roles"] else self.champions.get(ch, {}).get("primary_role", "MID"),
                }

        for tid, pmap in team_player_meta.items():
            by_role: Dict[str, List[dict]] = defaultdict(list)
            for pid, pm in pmap.items():
                main_role = pm["role_counts"].most_common(1)[0][0]
                champs_sorted = sorted(
                    team_player_champs[tid][pid].values(),
                    key=lambda x: (x["games"], x["wins"]),
                    reverse=True,
                )
                formatted_champs = []
                for c in champs_sorted:
                    kda = (c["kills"] + c["assists"]) / max(1, c["deaths"])
                    formatted_champs.append({
                        "champion": c["champion"],
                        "icon": champion_icon_url(c["champion"]),
                        "games": c["games"],
                        "wins": c["wins"],
                        "win_rate": round(c["wins"] / c["games"], 4),
                        "kda": round(kda, 2),
                        "g12_games": c["g12_games"],
                        "g3p_games": c["g3p_games"],
                    })
                by_role[main_role].append({
                    "player_id": pid,
                    "player_name": pm["player_name"],
                    "role": main_role,
                    "games": pm["games"],
                    "wins": pm["wins"],
                    "win_rate": round(pm["wins"] / max(1, pm["games"]), 4),
                    "latest_at": pm["latest_at"],
                    "unique_champions": len(formatted_champs),
                    "champions": formatted_champs,
                })
            # Pick the genuine active starter per role: exclude broadcast test accounts and short emergency subs
            roster_map: Dict[str, dict] = {}
            for r in ROLES:
                cands = [
                    x for x in by_role.get(r, [])
                    if not (str(x["player_name"] or "").lower().startswith(("lectest", "test")))
                ]
                if cands:
                    max_g = max(x["games"] for x in cands)
                    latest_year = max(x["latest_at"][:4] for x in cands)
                    # Prefer a regular starter (>=25% of role games) from the latest active year
                    cands.sort(
                        key=lambda x: (
                            1 if (x["latest_at"][:4] == latest_year and x["games"] >= max(6, int(max_g * 0.25))) else 0,
                            x["latest_at"][:7] if x["games"] >= max(6, int(max_g * 0.25)) else "",
                            x["games"],
                        ),
                        reverse=True,
                    )
                    roster_map[r] = cands[0]
            self.team_rosters[tid] = roster_map

    def list_teams(self) -> List[dict]:
        teams = list(self.teams.values())
        # Put Cloud9 Kia first, then sort by games played descending
        teams.sort(key=lambda t: (0 if t["is_c9"] else 1, -t["games"], t["name"]))
        return teams

    def list_champions(self) -> List[dict]:
        return sorted(self.champions.values(), key=lambda c: (-c["presence"], -c["picks"], c["name"]))

    def get_team_series_history(self, team_id: str) -> dict:
        if team_id not in self.teams:
            raise KeyError(f"Unknown team_id: {team_id}")
        return {
            "team_id": team_id,
            "team_name": self.teams[team_id]["name"],
            "series": self.team_series_history.get(team_id, [])[:8],
        }

    def get_team_scouting(self, team_id: str) -> dict:
        if team_id not in self.teams:
            raise KeyError(f"Unknown team_id: {team_id}")
        team = self.teams[team_id]
        macro = self.team_macro[team_id]
        roster = [self.team_rosters[team_id][r] for r in ROLES if r in self.team_rosters[team_id]]

        n = max(1, team["games"])
        bans_by = [
            {"champion": ch, "icon": champion_icon_url(ch), "count": cnt, "rate": round(cnt / n, 3)}
            for ch, cnt in self.team_ban_by[team_id].most_common(8)
        ]
        bans_against = [
            {"champion": ch, "icon": champion_icon_url(ch), "count": cnt, "rate": round(cnt / n, 3)}
            for ch, cnt in self.team_ban_against[team_id].most_common(8)
        ]
        first_picks = [
            {"champion": ch, "icon": champion_icon_url(ch), "count": cnt, "rate": round(cnt / n, 3),
             "win_rate": self.team_champ_stats[team_id].get(ch, {}).get("win_rate", 0.5)}
            for ch, cnt in self.team_first_picks[team_id].most_common(8)
        ]
        top_picks = sorted(
            self.team_champ_stats[team_id].values(),
            key=lambda x: (x["games"], x["wins"]),
            reverse=True,
        )[:12]

        # Fearless Game 3-5 pivot picks (champions played disproportionately in Games 3-5)
        fearless_pivots = sorted(
            [c for c in self.team_champ_stats[team_id].values() if c["g3p_games"] >= 1],
            key=lambda x: (x["g3p_games"], x["win_rate"]),
            reverse=True,
        )[:8]

        insights = self._generate_coach_insights(team, macro, roster, bans_against, top_picks)

        return {
            "team": team,
            "macro": macro,
            "roster": roster,
            "bans_by": bans_by,
            "bans_against": bans_against,
            "first_picks": first_picks,
            "top_picks": top_picks,
            "fearless_pivots": fearless_pivots,
            "early_kills": self.team_kill_points.get(team_id, []),
            "insights": insights,
        }

    def _generate_coach_insights(
        self,
        team: dict,
        macro: dict,
        roster: List[dict],
        bans_against: List[dict],
        top_picks: List[dict],
    ) -> List[dict]:
        """Data-backed plain-English 'How to Win' counter-strategies with exact n= sample sizes."""
        out: List[dict] = []
        tname = team["name"]

        # 1. Must-Ban Comfort Carry / Signature Pick
        high_wr_sigs = [c for c in top_picks if c["games"] >= 4 and c["win_rate"] >= 0.58]
        if high_wr_sigs:
            sig = max(high_wr_sigs, key=lambda c: c["games"] * c["win_rate"])
            out.append({
                "tag": "PHASE 1 BAN",
                "severity": "high",
                "title": f"Deny {sig['champion']} ({sig['role']})",
                "detail": (
                    f"{tname} holds a {int(sig['win_rate']*100)}% win rate on {sig['champion']} "
                    f"across n={sig['games']} games ({sig['wins']}W-{sig['games']-sig['wins']}L). "
                    f"Removing it in Phase 1 breaks their highest-confidence comfort opener."
                ),
                "sample_n": sig["games"],
            })

        # 2. Fearless Pool Collapse Target (Game 3-5 vulnerability)
        pinch = self.compute_series_pinch(team["team_id"], [])
        if pinch["roles"]:
            top_target = max(pinch["roles"], key=lambda r: r["collapse_risk"])
            out.append({
                "tag": "FEARLESS PINCH",
                "severity": "high",
                "title": f"Target {top_target['player_name']} ({top_target['role']}) in Games 3–5",
                "detail": top_target["coach_note"],
                "sample_n": top_target["games"],
            })

        # 3. Jungle Pathing & Early Objective Trade
        if macro["scuttle_n"] >= 6:
            top_pct = int(round(macro["scuttle_top_share"] * 100))
            bot_pct = 100 - top_pct
            vg_pct = int(round(macro["first_voidgrub_rate"] * 100))
            dr_pct = int(round(macro["first_dragon_rate"] * 100))
            bias_side = "topside" if top_pct >= 53 else ("botside" if bot_pct >= 53 else "balanced")
            if bias_side == "topside":
                rec = "Contest 6:00 Voidgrubs with an early topside skirmisher or trade cross-map First Dragon + bot plates."
            elif bias_side == "botside":
                rec = "Draft a self-sufficient weakside bot lane and punish their botside pathing with uncontested Voidgrubs."
            else:
                rec = "They flex pathing based on lane priority — win Mid push at 3:15 to dictate first Scuttle."
            out.append({
                "tag": "MACRO PATHING",
                "severity": "medium",
                "title": f"Early Jungle Bias: {top_pct}% Top / {bot_pct}% Bot Scuttle",
                "detail": (
                    f"Across n={macro['games']} games ({macro['scuttle_n']} scuttles), {tname} secures "
                    f"First Voidgrubs {vg_pct}% vs First Dragon {dr_pct}%. {rec}"
                ),
                "sample_n": macro["games"],
            })

        # 4. Side Selection Advantage
        if team["blue_games"] >= 4 and team["red_games"] >= 4:
            diff = (team["blue_wr"] - team["red_wr"]) * 100
            if abs(diff) >= 6.0:
                weak_side = "Red" if diff > 0 else "Blue"
                strong_side = "Blue" if diff > 0 else "Red"
                out.append({
                    "tag": "SIDE SELECTION",
                    "severity": "medium",
                    "title": f"Force {tname} onto {weak_side} Side ({abs(diff):.0f}% WR gap)",
                    "detail": (
                        f"{tname} wins {int(team['blue_wr']*100)}% on Blue (n={team['blue_games']}) vs "
                        f"{int(team['red_wr']*100)}% on Red (n={team['red_games']}). Prioritize taking "
                        f"{strong_side} side on side-selection games."
                    ),
                    "sample_n": team["games"],
                })

        # 5. Game Tempo / Scaling Window
        if macro["early_n"] >= 3 and macro["late_n"] >= 3 and macro["early_wr"] is not None and macro["late_wr"] is not None:
            e_wr, l_wr = int(macro["early_wr"] * 100), int(macro["late_wr"] * 100)
            if e_wr - l_wr >= 10:
                out.append({
                    "tag": "TEMPO WINDOW",
                    "severity": "low",
                    "title": f"Outscale Past 32 Minutes ({e_wr}% early vs {l_wr}% late)",
                    "detail": (
                        f"{tname} dominates fast games <=29m ({e_wr}% WR, n={macro['early_n']}) "
                        f"but drops to {l_wr}% WR in games >=34m (n={macro['late_n']}). Draft waveclear & scaling."
                    ),
                    "sample_n": macro["early_n"] + macro["late_n"],
                })
            elif l_wr - e_wr >= 10:
                out.append({
                    "tag": "TEMPO WINDOW",
                    "severity": "low",
                    "title": f"Accelerate Before 29 Minutes ({e_wr}% early vs {l_wr}% late)",
                    "detail": (
                        f"{tname} thrives in late teamfights >=34m ({l_wr}% WR, n={macro['late_n']}) "
                        f"but sits at {e_wr}% WR in sub-29m games (n={macro['early_n']}). Draft early snowballs."
                    ),
                    "sample_n": macro["early_n"] + macro["late_n"],
                })

        return out[:5]

    def compute_series_pinch(self, team_id: str, locked_champions: List[str]) -> dict:
        """ORIGINAL TWIST #1: Fearless Bo5 Pool Collapse Analyzer.

        Measures how severely each enemy role's champion pool collapses once `locked_champions`
        (from Games 1..N + active bans) are removed, exposing the exact Game 3-5 pinch target.
        """
        if team_id not in self.teams:
            raise KeyError(f"Unknown team_id: {team_id}")
        locked = set(locked_champions)
        roster = self.team_rosters.get(team_id, {})
        role_cards: List[dict] = []

        for role in ROLES:
            p = roster.get(role)
            if not p:
                continue
            champs = p["champions"]
            total_g = max(1, p["games"])
            # Top-2 comfort concentration (how reliant is this player on their top 2 champs?)
            top2_games = sum(c["games"] for c in champs[:2])
            top2_share = top2_games / total_g

            top2_wins = sum(c["wins"] for c in champs[:2])
            top2_wr = top2_wins / max(1, top2_games)

            rest_champs = champs[2:]
            rest_games = sum(c["games"] for c in rest_champs)
            rest_wins = sum(c["wins"] for c in rest_champs)
            rest_wr = (rest_wins / rest_games) if rest_games >= 2 else shrink_rate(rest_wins, rest_games, 0.45, 4.0)
            wr_cliff = round((top2_wr - rest_wr) * 100, 1)

            available = [c for c in champs if c["champion"] not in locked]
            locked_hits = [c for c in champs if c["champion"] in locked]
            proven_left = [c for c in available if c["games"] >= 2]
            comfort_left_share = sum(c["games"] for c in available[:3]) / total_g

            # Collapse Risk Score (0-100): combines top-2 concentration, locked comfort hits, & WR cliff
            locked_share = sum(c["games"] for c in locked_hits) / total_g
            risk = (
                35.0 * min(1.0, top2_share / 0.55)
                + 35.0 * min(1.0, locked_share / 0.45)
                + 20.0 * max(0.0, min(1.0, (wr_cliff + 5.0) / 30.0))
                + 10.0 * max(0.0, 1.0 - len(proven_left) / 5.0)
            )
            risk_score = int(round(max(5.0, min(99.0, risk))))

            top_names = ", ".join(c["champion"] for c in available[:2]) if available else "None proven"
            if wr_cliff > 4 and rest_games >= 2:
                note = (
                    f"{p['player_name']} plays top-2 picks in {int(top2_share*100)}% of games "
                    f"({int(top2_wr*100)}% WR, n={top2_games}) vs {int(rest_wr*100)}% WR off-comfort (n={rest_games}). "
                    f"Pinching {top_names} triggers a -{wr_cliff:.0f}% Fearless cliff."
                )
            else:
                note = (
                    f"{p['player_name']} has {len(proven_left)} proven picks (n>=2) remaining "
                    f"(top available: {top_names}; {len(locked_hits)} comfort picks already locked)."
                )

            role_cards.append({
                "role": role,
                "player_id": p["player_id"],
                "player_name": p["player_name"],
                "games": p["games"],
                "unique_champions": p["unique_champions"],
                "top2_share": round(top2_share, 3),
                "top2_wr": round(top2_wr, 3),
                "off_comfort_wr": round(rest_wr, 3),
                "wr_cliff_pct": wr_cliff,
                "proven_remaining": len(proven_left),
                "locked_comfort_count": len(locked_hits),
                "comfort_left_share": round(comfort_left_share, 3),
                "collapse_risk": risk_score,
                "top_available": available[:4],
                "locked_hits": [c["champion"] for c in locked_hits[:4]],
                "coach_note": note,
            })

        role_cards.sort(key=lambda r: -r["collapse_risk"])
        return {
            "team_id": team_id,
            "team_name": self.teams[team_id]["name"],
            "locked_count": len(locked),
            "priority_target": role_cards[0] if role_cards else None,
            "roles": role_cards,
        }

    def _assign_picks_to_roles(self, team_id: str, picks: List[str]) -> Dict[str, str]:
        """Map drafted champion list cleanly onto roles using roster history + champion priors."""
        roster = self.team_rosters.get(team_id, {})
        assigned: Dict[str, str] = {}
        used_roles: Set[str] = set()
        for ch in picks:
            best_role = None
            best_val = -1e9
            for r in ROLES:
                if r in used_roles:
                    continue
                val = 0.0
                if r in roster:
                    for pc in roster[r]["champions"]:
                        if pc["champion"] == ch:
                            val += 5.0 + min(5.0, pc["games"] * 0.5)
                cinfo = self.champions.get(ch)
                if cinfo:
                    if cinfo["primary_role"] == r:
                        val += 3.5
                    elif r in cinfo["roles"]:
                        val += 2.0
                else:
                    pri = CHAMPION_ROLES.get(ch, [])
                    if pri and pri[0] == r:
                        val += 3.0
                    elif r in pri:
                        val += 1.5
                if val > best_val:
                    best_val = val
                    best_role = r
            if best_role:
                assigned[best_role] = ch
                used_roles.add(best_role)
        return assigned

    def _score_draft_state(
        self,
        blue_id: str,
        red_id: str,
        picks_blue: List[str],
        picks_red: List[str],
        unavailable: Set[str],
    ) -> Tuple[float, dict]:
        """Compute Blue-side predicted win probability + transparent 5-factor breakdown."""
        bt = self.teams.get(blue_id)
        rt = self.teams.get(red_id)

        # Factor 1: Team & Side Baseline (logit offset)
        b_base = shrink_rate(bt["blue_wr"] * bt["blue_games"], bt["blue_games"], 0.515, 10.0) if bt else 0.515
        r_base = shrink_rate(rt["red_wr"] * rt["red_games"], rt["red_games"], 0.485, 10.0) if rt else 0.485
        f_baseline = (b_base - r_base) * 1.4

        # Factor 2: Player-Champion Mastery + Global Meta Strength
        def roster_mastery(tid: str, picks: List[str]) -> float:
            total = 0.0
            tstats = self.team_champ_stats.get(tid, {})
            for ch in picks:
                gmeta = self.champions.get(ch)
                g_wr = shrink_rate(gmeta["wins"], gmeta["picks"], 0.50, 12.0) if gmeta else 0.50
                ts = tstats.get(ch)
                if ts:
                    t_wr = shrink_rate(ts["wins"], ts["games"], g_wr, 5.0)
                    comfort_bonus = min(0.06, ts["games"] * 0.008)
                else:
                    t_wr = g_wr
                    comfort_bonus = -0.015  # Unproven off-comfort pick penalty
                total += (t_wr - 0.50) * 1.3 + comfort_bonus
            return total

        f_mastery = roster_mastery(blue_id, picks_blue) - roster_mastery(red_id, picks_red)

        # Factor 3: Ally Champion Synergy Pairs
        def team_synergy(picks: List[str]) -> float:
            s = 0.0
            for i in range(len(picks)):
                for j in range(i + 1, len(picks)):
                    key = tuple(sorted((picks[i], picks[j])))
                    w, n = self.synergy.get(key, (0, 0))
                    if n >= 2:
                        s += (shrink_rate(w, n, 0.50, 8.0) - 0.50) * 1.4
            return s

        f_synergy = team_synergy(picks_blue) - team_synergy(picks_red)

        # Factor 4: Head-to-Head & Lane Counter Matchups
        b_roles = self._assign_picks_to_roles(blue_id, picks_blue)
        r_roles = self._assign_picks_to_roles(red_id, picks_red)
        f_matchup = 0.0
        for b_ch in picks_blue:
            for r_ch in picks_red:
                w, n = self.matchup.get((b_ch, r_ch), (0, 0))
                if n >= 2:
                    f_matchup += (shrink_rate(w, n, 0.50, 10.0) - 0.50) * 0.75
        for role in ROLES:
            if role in b_roles and role in r_roles:
                w, n = self.role_matchup.get((role, b_roles[role], r_roles[role]), (0, 0))
                if n >= 2:
                    f_matchup += (shrink_rate(w, n, 0.50, 6.0) - 0.50) * 1.6

        # Factor 5: Fearless Remaining Pool Depth for Unfilled Roles
        def unfilled_pool_strength(tid: str, filled_roles: Set[str]) -> float:
            roster = self.team_rosters.get(tid, {})
            val = 0.0
            for r in ROLES:
                if r in filled_roles or r not in roster:
                    continue
                avail = [c for c in roster[r]["champions"] if c["champion"] not in unavailable]
                proven = sum(1 for c in avail if c["games"] >= 2)
                best_wr = shrink_rate(avail[0]["wins"], avail[0]["games"], 0.50, 5.0) if avail else 0.44
                val += (best_wr - 0.50) * 0.6 + min(0.05, proven * 0.01)
            return val

        f_fearless = (
            unfilled_pool_strength(blue_id, set(b_roles.keys()))
            - unfilled_pool_strength(red_id, set(r_roles.keys()))
        )

        logit = f_baseline + f_mastery + f_synergy + f_matchup + f_fearless
        blue_prob = sigmoid(logit)

        # Convert logit contributions roughly into percentage-point explanations
        scale = blue_prob * (1.0 - blue_prob) * 100.0
        breakdown = {
            "team_side_baseline": round(f_baseline * scale, 2),
            "player_mastery": round(f_mastery * scale, 2),
            "team_synergy": round(f_synergy * scale, 2),
            "counter_matchups": round(f_matchup * scale, 2),
            "fearless_pool_depth": round(f_fearless * scale, 2),
        }
        return blue_prob, breakdown

    def evaluate_draft(
        self,
        blue_team_id: str,
        red_team_id: str,
        game_number: int,
        fearless_locked: List[str],
        bans_blue: List[str],
        bans_red: List[str],
        picks_blue: List[str],
        picks_red: List[str],
        perspective_side: str = "blue",
    ) -> dict:
        step_idx = len(bans_blue) + len(bans_red) + len(picks_blue) + len(picks_red)
        unavailable = set(fearless_locked) | set(bans_blue) | set(bans_red) | set(picks_blue) | set(picks_red)

        blue_prob, breakdown = self._score_draft_state(
            blue_team_id, red_team_id, picks_blue, picks_red, unavailable
        )
        red_prob = 1.0 - blue_prob

        next_step = None
        recommendations: List[dict] = []

        if step_idx < len(DRAFT_SEQUENCE):
            seq, turn_side, action_type, label = DRAFT_SEQUENCE[step_idx]
            next_step = {"seq": seq, "side": turn_side, "action": action_type, "label": label}
            acting_tid = blue_team_id if turn_side == "blue" else red_team_id
            enemy_tid = red_team_id if turn_side == "blue" else blue_team_id
            acting_picks = picks_blue if turn_side == "blue" else picks_red
            enemy_picks = picks_red if turn_side == "blue" else picks_blue
            acting_filled_roles = set(self._assign_picks_to_roles(acting_tid, acting_picks).keys())
            enemy_filled_roles = set(self._assign_picks_to_roles(enemy_tid, enemy_picks).keys())

            # Candidate pool: top 45 relevant champions (team pools + high presence)
            cand_set: Set[str] = set()
            for ch in list(self.team_champ_stats.get(acting_tid, {}).keys()):
                cand_set.add(ch)
            for ch in list(self.team_champ_stats.get(enemy_tid, {}).keys()):
                cand_set.add(ch)
            for c in self.list_champions()[:35]:
                cand_set.add(c["name"])
            candidates = [ch for ch in cand_set if ch not in unavailable and ch in self.champions]

            scored: List[dict] = []
            base_acting_prob = blue_prob if turn_side == "blue" else red_prob

            if action_type == "pick":
                for ch in candidates:
                    cinfo = self.champions[ch]
                    # Only recommend champions that fit an unfilled role
                    open_roles = [r for r in cinfo["roles"] if r not in acting_filled_roles]
                    if not open_roles:
                        continue
                    nb = picks_blue + [ch] if turn_side == "blue" else picks_blue
                    nr = picks_red + [ch] if turn_side == "red" else picks_red
                    new_b, _ = self._score_draft_state(blue_team_id, red_team_id, nb, nr, unavailable | {ch})
                    new_acting = new_b if turn_side == "blue" else (1.0 - new_b)
                    delta = (new_acting - base_acting_prob) * 100.0

                    ts = self.team_champ_stats.get(acting_tid, {}).get(ch)
                    es = self.team_champ_stats.get(enemy_tid, {}).get(ch)
                    # Small steal bonus if enemy loves this champ in an open role
                    steal_note = ""
                    if es and es["games"] >= 3 and es["role"] not in enemy_filled_roles:
                        delta += min(1.8, es["games"] * 0.25)
                        steal_note = f" Also denies enemy comfort ({es['games']}g)."

                    if ts:
                        reason = f"Team mastery: {int(ts['win_rate']*100)}% WR (n={ts['games']}) in {open_roles[0]}.{steal_note}"
                        sample_n = ts["games"]
                    else:
                        reason = f"High meta fit ({int(cinfo['win_rate']*100)}% pro WR, n={cinfo['picks']}) for open {open_roles[0]}.{steal_note}"
                        sample_n = cinfo["picks"]

                    scored.append({
                        "champion": ch,
                        "icon": cinfo["icon"],
                        "role": open_roles[0],
                        "action": "pick",
                        "win_delta_pct": round(delta, 2),
                        "projected_wr": round(new_acting * 100.0, 1),
                        "sample_n": sample_n,
                        "reason": reason,
                    })
            else:
                # Ban recommendation: remove enemy's strongest open-role comfort + pinch threats
                for ch in candidates:
                    es = self.team_champ_stats.get(enemy_tid, {}).get(ch)
                    cinfo = self.champions[ch]
                    enemy_open = [r for r in cinfo["roles"] if r not in enemy_filled_roles]
                    if not enemy_open:
                        continue
                    # Simulate enemy getting this champ vs banning it
                    nb_if_enemy = picks_blue + [ch] if enemy_tid == blue_team_id else picks_blue
                    nr_if_enemy = picks_red + [ch] if enemy_tid == red_team_id else picks_red
                    b_threat, _ = self._score_draft_state(blue_team_id, red_team_id, nb_if_enemy, nr_if_enemy, unavailable | {ch})
                    acting_if_enemy = b_threat if turn_side == "blue" else (1.0 - b_threat)
                    threat_delta = (base_acting_prob - acting_if_enemy) * 100.0

                    # Plus direct Fearless pool-collapse gain from banning ch
                    b_after_ban, _ = self._score_draft_state(blue_team_id, red_team_id, picks_blue, picks_red, unavailable | {ch})
                    acting_after_ban = b_after_ban if turn_side == "blue" else (1.0 - b_after_ban)
                    pinch_gain = (acting_after_ban - base_acting_prob) * 100.0

                    ban_by_opp_cnt = self.team_ban_against.get(enemy_tid, Counter()).get(ch, 0)
                    total_val = threat_delta + pinch_gain * 2.5 + min(2.0, ban_by_opp_cnt * 0.15)
                    if es and es["games"] >= 2:
                        reason = (
                            f"Enemy signature ({int(es['win_rate']*100)}% WR, n={es['games']}) in open {enemy_open[0]}; "
                            f"banned against them {ban_by_opp_cnt}x."
                        )
                        sample_n = es["games"]
                    else:
                        reason = f"High pro priority ({int(cinfo['presence']*100)}% presence, n={cinfo['picks']}); threatens open {enemy_open[0]}."
                        sample_n = cinfo["picks"]

                    scored.append({
                        "champion": ch,
                        "icon": cinfo["icon"],
                        "role": enemy_open[0],
                        "action": "ban",
                        "win_delta_pct": round(total_val, 2),
                        "projected_wr": round(acting_after_ban * 100.0, 1),
                        "sample_n": sample_n,
                        "reason": reason,
                    })

            scored.sort(key=lambda x: -x["win_delta_pct"])
            recommendations = scored[:5]

        enemy_for_perspective = red_team_id if perspective_side == "blue" else blue_team_id
        enemy_pinch = self.compute_series_pinch(enemy_for_perspective, list(unavailable))

        return {
            "game_number": game_number,
            "step_index": step_idx,
            "draft_complete": step_idx >= len(DRAFT_SEQUENCE),
            "next_step": next_step,
            "blue_win_prob": round(blue_prob * 100.0, 1),
            "red_win_prob": round(red_prob * 100.0, 1),
            "factor_breakdown_blue_pct": breakdown,
            "blue_roles": self._assign_picks_to_roles(blue_team_id, picks_blue),
            "red_roles": self._assign_picks_to_roles(red_team_id, picks_red),
            "recommendations": recommendations,
            "enemy_pinch": enemy_pinch,
        }
