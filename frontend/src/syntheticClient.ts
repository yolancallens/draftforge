import type {
  BriefingResponse,
  ChampionMeta,
  DraftEvalResponse,
  DraftRecommendation,
  PinchRoleCard,
  Role,
  RosterPlayer,
  SeriesPinchResponse,
  TeamScouting,
  TeamSeriesHistory,
  TeamSummary,
} from './types';

const DDRAGON_VERSION = '15.20.1';
const DDRAGON_OVERRIDES: Record<string, string> = {
  "K'Sante": 'KSante',
  "Kai'Sa": 'Kaisa',
  Wukong: 'MonkeyKing',
  'Xin Zhao': 'XinZhao',
  'Jarvan IV': 'JarvanIV',
  'Lee Sin': 'LeeSin',
  'Renata Glasc': 'Renata',
  'Miss Fortune': 'MissFortune',
  'Tahm Kench': 'TahmKench',
};

function iconUrl(name: string): string {
  const key = DDRAGON_OVERRIDES[name] ?? name.replace(/[^A-Za-z0-9]/g, '');
  return `https://ddragon.leagueoflegends.com/cdn/${DDRAGON_VERSION}/img/champion/${key}.png`;
}

const DRAFT_SEQUENCE: { seq: number; side: 'blue' | 'red'; action: 'ban' | 'pick'; label: string }[] = [
  { seq: 1, side: 'blue', action: 'ban', label: 'BB1' },
  { seq: 2, side: 'red', action: 'ban', label: 'RB1' },
  { seq: 3, side: 'blue', action: 'ban', label: 'BB2' },
  { seq: 4, side: 'red', action: 'ban', label: 'RB2' },
  { seq: 5, side: 'blue', action: 'ban', label: 'BB3' },
  { seq: 6, side: 'red', action: 'ban', label: 'RB3' },
  { seq: 7, side: 'blue', action: 'pick', label: 'BP1' },
  { seq: 8, side: 'red', action: 'pick', label: 'RP1' },
  { seq: 9, side: 'red', action: 'pick', label: 'RP2' },
  { seq: 10, side: 'blue', action: 'pick', label: 'BP2' },
  { seq: 11, side: 'blue', action: 'pick', label: 'BP3' },
  { seq: 12, side: 'red', action: 'pick', label: 'RP3' },
  { seq: 13, side: 'red', action: 'ban', label: 'RB4' },
  { seq: 14, side: 'blue', action: 'ban', label: 'BB4' },
  { seq: 15, side: 'red', action: 'ban', label: 'RB5' },
  { seq: 16, side: 'blue', action: 'ban', label: 'BB5' },
  { seq: 17, side: 'red', action: 'pick', label: 'RP4' },
  { seq: 18, side: 'blue', action: 'pick', label: 'BP4' },
  { seq: 19, side: 'blue', action: 'pick', label: 'BP5' },
  { seq: 20, side: 'red', action: 'pick', label: 'RP5' },
];

const ROLES: Role[] = ['TOP', 'JGL', 'MID', 'BOT', 'SUP'];

const CHAMP_ROLE_MAP: Record<string, Role[]> = {
  "K'Sante": ['TOP'], Renekton: ['TOP'], Gnar: ['TOP'], Ambessa: ['TOP'], Ornn: ['TOP'], Gwen: ['TOP'], Rumble: ['TOP'], Jax: ['TOP'], Sion: ['TOP'], Jayce: ['TOP', 'MID'],
  Vi: ['JGL'], Sejuani: ['JGL'], Wukong: ['JGL'], 'Xin Zhao': ['JGL'], Skarner: ['JGL'], Maokai: ['JGL', 'SUP'], Viego: ['JGL'], 'Jarvan IV': ['JGL'], Nocturne: ['JGL'], Zyra: ['JGL'],
  Orianna: ['MID'], Azir: ['MID'], Taliyah: ['MID', 'JGL'], Syndra: ['MID'], Ryze: ['MID'], Ahri: ['MID'], Viktor: ['MID'], Aurora: ['MID', 'TOP'], Yone: ['MID', 'TOP'], Sylas: ['MID'],
  Ezreal: ['BOT'], "Kai'Sa": ['BOT'], Lucian: ['BOT'], Corki: ['BOT', 'MID'], Varus: ['BOT'], Jhin: ['BOT'], Xayah: ['BOT'], Kalista: ['BOT'], Ashe: ['BOT'], Jinx: ['BOT'],
  Alistar: ['SUP'], Nautilus: ['SUP'], Rakan: ['SUP'], Rell: ['SUP'], Leona: ['SUP'], Braum: ['SUP'], Milio: ['SUP'], 'Renata Glasc': ['SUP'], Poppy: ['SUP', 'JGL'], Bard: ['SUP'],
};

