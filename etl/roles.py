"""Pro League of Legends role inference combining GRID in-game signals with champion priors."""
from __future__ import annotations

from itertools import permutations
from typing import Dict, List, Tuple

ROLES: Tuple[str, ...] = ("TOP", "JGL", "MID", "BOT", "SUP")

# Concise pro-play champion role priors (primary role gets weight 3.0, secondary flex 1.2)
CHAMPION_ROLES: Dict[str, List[str]] = {
    # Top
    "Aatrox": ["TOP"], "Ambessa": ["TOP", "JGL"], "Camille": ["TOP"], "Cho'Gath": ["TOP", "MID"],
    "Darius": ["TOP"], "Dr. Mundo": ["TOP"], "Fiora": ["TOP"], "Gangplank": ["TOP"],
    "Gnar": ["TOP"], "Gragas": ["TOP", "JGL", "MID"], "Gwen": ["TOP", "JGL"], "Illaoi": ["TOP"],
    "Irelia": ["TOP", "MID"], "Jax": ["TOP", "JGL"], "Jayce": ["TOP", "MID"], "K'Sante": ["TOP"],
    "Kayle": ["TOP"], "Kennen": ["TOP"], "Kled": ["TOP"], "Malphite": ["TOP"], "Mordekaiser": ["TOP"],
    "Nasus": ["TOP"], "Olaf": ["TOP", "JGL"], "Ornn": ["TOP"], "Poppy": ["TOP", "JGL", "SUP"],
    "Quinn": ["TOP"], "Renekton": ["TOP"], "Riven": ["TOP"], "Rumble": ["TOP", "MID"],
    "Sett": ["TOP"], "Shen": ["TOP", "SUP"], "Singed": ["TOP"], "Sion": ["TOP"],
    "Teemo": ["TOP"], "Tryndamere": ["TOP"], "Udyr": ["TOP", "JGL"], "Urgot": ["TOP"],
    "Vladimir": ["TOP", "MID"], "Volibear": ["TOP", "JGL"], "Yorick": ["TOP"], "Aurora": ["TOP", "MID"],
    "Zaahen": ["TOP", "JGL"],
    # Jungle
    "Amumu": ["JGL", "SUP"], "Bel'Veth": ["JGL"], "Briar": ["JGL"], "Diana": ["JGL", "MID"],
    "Ekko": ["JGL", "MID"], "Elise": ["JGL", "SUP"], "Evelynn": ["JGL"], "Fiddlesticks": ["JGL"],
    "Graves": ["JGL"], "Hecarim": ["JGL"], "Ivern": ["JGL"], "Jarvan IV": ["JGL"],
    "Karthus": ["JGL"], "Kayn": ["JGL"], "Kha'Zix": ["JGL"], "Kindred": ["JGL"],
    "Lee Sin": ["JGL"], "Lillia": ["JGL"], "Maokai": ["JGL", "SUP", "TOP"], "Master Yi": ["JGL"],
    "Naafiri": ["JGL", "MID"], "Nidalee": ["JGL"], "Nocturne": ["JGL"], "Nunu & Willump": ["JGL"],
    "Pantheon": ["JGL", "SUP", "TOP"], "Qiyana": ["JGL", "MID"], "Rammus": ["JGL"], "Rek'Sai": ["JGL", "TOP"],
    "Rengar": ["JGL"], "Sejuani": ["JGL"], "Shaco": ["JGL"], "Shyvana": ["JGL"],
    "Skarner": ["JGL", "TOP"], "Taliyah": ["MID", "JGL"], "Trundle": ["JGL", "TOP"], "Vi": ["JGL"],
    "Viego": ["JGL"], "Warwick": ["JGL", "TOP"], "Wukong": ["JGL", "TOP"], "Xin Zhao": ["JGL"],
    "Zac": ["JGL", "TOP", "SUP"], "Zyra": ["JGL", "SUP"], "Brand": ["JGL", "MID", "SUP"],
    "Lilia": ["JGL"], "Sylas": ["MID", "JGL", "TOP"], "Zed": ["MID", "JGL"],
    # Mid
    "Ahri": ["MID"], "Akali": ["MID", "TOP"], "Akshan": ["MID", "TOP"], "Anivia": ["MID"],
    "Annie": ["MID", "SUP"], "Aurelion Sol": ["MID"], "Azir": ["MID"], "Cassiopeia": ["MID"],
    "Corki": ["MID", "BOT"], "Fizz": ["MID"], "Galio": ["MID", "SUP"], "Heimerdinger": ["MID", "SUP", "TOP"],
    "Hwei": ["MID", "BOT", "SUP"], "Kassadin": ["MID"], "Katarina": ["MID"], "LeBlanc": ["MID", "SUP"],
    "Lissandra": ["MID"], "Lux": ["MID", "SUP"], "Malzahar": ["MID"], "Mel": ["MID", "SUP"],
    "Neeko": ["SUP", "MID"], "Orianna": ["MID"], "Ryze": ["MID", "TOP"], "Smolder": ["BOT", "MID", "TOP"],
    "Swain": ["MID", "SUP", "TOP"], "Syndra": ["MID"], "Tristana": ["BOT", "MID"], "Twisted Fate": ["MID", "TOP"],
    "Veigar": ["MID"], "Vel'Koz": ["MID", "SUP"], "Vex": ["MID"], "Viktor": ["MID"],
    "Xerath": ["MID", "SUP"], "Yasuo": ["MID", "TOP"], "Yone": ["MID", "TOP"], "Zoe": ["MID"],
    "Karma": ["SUP", "MID", "TOP"],
    # Bot / ADC
    "Aphelios": ["BOT"], "Ashe": ["BOT", "SUP"], "Caitlyn": ["BOT"], "Draven": ["BOT"],
    "Ezreal": ["BOT"], "Jhin": ["BOT"], "Jinx": ["BOT"], "Kai'Sa": ["BOT"], "Kalista": ["BOT"],
    "Kog'Maw": ["BOT"], "Lucian": ["BOT", "MID"], "Miss Fortune": ["BOT"], "Nilah": ["BOT"],
    "Samira": ["BOT"], "Senna": ["BOT", "SUP"], "Sivir": ["BOT"], "Twitch": ["BOT"],
    "Varus": ["BOT", "TOP"], "Vayne": ["BOT", "TOP"], "Xayah": ["BOT"], "Yunara": ["BOT"],
    "Zeri": ["BOT"], "Ziggs": ["BOT", "MID"], "Seraphine": ["SUP", "BOT", "MID"],
    # Support
    "Alistar": ["SUP"], "Bard": ["SUP"], "Blitzcrank": ["SUP"], "Braum": ["SUP"],
    "Janna": ["SUP"], "Leona": ["SUP"], "Lulu": ["SUP"], "Milio": ["SUP"],
    "Morgana": ["SUP", "JGL"], "Nami": ["SUP"], "Nautilus": ["SUP"], "Pyke": ["SUP"],
    "Rakan": ["SUP"], "Rell": ["SUP", "JGL"], "Renata Glasc": ["SUP"], "Sona": ["SUP"],
    "Soraka": ["SUP"], "Tahm Kench": ["SUP", "TOP"], "Taric": ["SUP"], "Thresh": ["SUP"],
    "Yuumi": ["SUP"], "Zilean": ["SUP", "MID"],
}


