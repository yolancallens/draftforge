import React, { useEffect, useMemo, useState } from 'react';
import { ArrowLeftRight, Compass, Flame, RotateCcw, Swords } from 'lucide-react';
import { api } from './api';
import { DraftRoom } from './components/DraftRoom';
import { SeriesPinchView } from './components/SeriesPinchView';
import { TacticalMap } from './components/TacticalMap';
import type { ChampionMeta, DraftEvalResponse, TeamScouting, TeamSummary } from './types';

type Tab = 'draft' | 'pinch' | 'macro';

interface HistoryEntry {
  side: 'blue' | 'red';
  action: 'ban' | 'pick';
  champion: string;
}

export default function App() {
  const [tab, setTab] = useState<Tab>('draft');
  const [meta, setMeta] = useState<{ data_mode: string; series_indexed: number; games_indexed: number; teams_count: number; champions_count: number } | null>(null);
  const [teams, setTeams] = useState<TeamSummary[]>([]);
  const [champions, setChampions] = useState<ChampionMeta[]>([]);
  const [blueId, setBlueId] = useState<string>('');
  const [redId, setRedId] = useState<string>('');

  const [gameNumber, setGameNumber] = useState<number>(1);
  const [fearlessLocked, setFearlessLocked] = useState<string[]>([]);
  const [history, setHistory] = useState<HistoryEntry[]>([]);

  const [evalData, setEvalData] = useState<DraftEvalResponse | null>(null);
  const [blueScouting, setBlueScouting] = useState<TeamScouting | null>(null);
  const [redScouting, setRedScouting] = useState<TeamScouting | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([api.meta(), api.teams(), api.champions()])
      .then(([m, ts, cs]) => {
        setMeta(m);
        setTeams(ts);
        setChampions(cs);
        if (ts.length >= 2) {
          const c9 = ts.find((t) => t.is_c9) ?? ts[0];
          const rival =
            ts.find((t) => t.team_id !== c9.team_id && /liquid/i.test(t.name)) ??
            ts.find((t) => t.team_id !== c9.team_id && /flyquest|lyon|g2/i.test(t.name)) ??
            ts.find((t) => t.team_id !== c9.team_id) ??
            ts[1];
          setBlueId(c9.team_id);
          setRedId(rival.team_id);
        }
      })
      .catch((e) => setError(String(e)));
  }, []);

  const bansBlue = useMemo(() => history.filter((h) => h.side === 'blue' && h.action === 'ban').map((h) => h.champion), [history]);
  const bansRed = useMemo(() => history.filter((h) => h.side === 'red' && h.action === 'ban').map((h) => h.champion), [history]);
  const picksBlue = useMemo(() => history.filter((h) => h.side === 'blue' && h.action === 'pick').map((h) => h.champion), [history]);
  const picksRed = useMemo(() => history.filter((h) => h.side === 'red' && h.action === 'pick').map((h) => h.champion), [history]);

  useEffect(() => {
    if (!blueId) return;
    let alive = true;
    api.scouting(blueId).then((d) => alive && setBlueScouting(d)).catch(() => {});
    return () => { alive = false; };
  }, [blueId]);

  useEffect(() => {
    if (!redId) return;
    let alive = true;
    api.scouting(redId).then((d) => alive && setRedScouting(d)).catch(() => {});
    return () => { alive = false; };
  }, [redId]);

  useEffect(() => {
    if (!blueId || !redId) return;
    let alive = true;
    api
      .evaluateDraft({
        blue_team_id: blueId,
        red_team_id: redId,
        game_number: gameNumber,
        fearless_locked: fearlessLocked,
        bans_blue: bansBlue,
        bans_red: bansRed,
        picks_blue: picksBlue,
        picks_red: picksRed,
        perspective_side: 'blue',
      })
      .then((res) => {
        if (alive) setEvalData(res);
      })
      .catch((e) => alive && setError(String(e)));
    return () => { alive = false; };
  }, [blueId, redId, gameNumber, fearlessLocked, bansBlue, bansRed, picksBlue, picksRed]);

  const blueTeam = useMemo(() => teams.find((t) => t.team_id === blueId) ?? null, [teams, blueId]);
  const redTeam = useMemo(() => teams.find((t) => t.team_id === redId) ?? null, [teams, redId]);

  const handleApplyChamp = (champ: string) => {
    if (!evalData?.next_step) return;
    setHistory((prev) => [...prev, { side: evalData.next_step!.side, action: evalData.next_step!.action, champion: champ }]);
  };

  const handleUndo = () => setHistory((prev) => prev.slice(0, -1));
  const handleResetGame = () => setHistory([]);

  const handleCommitGameToSeries = () => {
    const newLocks = [...new Set([...fearlessLocked, ...picksBlue, ...picksRed])];
    setFearlessLocked(newLocks);
    setHistory([]);
    setGameNumber((g) => Math.min(5, g + 1));
  };

  const handleResetSeries = () => {
    setGameNumber(1);
    setFearlessLocked([]);
    setHistory([]);
  };

  const handleSwapSides = () => {
    setBlueId(redId);
    setRedId(blueId);
    setHistory([]);
  };

  // Load a quick realistic Game 3 Fearless scenario for judges in 1 click
  const handleLoadGame3Demo = () => {
    setGameNumber(3);
    setFearlessLocked([
      "K'Sante", 'Renekton', 'Gnar', 'Ambessa',
      'Vi', 'Sejuani', 'Skarner', 'Wukong',
      'Azir', 'Orianna', 'Taliyah', 'Ahri',
      'Ezreal', 'Varus', 'Corki', 'Lucian',
      'Alistar', 'Rell', 'Nautilus', 'Rakan',
    ]);
    setHistory([]);
  };

  if (error) {
    return <div className="error-shell">DraftForge Error: {error}</div>;
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand">
          <div className="brand-mark">DF</div>
          <div>
            <div className="brand-title">DraftForge</div>
            <div className="brand-sub">Fearless Draft &amp; Macro War Room</div>
          </div>
          {meta && (
            <span className={`data-badge ${meta.data_mode === 'grid-local' ? 'live' : 'synth'}`}>
              {meta.data_mode === 'grid-local'
                ? `GRID LIVE · ${meta.series_indexed} Series · ${meta.games_indexed} Games`
                : `SYNTHETIC DEMO · ${meta.games_indexed} Games`}
            </span>
          )}
        </div>

        <div className="matchup-controls">
          <label className="team-select blue">
            <span>BLUE</span>
            <select value={blueId} onChange={(e) => { setBlueId(e.target.value); setHistory([]); }}>
              {teams.map((t) => (
                <option key={t.team_id} value={t.team_id}>
                  {t.name} ({t.games}g)
                </option>
              ))}
            </select>
          </label>

          <button className="icon-btn" onClick={handleSwapSides} title="Swap Blue / Red Sides">
            <ArrowLeftRight size={15} />
          </button>

          <label className="team-select red">
            <span>RED</span>
            <select value={redId} onChange={(e) => { setRedId(e.target.value); setHistory([]); }}>
              {teams.map((t) => (
                <option key={t.team_id} value={t.team_id}>
                  {t.name} ({t.games}g)
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="series-bar">
          <div className="game-pills">
            {[1, 2, 3, 4, 5].map((g) => (
              <button
                key={g}
                className={`game-pill ${gameNumber === g ? 'active' : ''}`}
                onClick={() => setGameNumber(g)}
              >
                G{g}
              </button>
            ))}
          </div>
          <button className="btn ghost" onClick={handleLoadGame3Demo} title="Pre-load 20 Fearless lockouts to test Game 3 pool collapse">
            Sim G3 Fearless
          </button>
          <button className="icon-btn" onClick={handleResetSeries} title="Reset Bo5 Series">
            <RotateCcw size={14} />
          </button>
        </div>
      </header>

      <nav className="nav-tabs">
        <button className={`nav-tab ${tab === 'draft' ? 'active' : ''}`} onClick={() => setTab('draft')}>
          <Swords size={15} /> Fearless Draft Room
        </button>
        <button className={`nav-tab ${tab === 'pinch' ? 'active' : ''}`} onClick={() => setTab('pinch')}>
          <Flame size={15} /> Series Pinch &amp; Opponent Dossier
        </button>
        <button className={`nav-tab ${tab === 'macro' ? 'active' : ''}`} onClick={() => setTab('macro')}>
          <Compass size={15} /> Macro Tactical Map
        </button>
      </nav>

      <div className="main-container">
        {tab === 'draft' && blueTeam && redTeam && (
          <DraftRoom
            blueTeam={blueTeam}
            redTeam={redTeam}
            gameNumber={gameNumber}
            champions={champions}
            fearlessLocked={fearlessLocked}
            bansBlue={bansBlue}
            bansRed={bansRed}
            picksBlue={picksBlue}
            picksRed={picksRed}
            evalData={evalData}
            onApplyChamp={handleApplyChamp}
            onUndo={handleUndo}
            onResetGame={handleResetGame}
            onCommitGameToSeries={handleCommitGameToSeries}
          />
        )}
        {tab === 'pinch' && (
          <SeriesPinchView
            ourTeamId={blueId}
            enemyScouting={redScouting}
            gameNumber={gameNumber}
            fearlessLocked={[...fearlessLocked, ...bansBlue, ...bansRed, ...picksBlue, ...picksRed]}
          />
        )}
        {tab === 'macro' && <TacticalMap ourScouting={blueScouting} enemyScouting={redScouting} />}
      </div>

      <footer className="app-footer">
        <span>DraftForge · Category 2 (LoL Macro Scouting &amp; Fearless Draft Manager) · MIT Licensed</span>
        <span>Match telemetry derived locally from Official Esports Data by GRID · Not endorsed by Riot Games</span>
      </footer>
    </div>
  );
}
