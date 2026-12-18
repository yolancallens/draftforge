import { syntheticApi } from './syntheticClient';
import type {
  BriefingResponse,
  ChampionMeta,
  DraftEvalResponse,
  SeriesPinchResponse,
  TeamSeriesHistory,
  TeamScouting,
  TeamSummary,
} from './types';

let useStaticFallback = false;

async function getJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  const ct = res.headers.get('content-type') || '';
  if (!ct.includes('application/json')) {
    throw new Error('Non-JSON response (static hosting)');
  }
  return res.json() as Promise<T>;
}

export const api = {
  meta: async () => {
    try {
      const m = await getJson<{
        data_mode: string;
        series_indexed: number;
        games_indexed: number;
        teams_count: number;
        champions_count: number;
      }>('/api/meta');
      useStaticFallback = false;
      return m;
    } catch {
      useStaticFallback = true;
      return syntheticApi.meta();
    }
  },
  teams: async (): Promise<TeamSummary[]> => {
    if (useStaticFallback) return syntheticApi.teams();
    try {
      return (await getJson<{ teams: TeamSummary[] }>('/api/teams')).teams;
    } catch {
      useStaticFallback = true;
      return syntheticApi.teams();
    }
  },
  champions: async (): Promise<ChampionMeta[]> => {
    if (useStaticFallback) return syntheticApi.champions();
    try {
      return (await getJson<{ champions: ChampionMeta[] }>('/api/champions')).champions;
    } catch {
      useStaticFallback = true;
      return syntheticApi.champions();
    }
  },
  scouting: async (teamId: string): Promise<TeamScouting> => {
    if (useStaticFallback) return syntheticApi.scouting(teamId);
    return getJson<TeamScouting>(`/api/teams/${encodeURIComponent(teamId)}/scouting`);
  },
  seriesHistory: async (teamId: string): Promise<TeamSeriesHistory> => {
    if (useStaticFallback) return syntheticApi.seriesHistory(teamId);
    return getJson<TeamSeriesHistory>(`/api/teams/${encodeURIComponent(teamId)}/series-history`);
  },
  pinch: async (enemyTeamId: string, locked: string[]): Promise<SeriesPinchResponse> => {
    if (useStaticFallback) return syntheticApi.pinch(enemyTeamId, locked);
    return getJson<SeriesPinchResponse>(
      `/api/matchup/pinch?enemy_team_id=${encodeURIComponent(enemyTeamId)}&locked=${encodeURIComponent(locked.join(','))}`,
    );
  },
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
    if (useStaticFallback) return syntheticApi.evaluateDraft(body);
    return getJson<DraftEvalResponse>('/api/draft/evaluate', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  },
  briefing: async (body: {
    our_team_id: string;
    enemy_team_id: string;
    game_number: number;
    fearless_locked: string[];
    use_llm?: boolean;
  }): Promise<BriefingResponse> => {
    if (useStaticFallback) return syntheticApi.briefing(body);
    return getJson<BriefingResponse>('/api/briefing', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
  },
};