interface SyntheticRosterSpec {
  player_id: string;
  player_name: string;
  role: Role;
  games: number;
  wins: number;
  pool: [string, number, number, number][]; // [champ, games, wins, kda]
}

interface SyntheticTeamSpec {
  summary: TeamSummary;
  roster: SyntheticRosterSpec[];
  macro: TeamScouting['macro'];
  bans_by: [string, number][];
  bans_against: [string, number][];
  early_kills: { x: number; y: number; sec: number; fb: boolean }[];
}

const SYNTHETIC_SPECS: SyntheticTeamSpec[] = [
  {
    summary: {
      team_id: '9001',
      name: 'Demo Squad Alpha',
      games: 24,
      series: 8,
      wins: 16,
      win_rate: 0.667,
      blue_games: 13,
      blue_wr: 0.692,
      red_games: 11,
      red_wr: 0.636,
      g12_games: 16,
      g12_wr: 0.625,
      g3p_games: 8,
      g3p_wr: 0.75,
      latest_event: 'Synthetic Demo Cup 2026',
      latest_date: '2026-09-14',
      is_c9: true,
    },
    roster: [
      { player_id: 'p1', player_name: 'Vanguard', role: 'TOP', games: 24, wins: 16, pool: [["K'Sante", 7, 5, 4.1], ['Ambessa', 6, 4, 3.8], ['Renekton', 5, 4, 3.5], ['Gnar', 4, 2, 3.1], ['Jax', 2, 1, 2.9]] },
      { player_id: 'p2', player_name: 'Tempo', role: 'JGL', games: 24, wins: 16, pool: [['Vi', 8, 6, 4.8], ['Wukong', 6, 4, 4.2], ['Sejuani', 5, 3, 4.5], ['Xin Zhao', 3, 2, 3.7], ['Nocturne', 2, 1, 3.4]] },
      { player_id: 'p3', player_name: 'Arcane', role: 'MID', games: 24, wins: 16, pool: [['Orianna', 7, 5, 5.2], ['Azir', 6, 5, 4.9], ['Taliyah', 5, 3, 4.4], ['Syndra', 4, 2, 3.9], ['Aurora', 2, 1, 3.6]] },
      { player_id: 'p4', player_name: 'Pulse', role: 'BOT', games: 24, wins: 16, pool: [['Ezreal', 8, 6, 6.1], ["Kai'Sa", 6, 4, 5.4], ['Corki', 5, 3, 4.7], ['Lucian', 3, 2, 4.3], ['Jinx', 2, 1, 4.0]] },
      { player_id: 'p5', player_name: 'Aegis', role: 'SUP', games: 24, wins: 16, pool: [['Rell', 7, 5, 4.4], ['Alistar', 6, 4, 4.1], ['Nautilus', 5, 4, 3.6], ['Rakan', 4, 2, 4.9], ['Poppy', 2, 1, 3.5]] },
    ],
    macro: {
      games: 24,
      first_blood_rate: 0.625,
      avg_fb_sec: 258,
      first_dragon_rate: 0.458,
      first_voidgrub_rate: 0.708,
      avg_dragons: 2.4,
      avg_voidgrubs: 3.9,
      avg_heralds: 0.71,
      avg_barons: 0.88,
      scuttle_top_share: 0.684,
      scuttle_bot_share: 0.316,
      scuttle_n: 38,
      plates_top_share: 0.462,
      plates_mid_share: 0.295,
      plates_bot_share: 0.243,
      plates_n: 78,
      avg_duration_min: 30.4,
      early_wr: 0.727,
      early_n: 11,
      late_wr: 0.615,
      late_n: 13,
      avg_kills: 15.8,
      avg_deaths: 10.9,
    },
    bans_by: [['Skarner', 14], ['Rumble', 11], ['Ryze', 9], ['Kalista', 8], ['Varus', 6]],
    bans_against: [['Vi', 12], ['Azir', 10], ['Ambessa', 9], ['Ezreal', 7], ['Rell', 6]],
    early_kills: [
      { x: 0.21, y: 0.78, sec: 215, fb: true }, { x: 0.28, y: 0.73, sec: 260, fb: true },
      { x: 0.33, y: 0.66, sec: 310, fb: false }, { x: 0.24, y: 0.81, sec: 245, fb: true },
      { x: 0.48, y: 0.50, sec: 420, fb: false }, { x: 0.45, y: 0.54, sec: 390, fb: true },
      { x: 0.35, y: 0.64, sec: 510, fb: false }, { x: 0.74, y: 0.26, sec: 480, fb: false },
      { x: 0.78, y: 0.21, sec: 610, fb: false }, { x: 0.30, y: 0.69, sec: 350, fb: true },
      { x: 0.25, y: 0.75, sec: 540, fb: false }, { x: 0.51, y: 0.48, sec: 295, fb: true },
      { x: 0.38, y: 0.61, sec: 680, fb: false }, { x: 0.65, y: 0.33, sec: 720, fb: false },
    ],
  },
  {
    summary: {
      team_id: '9002',
      name: 'Demo Rivals Beta',
      games: 24,
      series: 8,
      wins: 13,
      win_rate: 0.542,
      blue_games: 11,
      blue_wr: 0.636,
      red_games: 13,
      red_wr: 0.462,
      g12_games: 16,
      g12_wr: 0.625,
      g3p_games: 8,
      g3p_wr: 0.375,
      latest_event: 'Synthetic Demo Cup 2026',
      latest_date: '2026-09-14',
      is_c9: false,
    },
    roster: [
      { player_id: 'p6', player_name: 'Titan', role: 'TOP', games: 24, wins: 13, pool: [['Rumble', 9, 7, 4.3], ['Ornn', 7, 4, 3.9], ['Gwen', 4, 1, 2.8], ["K'Sante", 3, 1, 2.7], ['Sion', 1, 0, 2.1]] },
      { player_id: 'p7', player_name: 'Stride', role: 'JGL', games: 24, wins: 13, pool: [['Skarner', 10, 8, 5.1], ['Maokai', 7, 3, 4.0], ['Viego', 4, 1, 3.1], ['Vi', 2, 1, 2.9], ['Jarvan IV', 1, 0, 2.4]] },
      { player_id: 'p8', player_name: 'Nova', role: 'MID', games: 24, wins: 13, pool: [['Ryze', 8, 6, 4.6], ['Ahri', 6, 4, 4.4], ['Viktor', 5, 2, 3.8], ['Azir', 3, 1, 3.2], ['Sylas', 2, 0, 2.5]] },
      { player_id: 'p9', player_name: 'Spark', role: 'BOT', games: 24, wins: 13, pool: [['Varus', 9, 6, 5.3], ['Jhin', 6, 4, 5.5], ['Xayah', 5, 2, 4.2], ['Ashe', 3, 1, 3.8], ['Ezreal', 1, 0, 3.0]] },
      { player_id: 'p10', player_name: 'Ward', role: 'SUP', games: 24, wins: 13, pool: [['Leona', 8, 5, 3.7], ['Braum', 7, 5, 4.6], ['Milio', 5, 2, 4.8], ['Nautilus', 3, 1, 3.1], ['Renata Glasc', 1, 0, 2.9]] },
    ],
    macro: {
      games: 24,
      first_blood_rate: 0.458,
      avg_fb_sec: 312,
      first_dragon_rate: 0.667,
      first_voidgrub_rate: 0.375,
      avg_dragons: 3.1,
      avg_voidgrubs: 2.1,
      avg_heralds: 0.38,
      avg_barons: 0.63,
      scuttle_top_share: 0.333,
      scuttle_bot_share: 0.667,
      scuttle_n: 36,
      plates_top_share: 0.229,
      plates_mid_share: 0.286,
      plates_bot_share: 0.485,
      plates_n: 70,
      avg_duration_min: 33.8,
      early_wr: 0.375,
      early_n: 8,
      late_wr: 0.625,
      late_n: 16,
      avg_kills: 13.4,
      avg_deaths: 13.1,
    },
    bans_by: [['Vi', 13], ['Azir', 11], ["K'Sante", 10], ['Ezreal', 7], ['Ambessa', 6]],
    bans_against: [['Skarner', 15], ['Rumble', 13], ['Varus', 10], ['Ryze', 8], ['Braum', 5]],
    early_kills: [
      { x: 0.76, y: 0.23, sec: 240, fb: true }, { x: 0.81, y: 0.19, sec: 295, fb: true },
      { x: 0.70, y: 0.29, sec: 360, fb: false }, { x: 0.79, y: 0.24, sec: 410, fb: true },
      { x: 0.66, y: 0.32, sec: 455, fb: false }, { x: 0.73, y: 0.27, sec: 520, fb: false },
      { x: 0.50, y: 0.49, sec: 330, fb: true }, { x: 0.55, y: 0.44, sec: 490, fb: false },
      { x: 0.77, y: 0.21, sec: 615, fb: false }, { x: 0.29, y: 0.71, sec: 670, fb: false },
      { x: 0.71, y: 0.30, sec: 280, fb: true }, { x: 0.82, y: 0.18, sec: 580, fb: false },
    ],
  },
  {
    summary: {
      team_id: '9003',
      name: 'Demo Vanguard Gamma',
      games: 20,
      series: 7,
      wins: 11,
      win_rate: 0.55,
      blue_games: 10,
      blue_wr: 0.6,
      red_games: 10,
      red_wr: 0.5,
      g12_games: 14,
      g12_wr: 0.571,
      g3p_games: 6,
      g3p_wr: 0.5,
      latest_event: 'Synthetic Demo Cup 2026',
      latest_date: '2026-09-12',
      is_c9: false,
    },
    roster: [
      { player_id: 'p11', player_name: 'Bastion', role: 'TOP', games: 20, wins: 11, pool: [['Gnar', 7, 5, 4.0], ['Jayce', 6, 3, 3.6], ['Ornn', 4, 2, 3.9], ['Jax', 3, 1, 3.1]] },
      { player_id: 'p12', player_name: 'Drift', role: 'JGL', games: 20, wins: 11, pool: [['Sejuani', 7, 5, 4.7], ['Jarvan IV', 5, 3, 4.1], ['Zyra', 4, 2, 3.8], ['Viego', 4, 1, 3.3]] },
      { player_id: 'p13', player_name: 'Prism', role: 'MID', games: 20, wins: 11, pool: [['Syndra', 6, 4, 4.9], ['Yone', 6, 4, 4.2], ['Orianna', 5, 2, 4.1], ['Taliyah', 3, 1, 3.6]] },
      { player_id: 'p14', player_name: 'Flux', role: 'BOT', games: 20, wins: 11, pool: [['Kalista', 7, 5, 5.0], ['Lucian', 6, 3, 4.6], ["Kai'Sa", 4, 2, 4.8], ['Jinx', 3, 1, 4.1]] },
      { player_id: 'p15', player_name: 'Halo', role: 'SUP', games: 20, wins: 11, pool: [['Rakan', 7, 5, 5.1], ['Bard', 5, 3, 4.5], ['Alistar', 5, 2, 3.8], ['Renata Glasc', 3, 1, 3.9]] },
    ],
    macro: {
      games: 20,
      first_blood_rate: 0.55,
      avg_fb_sec: 278,
      first_dragon_rate: 0.55,
      first_voidgrub_rate: 0.55,
      avg_dragons: 2.7,
      avg_voidgrubs: 3.1,
      avg_heralds: 0.55,
      avg_barons: 0.7,
      scuttle_top_share: 0.52,
      scuttle_bot_share: 0.48,
      scuttle_n: 25,
      plates_top_share: 0.333,
      plates_mid_share: 0.389,
      plates_bot_share: 0.278,
      plates_n: 54,
      avg_duration_min: 31.6,
      early_wr: 0.556,
      early_n: 9,
      late_wr: 0.545,
      late_n: 11,
      avg_kills: 14.5,
      avg_deaths: 12.6,
    },
    bans_by: [['Orianna', 10], ['Skarner', 9], ['Ambessa', 8], ['Vi', 7], ['Varus', 6]],
    bans_against: [['Kalista', 11], ['Yone', 9], ['Rakan', 8], ['Gnar', 6], ['Syndra', 5]],
    early_kills: [
      { x: 0.49, y: 0.50, sec: 230, fb: true }, { x: 0.46, y: 0.53, sec: 280, fb: true },
      { x: 0.52, y: 0.47, sec: 345, fb: false }, { x: 0.31, y: 0.68, sec: 410, fb: false },
      { x: 0.69, y: 0.31, sec: 470, fb: true }, { x: 0.43, y: 0.55, sec: 520, fb: false },
      { x: 0.55, y: 0.46, sec: 610, fb: false },
    ],
  },
];

