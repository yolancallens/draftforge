export type Role = 'TOP' | 'JGL' | 'MID' | 'BOT' | 'SUP';

export interface TeamSummary {
  team_id: string;
  name: string;
  games: number;
  series: number;
  wins: number;
  win_rate: number;
  blue_games: number;
  blue_wr: number;
  red_games: number;
  red_wr: number;
  g12_games: number;
  g12_wr: number;
  g3p_games: number;
  g3p_wr: number | null;
  latest_event: string;
  latest_date: string;
  is_c9: boolean;
}

export interface ChampionMeta {
  name: string;
  icon: string;
  primary_role: Role;
  roles: Role[];
  picks: number;
  bans: number;
  wins: number;
  win_rate: number;
  presence: number;
  g12_picks: number;
  g3p_picks: number;
  fearless_surge: number;
}

export interface PlayerChampStat {
  champion: string;
  icon: string;
  games: number;
  wins: number;
  win_rate: number;
  kda: number;
  g12_games: number;
  g3p_games: number;
}

export interface RosterPlayer {
  player_id: string;
  player_name: string;
  role: Role;
  games: number;
  wins: number;
  win_rate: number;
  unique_champions: number;
  champions: PlayerChampStat[];
}

export interface MacroProfile {
  games: number;
  first_blood_rate: number;
  avg_fb_sec: number | null;
  first_dragon_rate: number;
  first_voidgrub_rate: number;
  avg_dragons: number;
  avg_voidgrubs: number;
  avg_heralds: number;
  avg_barons: number;
  scuttle_top_share: number;
  scuttle_bot_share: number;
  scuttle_n: number;
  plates_top_share: number;
  plates_mid_share: number;
  plates_bot_share: number;
  plates_n: number;
  avg_duration_min: number;
  early_wr: number | null;
  early_n: number;
  late_wr: number | null;
  late_n: number;
  avg_kills: number;
  avg_deaths: number;
}

export interface CoachInsight {
  tag: string;
  severity: 'high' | 'medium' | 'low';
  title: string;
  detail: string;
  sample_n: number;
}

export interface KillPoint {
  x: number;
  y: number;
  sec: number;
  fb: boolean;
}

export interface TeamScouting {
  team: TeamSummary;
  macro: MacroProfile;
  roster: RosterPlayer[];
  bans_by: { champion: string; icon: string; count: number; rate: number }[];
  bans_against: { champion: string; icon: string; count: number; rate: number }[];
  first_picks: { champion: string; icon: string; count: number; rate: number; win_rate: number }[];
  top_picks: { champion: string; icon: string; games: number; wins: number; win_rate: number; g12_games: number; g3p_games: number; role: Role }[];
  fearless_pivots: { champion: string; icon: string; games: number; wins: number; win_rate: number; g12_games: number; g3p_games: number; role: Role }[];
  early_kills: KillPoint[];
  insights: CoachInsight[];
}

export interface SeriesHistoryGame {
  game_id: string;
  game_number: number;
  started_at: string;
  side: 'blue' | 'red';
  opponent_id: string;
  opponent: string;
  won: boolean;
  bans: string[];
  picks: string[];
}

export interface TeamSeriesHistory {
  team_id: string;
  team_name: string;
  series: {
    series_id: string;
    started_at: string;
    event: string;
    games: SeriesHistoryGame[];
  }[];
}

export interface PinchRoleCard {
  role: Role;
  player_id: string;
  player_name: string;
  games: number;
  unique_champions: number;
  top2_share: number;
  top2_wr: number;
  off_comfort_wr: number;
  wr_cliff_pct: number;
  proven_remaining: number;
  locked_comfort_count: number;
  comfort_left_share: number;
  collapse_risk: number;
  top_available: PlayerChampStat[];
  locked_hits: string[];
  coach_note: string;
}

export interface SeriesPinchResponse {
  team_id: string;
  team_name: string;
  locked_count: number;
  priority_target: PinchRoleCard | null;
  roles: PinchRoleCard[];
}

export interface DraftRecommendation {
  champion: string;
  icon: string;
  role: Role;
  action: 'ban' | 'pick';
  win_delta_pct: number;
  projected_wr: number;
  sample_n: number;
  reason: string;
}

export interface DraftEvalResponse {
  game_number: number;
  step_index: number;
  draft_complete: boolean;
  next_step: { seq: number; side: 'blue' | 'red'; action: 'ban' | 'pick'; label: string } | null;
  blue_win_prob: number;
  red_win_prob: number;
  factor_breakdown_blue_pct: {
    team_side_baseline: number;
    player_mastery: number;
    team_synergy: number;
    counter_matchups: number;
    fearless_pool_depth: number;
  };
  blue_roles: Partial<Record<Role, string>>;
  red_roles: Partial<Record<Role, string>>;
  recommendations: DraftRecommendation[];
  enemy_pinch: SeriesPinchResponse;
}

export interface BriefingResponse {
  our_team: string;
  enemy_team: string;
  game_number: number;
  locked_count: number;
  bullets: string[];
  llm_summary: string | null;
}
