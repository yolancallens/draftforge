"""Synthetic fallback SQLite builder so tests and fresh clones run cleanly without GRID files."""
from __future__ import annotations

import pathlib
import sqlite3

SYNTHETIC_TEAMS = [
    ("9001", "Demo Squad Alpha", [("p1", "Vanguard", "TOP", ["K'Sante", "Renekton", "Gnar", "Ambessa"]),
                                  ("p2", "Tempo", "JGL", ["Vi", "Sejuani", "Wukong", "Xin Zhao"]),
                                  ("p3", "Arcane", "MID", ["Orianna", "Azir", "Taliyah", "Syndra"]),
                                  ("p4", "Pulse", "BOT", ["Ezreal", "Kai'Sa", "Lucian", "Corki"]),
                                  ("p5", "Aegis", "SUP", ["Alistar", "Nautilus", "Rakan", "Rell"])]),
    ("9002", "Demo Rivals Beta", [("p6", "Titan", "TOP", ["Ornn", "Gwen", "K'Sante", "Rumble"]),
                                  ("p7", "Stride", "JGL", ["Skarner", "Maokai", "Viego", "Vi"]),
                                  ("p8", "Nova", "MID", ["Ryze", "Ahri", "Viktor", "Azir"]),
                                  ("p9", "Spark", "BOT", ["Varus", "Jhin", "Xayah", "Ezreal"]),
                                  ("p10", "Ward", "SUP", ["Leona", "Braum", "Milio", "Nautilus"])]),
]


def build_synthetic_db(out_db: pathlib.Path) -> pathlib.Path:
    out_db.parent.mkdir(parents=True, exist_ok=True)
    if out_db.exists():
        out_db.unlink()
    conn = sqlite3.connect(out_db)
    conn.executescript("""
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
    """)

    t1_id, t1_name, t1_roster = SYNTHETIC_TEAMS[0]
    t2_id, t2_name, t2_roster = SYNTHETIC_TEAMS[1]

    for s_idx in range(1, 5):
        sid = f"demo-s{s_idx}"
        for gnum in range(1, 4):
            gid = f"{sid}-g{gnum}"
            blue_t = (t1_id, t1_name, t1_roster) if (s_idx + gnum) % 2 == 0 else (t2_id, t2_name, t2_roster)
            red_t = (t2_id, t2_name, t2_roster) if blue_t[0] == t1_id else (t1_id, t1_name, t1_roster)
            winner_id = blue_t[0] if gnum != 2 else red_t[0]
            conn.execute(
                """INSERT INTO games VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    sid, gid, gnum, "16.17", "Synthetic Demo Cup", "Playoffs",
                    f"2026-09-0{s_idx}T18:00:00Z", 1720 + gnum * 140,
                    winner_id, blue_t[0], blue_t[1], red_t[0], red_t[1],
                    blue_t[0], 4200.0 + gnum * 1800.0, 10800.0 - gnum * 1900.0, 260,
                    red_t[0], blue_t[0], 2, 3, 4, 2, 1, 0, 1, 0,
                    3, 1, 1, 3, 4, 2, 1, 1, 2, 4, 16, 11, 61000, 54000,
                ),
            )
            for seq, (side, tid, ch) in enumerate([
                ("blue", blue_t[0], "Rumble"), ("red", red_t[0], "Azir"),
                ("blue", blue_t[0], "Skarner"), ("red", red_t[0], "Orianna"),
                ("blue", blue_t[0], "Ryze"), ("red", red_t[0], "Vi"),
            ], 1):
                conn.execute(
                    "INSERT INTO draft_actions VALUES (?,?,?,?,?,?,?,?)",
                    (sid, gid, gnum, seq, "ban", tid, side, ch),
                )
            for side, (tid, tname, roster) in (("blue", blue_t), ("red", red_t)):
                won = 1 if tid == winner_id else 0
                for idx, (pid, pname, role, pool) in enumerate(roster):
                    ch = pool[(gnum - 1) % len(pool)]
                    conn.execute(
                        "INSERT INTO player_games VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (sid, gid, gnum, tid, tname, side, pid, pname, role, ch, won, 4, 2, 7, 12000, 1 if idx == 1 else 0, 1, 0),
                    )
                    conn.execute(
                        "INSERT INTO draft_actions VALUES (?,?,?,?,?,?,?,?)",
                        (sid, gid, gnum, 7 + idx, "pick", tid, side, ch),
                    )
            conn.execute(
                "INSERT INTO early_kills VALUES (?,?,?,?,?,?,?,?)",
                (sid, gid, blue_t[0], "blue", 260, 4200.0 + gnum * 1500.0, 10500.0 - gnum * 1500.0, 1),
            )
    conn.commit()
    conn.close()
    return out_db