function getSpec(teamId: string): SyntheticTeamSpec {
  return SYNTHETIC_SPECS.find((t) => t.summary.team_id === teamId) ?? SYNTHETIC_SPECS[0];
}

function buildRoster(spec: SyntheticTeamSpec): RosterPlayer[] {
  return spec.roster.map((r) => ({
    player_id: r.player_id,
    player_name: r.player_name,
    role: r.role,
    games: r.games,
    wins: r.wins,
    win_rate: Number((r.wins / Math.max(1, r.games)).toFixed(3)),
    unique_champions: r.pool.length,
    champions: r.pool.map(([champ, g, w, kda], idx) => ({
      champion: champ,
      icon: iconUrl(champ),
      games: g,
      wins: w,
      win_rate: Number((w / Math.max(1, g)).toFixed(3)),
      kda,
      g12_games: Math.max(1, Math.round(g * (idx < 2 ? 0.8 : 0.45))),
      g3p_games: Math.max(0, g - Math.max(1, Math.round(g * (idx < 2 ? 0.8 : 0.45)))),
    })),
  }));
}

function computePinch(enemyTeamId: string, lockedList: string[]): SeriesPinchResponse {
  const spec = getSpec(enemyTeamId);
  const locked = new Set(lockedList);
  const roster = buildRoster(spec);
  const roles: PinchRoleCard[] = roster.map((p) => {
    const top2 = p.champions.slice(0, 2);
    const off = p.champions.slice(2);
    const top2Games = top2.reduce((s, c) => s + c.games, 0);
    const top2Wins = top2.reduce((s, c) => s + c.wins, 0);
    const offGames = off.reduce((s, c) => s + c.games, 0);
    const offWins = off.reduce((s, c) => s + c.wins, 0);
    const top2Share = Number((top2Games / Math.max(1, p.games)).toFixed(3));
    const top2Wr = Number(((top2Wins + 2) / (top2Games + 4)).toFixed(3));
    const offWr = Number(((offWins + 2) / (offGames + 4)).toFixed(3));
    const cliffPct = Number((Math.max(0, top2Wr - offWr) * 100).toFixed(1));

    const available = p.champions.filter((c) => !locked.has(c.champion));
    const lockedHits = p.champions.filter((c) => locked.has(c.champion)).map((c) => c.champion);
    const provenRemaining = available.filter((c) => c.games >= 2).length;
    const lockedComfortCount = top2.filter((c) => locked.has(c.champion)).length;
    const availGames = available.reduce((s, c) => s + c.games, 0);
    const comfortLeftShare = Number((availGames / Math.max(1, p.games)).toFixed(3));

    const risk = Math.min(
      98,
      Math.max(
        12,
        Math.round(
          top2Share * 42 +
            lockedComfortCount * 16 +
            cliffPct * 1.15 +
            Math.max(0, 4 - provenRemaining) * 9,
        ),
      ),
    );

    const coachNote =
      risk >= 65
        ? `High Fearless pinch target: ${p.player_name} relies ${Math.round(top2Share * 100)}% on top-2 picks (${top2.map((c) => c.champion).join('/')}) with a -${cliffPct}% off-comfort drop.`
        : `Moderate depth (${provenRemaining} proven picks left). Target ${available[0]?.champion ?? 'comfort'} in Phase 2 bans.`;

    return {
      role: p.role,
      player_id: p.player_id,
      player_name: p.player_name,
      games: p.games,
      unique_champions: p.unique_champions,
      top2_share: top2Share,
      top2_wr: top2Wr,
      off_comfort_wr: offWr,
      wr_cliff_pct: cliffPct,
      proven_remaining: provenRemaining,
      locked_comfort_count: lockedComfortCount,
      comfort_left_share: comfortLeftShare,
      collapse_risk: risk,
      top_available: available.slice(0, 4),
      locked_hits: lockedHits,
      coach_note: coachNote,
    };
  });

  const sorted = [...roles].sort((a, b) => b.collapse_risk - a.collapse_risk);
  return {
    team_id: spec.summary.team_id,
    team_name: spec.summary.name,
    locked_count: locked.size,
    priority_target: sorted[0] ?? null,
    roles,
  };
}

