import type {
  BriefingResponse,
  ChampionMeta,
  DraftEvalResponse,
  SeriesPinchResponse,
  TeamSeriesHistory,
  TeamScouting,
  TeamSummary,
} from './types';

async function getJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}: ${await res.text()}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  meta: () => getJson<{ data_mode: string; series_indexed: number; games_indexed: number; teams_count: number; champions_count: number }>('/api/meta'),
  teams: () => getJson<{ teams: TeamSummary[] }>('/api/teams').then((d) => d.teams),
  champions: () => getJson<{ champions: ChampionMeta[] }>('/api/champions').then((d) => d.champions),
  scouting: (teamId: string) => getJson<TeamScouting>(`/api/teams/${encodeURIComponent(teamId)}/scouting`),
  seriesHistory: (teamId: string) => getJson<TeamSeriesHistory>(`/api/teams/${encodeURIComponent(teamId)}/series-history`),
  pinch: (enemyTeamId: string, locked: string[]) =>
    getJson<SeriesPinchResponse>(`/api/matchup/pinch?enemy_team_id=${encodeURIComponent(enemyTeamId)}&locked=${encodeURIComponent(locked.join(','))}`),
  evaluateDraft: (body: {
    blue_team_id: string;
    red_team_id: string;
    game_number: number;
    fearless_locked: string[];
    bans_blue: string[];
    bans_red: string[];
    picks_blue: string[];
    picks_red: string[];
    perspective_side: 'blue' | 'red';
  }) =>
    getJson<DraftEvalResponse>('/api/draft/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
  briefing: (body: { our_team_id: string; enemy_team_id: string; game_number: number; fearless_locked: string[]; use_llm?: boolean }) =>
    getJson<BriefingResponse>('/api/briefing', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }),
};