def champ_role_score(champion: str, role: str) -> float:
    roles = CHAMPION_ROLES.get(champion, [])
    if not roles:
        return 0.0
    if roles[0] == role:
        return 3.5
    if role in roles:
        return 1.8
    return -1.5


def infer_team_roles(players: List[dict]) -> Dict[str, str]:
    """Assign TOP/JGL/MID/BOT/SUP to a 5-player roster using in-game telemetry + champion priors.

    Each player dict expects keys:
      player_id, champion, gold, jungle_objectives, plates_top, plates_mid, plates_bot, kills, assists
    """
    if len(players) != 5:
        out: Dict[str, str] = {}
        used = set()
        for p in players:
            cand = CHAMPION_ROLES.get(p["champion"], ["MID"])[0]
            if cand in used:
                for r in ROLES:
                    if r not in used:
                        cand = r
                        break
            used.add(cand)
            out[p["player_id"]] = cand
        return out

    golds = [p.get("gold", 0) for p in players]
    min_gold = min(golds) if golds else 0
    max_gold = max(golds) if golds else 1
    gold_span = max(1, max_gold - min_gold)

    max_jgl_obj = max((p.get("jungle_objectives", 0) for p in players), default=0)

    best_score = -1e9
    best_perm = ROLES

    for perm in permutations(ROLES):
        score = 0.0
        for p, role in zip(players, perm):
            score += champ_role_score(p["champion"], role)
            gold_norm = (p.get("gold", 0) - min_gold) / gold_span

            # Strong telemetry signal for Jungler (scuttles + grubs + dragons + herald)
            j_obj = p.get("jungle_objectives", 0)
            if role == "JGL":
                if max_jgl_obj > 0:
                    score += 4.5 * (j_obj / max_jgl_obj)
            else:
                if max_jgl_obj >= 2 and j_obj == max_jgl_obj:
                    score -= 2.0

            # Strong telemetry signal for Support (lowest gold + high assist share)
            if role == "SUP":
                score += 3.2 * (1.0 - gold_norm)
                assists = p.get("assists", 0)
                kills = p.get("kills", 0)
                if assists >= kills * 2:
                    score += 0.6
            elif role == "BOT":
                score += 1.2 * gold_norm

            # Turret plate lane hints
            if role == "TOP" and p.get("plates_top", 0) > 0:
                score += 0.8
            elif role == "MID" and p.get("plates_mid", 0) > 0:
                score += 0.8
            elif role == "BOT" and p.get("plates_bot", 0) > 0:
                score += 0.8

        if score > best_score:
            best_score = score
            best_perm = perm

    return {p["player_id"]: role for p, role in zip(players, best_perm)}