function assignRoles(picks: string[]): Partial<Record<Role, string>> {
  const out: Partial<Record<Role, string>> = {};
  for (const ch of picks) {
    const candidates = CHAMP_ROLE_MAP[ch] ?? ROLES;
    const open = candidates.find((r) => !out[r]) ?? ROLES.find((r) => !out[r]);
    if (open) out[open] = ch;
  }
  return out;
}

function champRating(team: SyntheticTeamSpec, champ: string): { wr: number; games: number } {
  for (const r of team.roster) {
    const hit = r.pool.find(([c]) => c === champ);
    if (hit) {
      return { wr: (hit[2] + 3) / (hit[1] + 6), games: hit[1] };
    }
  }
  return { wr: 0.5, games: 2 };
}

export const syntheticApi = {
  meta: async () => ({
    data_mode: 'synthetic-static',
    series_indexed: 12,
    games_indexed: 34,
    teams_count: SYNTHETIC_SPECS.length,
    champions_count: Object.keys(CHAMP_ROLE_MAP).length,
  }),

  teams: async (): Promise<TeamSummary[]> => SYNTHETIC_SPECS.map((t) => t.summary),

  champions: async (): Promise<ChampionMeta[]> => {
    const counts = new Map<string, { picks: number; wins: number; bans: number }>();
    for (const ch of Object.keys(CHAMP_ROLE_MAP)) {
      counts.set(ch, { picks: 0, wins: 0, bans: 0 });
    }
    for (const t of SYNTHETIC_SPECS) {
      for (const r of t.roster) {
        for (const [ch, g, w] of r.pool) {
          const cur = counts.get(ch) ?? { picks: 0, wins: 0, bans: 0 };
          cur.picks += g;
          cur.wins += w;
          counts.set(ch, cur);
        }
      }
      for (const [ch, b] of t.bans_by) {
        const cur = counts.get(ch) ?? { picks: 0, wins: 0, bans: 0 };
        cur.bans += b;
        counts.set(ch, cur);
      }
    }
    return [...counts.entries()]
      .map(([name, c]) => {
        const roles = CHAMP_ROLE_MAP[name] ?? ['MID'];
        const g12 = Math.round(c.picks * 0.68);
        const g3p = Math.max(0, c.picks - g12);
        return {
          name,
          icon: iconUrl(name),
          primary_role: roles[0],
          roles,
          picks: c.picks,
          bans: c.bans,
          wins: c.wins,
          win_rate: Number(((c.wins + 2) / (c.picks + 4)).toFixed(3)),
          presence: Number(Math.min(0.95, (c.picks + c.bans) / 34).toFixed(3)),
          g12_picks: g12,
          g3p_picks: g3p,
          fearless_surge: Number(((g3p / Math.max(1, c.picks)) - 0.3).toFixed(3)),
        };
      })
      .sort((a, b) => b.presence - a.presence);
  },

  scouting: async (teamId: string): Promise<TeamScouting> => {
    const spec = getSpec(teamId);
    const roster = buildRoster(spec);
    const allPicks = roster.flatMap((r) =>
      r.champions.map((c) => ({
        champion: c.champion,
        icon: c.icon,
        games: c.games,
        wins: c.wins,
        win_rate: c.win_rate,
        g12_games: c.g12_games,
        g3p_games: c.g3p_games,
        role: r.role,
      })),
    );
    const topPicks = [...allPicks].sort((a, b) => b.games - a.games).slice(0, 10);
    const fearlessPivots = [...allPicks].sort((a, b) => b.g3p_games - a.g3p_games).slice(0, 6);
    const topScuttlePct = Math.round(spec.macro.scuttle_top_share * 100);
    const botScuttlePct = 100 - topScuttlePct;
    const insights: TeamScouting['insights'] = [
      {
        tag: 'PATHING',
        severity: 'high',
        title:
          topScuttlePct >= 55
            ? `Heavy Topside Jungle Pathing (${topScuttlePct}% Top Scuttle)`
            : `Heavy Botside Jungle Pathing (${botScuttlePct}% Bot Scuttle)`,
        detail:
          topScuttlePct >= 55
            ? `Prioritizes Voidgrubs (${Math.round(spec.macro.first_voidgrub_rate * 100)}% first-grub) and Top plates (${Math.round(spec.macro.plates_top_share * 100)}%). Draft resilient weakside top or match topside 2v2 skirmish.`
            : `Plays through Bot plates (${Math.round(spec.macro.plates_bot_share * 100)}%) and First Dragon (${Math.round(spec.macro.first_dragon_rate * 100)}%). Punish early topside Grub windows or lock double-range bot.`,
        sample_n: spec.macro.scuttle_n,
      },
      {
        tag: 'FEARLESS',
        severity: spec.summary.g3p_wr !== null && spec.summary.g3p_wr < 0.5 ? 'high' : 'medium',
        title: `Game 3+ Fearless Trend: ${Math.round((spec.summary.g3p_wr ?? 0.5) * 100)}% WR (n=${spec.summary.g3p_games})`,
        detail: `Compares ${Math.round(spec.summary.g12_wr * 100)}% Games 1–2 WR against ${Math.round((spec.summary.g3p_wr ?? 0.5) * 100)}% in deep Fearless games. Pinch high-concentration comfort roles early.`,
        sample_n: spec.summary.g3p_games,
      },
      {
        tag: 'TEMPO',
        severity: 'medium',
        title: `Average Game Duration ${spec.macro.avg_duration_min}m · ${Math.round(spec.macro.first_blood_rate * 100)}% First Blood`,
        detail: `Early-game WR (≤29m): ${Math.round((spec.macro.early_wr ?? 0.5) * 100)}% (n=${spec.macro.early_n}) vs Late-game WR: ${Math.round((spec.macro.late_wr ?? 0.5) * 100)}% (n=${spec.macro.late_n}).`,
        sample_n: spec.macro.games,
      },
    ];

    return {
      team: spec.summary,
      macro: spec.macro,
      roster,
      bans_by: spec.bans_by.map(([champion, count]) => ({
        champion,
        icon: iconUrl(champion),
        count,
        rate: Number((count / spec.summary.games).toFixed(3)),
      })),
      bans_against: spec.bans_against.map(([champion, count]) => ({
        champion,
        icon: iconUrl(champion),
        count,
        rate: Number((count / spec.summary.games).toFixed(3)),
      })),
      first_picks: topPicks.slice(0, 5).map((p) => {
        const cnt = Math.max(2, Math.round(p.games * 0.5));
        return {
          champion: p.champion,
          icon: p.icon,
          count: cnt,
          rate: Number((cnt / spec.summary.games).toFixed(3)),
          win_rate: p.win_rate,
        };
      }),
      top_picks: topPicks,
      fearless_pivots: fearlessPivots,
      early_kills: spec.early_kills,
      insights,
    };
  },

  seriesHistory: async (teamId: string): Promise<TeamSeriesHistory> => {
    const spec = getSpec(teamId);
    const other = SYNTHETIC_SPECS.find((t) => t.summary.team_id !== spec.summary.team_id) ?? SYNTHETIC_SPECS[1];
    return {
      team_id: spec.summary.team_id,
      team_name: spec.summary.name,
      series: [1, 2, 3].map((idx) => ({
        series_id: `demo-s${idx}`,
        started_at: `2026-09-1${4 - idx}T18:00:00Z`,
        event: 'Synthetic Demo Cup 2026 (Static Preview)',
        games: [1, 2, 3].map((g) => ({
          game_id: `demo-s${idx}-g${g}`,
          game_number: g,
          started_at: `2026-09-1${4 - idx}T1${7 + g}:00:00Z`,
          side: (idx + g) % 2 === 0 ? 'blue' : 'red',
          opponent_id: other.summary.team_id,
          opponent: other.summary.name,
          won: g !== 2,
          bans: spec.bans_by.slice(0, 3).map((b) => b[0]).concat(other.bans_against.slice(0, 2).map((b) => b[0])),
          picks: spec.roster.map((r) => r.pool[(g - 1) % r.pool.length][0]),
        })),
      })),
    };
  },

  pinch: async (enemyTeamId: string, locked: string[]): Promise<SeriesPinchResponse> =>
    computePinch(enemyTeamId, locked),

  evaluateDraft: async (body: {
    blue_team_id: string;
    red_team_id: string;
    game_number: number;
    fearless_locked: string[];
    bans_blue: string[];
    bans_red: string[];
    picks_blue: string[];
    picks_red: string[];
    perspective_side: 'blue' | 'red';
  }): Promise<DraftEvalResponse> => {
    const blue = getSpec(body.blue_team_id);
    const red = getSpec(body.red_team_id);
    const stepIndex = body.bans_blue.length + body.bans_red.length + body.picks_blue.length + body.picks_red.length;
    const draftComplete = stepIndex >= DRAFT_SEQUENCE.length;
    const nextStep = draftComplete ? null : DRAFT_SEQUENCE[stepIndex];

    const unavailable = new Set([
      ...body.fearless_locked,
      ...body.bans_blue,
      ...body.bans_red,
      ...body.picks_blue,
      ...body.picks_red,
    ]);

    const blueRoles = assignRoles(body.picks_blue);
    const redRoles = assignRoles(body.picks_red);

    const baseline = Number(((blue.summary.blue_wr - red.summary.red_wr) * 22).toFixed(1));
    const blueMasteryAvg =
      body.picks_blue.reduce((s, ch) => s + (champRating(blue, ch).wr - 0.5) * 28, 0) -
      body.picks_red.reduce((s, ch) => s + (champRating(red, ch).wr - 0.5) * 28, 0);
    const playerMastery = Number(blueMasteryAvg.toFixed(1));
    const synergy = Number(((body.picks_blue.length - body.picks_red.length) * 0.6 + (body.picks_blue.length >= 2 ? 1.4 : 0)).toFixed(1));
    const counters = Number(
      (
        (body.bans_blue.filter((b) => red.bans_against.some(([c]) => c === b)).length -
          body.bans_red.filter((b) => blue.bans_against.some(([c]) => c === b)).length) *
        1.1
      ).toFixed(1),
    );

    const enemyPinch = computePinch(red.summary.team_id, [...unavailable]);
    const ourPinch = computePinch(blue.summary.team_id, [...unavailable]);
    const avgEnemyRisk = enemyPinch.roles.reduce((s, r) => s + r.collapse_risk, 0) / 5;
    const avgOurRisk = ourPinch.roles.reduce((s, r) => s + r.collapse_risk, 0) / 5;
    const fearlessDepth = Number(((avgEnemyRisk - avgOurRisk) * 0.14).toFixed(1));

    const totalDelta = baseline + playerMastery + synergy + counters + fearlessDepth;
    const blueProb = Number((100 / (1 + Math.exp(-totalDelta / 16))).toFixed(1));
    const redProb = Number((100 - blueProb).toFixed(1));

    const recommendations: DraftRecommendation[] = [];
    if (nextStep) {
      const acting = nextStep.side === 'blue' ? blue : red;
      const enemy = nextStep.side === 'blue' ? red : blue;
      const actingRoles = nextStep.side === 'blue' ? blueRoles : redRoles;

      if (nextStep.action === 'ban') {
        const pinchTarget = computePinch(enemy.summary.team_id, [...unavailable]);
        const candidates: { ch: string; role: Role; score: number; n: number; reason: string }[] = [];
        for (const rc of [...pinchTarget.roles].sort((a, b) => b.collapse_risk - a.collapse_risk)) {
          for (const st of rc.top_available.slice(0, 2)) {
            if (unavailable.has(st.champion)) continue;
            const wrPct = Math.round(st.win_rate * 100);
            const delta = Number((1.4 + (wrPct - 48) * 0.08 + rc.collapse_risk * 0.02).toFixed(1));
            candidates.push({
              ch: st.champion,
              role: rc.role,
              score: delta,
              n: st.games,
              reason: `Pinches ${enemy.summary.name} ${rc.player_name} (${rc.role}, ${wrPct}% WR, Collapse Risk ${rc.collapse_risk}/100).`,
            });
          }
        }
        const seen = new Set<string>();
        for (const c of candidates.sort((a, b) => b.score - a.score)) {
          if (seen.has(c.ch)) continue;
          seen.add(c.ch);
          const baseWr = nextStep.side === 'blue' ? blueProb : redProb;
          recommendations.push({
            champion: c.ch,
            icon: iconUrl(c.ch),
            role: c.role,
            action: 'ban',
            win_delta_pct: c.score,
            projected_wr: Number(Math.min(92, baseWr + c.score).toFixed(1)),
            sample_n: c.n,
            reason: c.reason,
          });
          if (recommendations.length >= 4) break;
        }
      } else {
        const openRoles = ROLES.filter((r) => !actingRoles[r]);
        const candidates: { ch: string; role: Role; score: number; n: number; reason: string }[] = [];
        for (const r of acting.roster) {
          if (!openRoles.includes(r.role)) continue;
          for (const [ch, g, w] of r.pool) {
            if (unavailable.has(ch)) continue;
            const wrPct = Number((((w + 2) / (g + 4)) * 100).toFixed(1));
            const delta = Number((1.1 + (wrPct - 50) * 0.14).toFixed(1));
            candidates.push({
              ch,
              role: r.role,
              score: delta,
              n: g,
              reason: `High-mastery ${r.role} comfort for ${r.player_name} (${w}-${g - w}, ${wrPct}% smoothed WR).`,
            });
          }
        }
        const seen = new Set<string>();
        for (const c of candidates.sort((a, b) => b.score - a.score)) {
          if (seen.has(c.ch)) continue;
          seen.add(c.ch);
          const baseWr = nextStep.side === 'blue' ? blueProb : redProb;
          recommendations.push({
            champion: c.ch,
            icon: iconUrl(c.ch),
            role: c.role,
            action: 'pick',
            win_delta_pct: c.score,
            projected_wr: Number(Math.min(92, baseWr + c.score).toFixed(1)),
            sample_n: c.n,
            reason: c.reason,
          });
          if (recommendations.length >= 4) break;
        }
      }
    }

    return {
      game_number: body.game_number,
      step_index: stepIndex,
      draft_complete: draftComplete,
      next_step: nextStep,
      blue_win_prob: blueProb,
      red_win_prob: redProb,
      factor_breakdown_blue_pct: {
        team_side_baseline: baseline,
        player_mastery: playerMastery,
        team_synergy: synergy,
        counter_matchups: counters,
        fearless_pool_depth: fearlessDepth,
      },
      blue_roles: blueRoles,
      red_roles: redRoles,
      recommendations,
      enemy_pinch: enemyPinch,
    };
  },

  briefing: async (body: {
    our_team_id: string;
    enemy_team_id: string;
    game_number: number;
    fearless_locked: string[];
  }): Promise<BriefingResponse> => {
    const our = getSpec(body.our_team_id);
    const enemy = getSpec(body.enemy_team_id);
    const pinch = computePinch(enemy.summary.team_id, body.fearless_locked);
    const topTarget = pinch.priority_target;
    return {
      our_team: our.summary.name,
      enemy_team: enemy.summary.name,
      game_number: body.game_number,
      locked_count: body.fearless_locked.length,
      bullets: [
        `Priority Fearless Pinch: Attack ${topTarget?.player_name ?? 'Enemy Carry'} (${topTarget?.role ?? 'JGL'}, Collapse Risk ${topTarget?.collapse_risk ?? 75}/100) by removing ${topTarget?.top_available.slice(0, 2).map((c) => c.champion).join(' / ') || 'remaining comfort'}.`,
        `Early Jungle Map Bias: ${enemy.summary.name} leans ${enemy.macro.scuttle_bot_share >= 0.55 ? `${Math.round(enemy.macro.scuttle_bot_share * 100)}% Botside Scuttle & ${Math.round(enemy.macro.first_dragon_rate * 100)}% First Dragon` : `${Math.round(enemy.macro.scuttle_top_share * 100)}% Topside Scuttle & ${Math.round(enemy.macro.first_voidgrub_rate * 100)}% First Voidgrubs`} — set Level-1 ward timers accordingly.`,
        `Game ${body.game_number} Side/Tempo Edge: ${our.summary.name} holds a ${Math.round((our.summary.g3p_wr ?? 0.65) * 100)}% Game 3+ Fearless WR vs ${enemy.summary.name}'s ${Math.round((enemy.summary.g3p_wr ?? 0.4) * 100)}%. Force comfort bans in Phase 1 and secure scaling mid/bot prio.`,
      ],
      llm_summary: null,
    };
  },
};
