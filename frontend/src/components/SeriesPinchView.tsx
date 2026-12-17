import React, { useEffect, useState } from 'react';
import { Flame, FileText, Lock, ShieldCheck, Target } from 'lucide-react';
import { api } from '../api';
import type { BriefingResponse, SeriesPinchResponse, TeamScouting } from '../types';
import { ChampAvatar } from './DraftRoom';

interface Props {
  ourTeamId: string;
  enemyScouting: TeamScouting | null;
  gameNumber: number;
  fearlessLocked: string[];
}

export const SeriesPinchView: React.FC<Props> = ({
  ourTeamId,
  enemyScouting,
  gameNumber,
  fearlessLocked,
}) => {
  const [extraPinches, setExtraPinches] = useState<string[]>([]);
  const [pinchData, setPinchData] = useState<SeriesPinchResponse | null>(null);
  const [briefing, setBriefing] = useState<BriefingResponse | null>(null);
  const [loadingBrief, setLoadingBrief] = useState(false);

  const enemyId = enemyScouting?.team.team_id;
  const combinedLocked = [...new Set([...fearlessLocked, ...extraPinches])];

  useEffect(() => {
    setExtraPinches([]);
    setBriefing(null);
  }, [enemyId]);

  useEffect(() => {
    if (!enemyId) return;
    let alive = true;
    api.pinch(enemyId, combinedLocked).then((res) => {
      if (alive) setPinchData(res);
    }).catch(() => {});
    return () => { alive = false; };
  }, [enemyId, combinedLocked.join(',')]);

  const toggleSimPinch = (champ: string) => {
    setExtraPinches((prev) => (prev.includes(champ) ? prev.filter((c) => c !== champ) : [...prev, champ]));
  };

  const handleBriefing = async () => {
    if (!enemyId) return;
    setLoadingBrief(true);
    try {
      const res = await api.briefing({
        our_team_id: ourTeamId,
        enemy_team_id: enemyId,
        game_number: gameNumber,
        fearless_locked: combinedLocked,
        use_llm: false,
      });
      setBriefing(res);
    } finally {
      setLoadingBrief(false);
    }
  };

  if (!enemyScouting) {
    return <div className="panel">Loading opponent scouting dossier...</div>;
  }

  const { team, insights, bans_against, first_picks, fearless_pivots } = enemyScouting;

  return (
    <div className="pinch-view">
      {/* Header Summary */}
      <section className="panel dossier-hero">
        <div>
          <div className="kicker">OPPONENT SCOUTING DOSSIER &amp; BO5 FEARLESS PINCH SIMULATOR</div>
          <h2>{team.name}</h2>
          <p className="sub">
            {team.games} pro games ({team.series} series) · Overall <strong>{Math.round(team.win_rate * 100)}% WR</strong> · Blue {Math.round(team.blue_wr * 100)}% (n={team.blue_games}) vs Red {Math.round(team.red_wr * 100)}% (n={team.red_games})
            {team.g3p_wr !== null && ` · Games 3–5 Fearless WR: ${Math.round(team.g3p_wr * 100)}% (n=${team.g3p_games})`}
          </p>
        </div>
        <div className="hero-actions">
          {extraPinches.length > 0 && (
            <button className="btn secondary" onClick={() => setExtraPinches([])}>
              Clear {extraPinches.length} Simulated Lockouts
            </button>
          )}
          <button className="btn primary" onClick={handleBriefing} disabled={loadingBrief}>
            <FileText size={15} /> {loadingBrief ? 'Generating...' : 'Generate 10-Sec Coach Brief'}
          </button>
        </div>
      </section>

      {briefing && (
        <section className="panel briefing-box">
          <div className="panel-title-row">
            <div className="panel-title">
              <ShieldCheck size={16} className="accent-emerald" />
              <span>PRE-STAGE COACH BRIEF — {briefing.our_team} vs {briefing.enemy_team} (Game {briefing.game_number})</span>
            </div>
            <span className="hint-tag">{briefing.locked_count} Fearless lockouts factored</span>
          </div>
          <ul className="brief-list">
            {briefing.bullets.map((b, i) => (
              <li key={i}>{b}</li>
            ))}
          </ul>
        </section>
      )}

      {/* ORIGINAL TWIST #1: 5-Role Series Pinch Pool Collapse Cards */}
      <section className="panel">
        <div className="panel-title-row">
          <div className="panel-title">
            <Flame size={16} className="accent-amber" />
            <span>Series Pinch: 5-Role Fearless Pool Exhaustion Stress Test</span>
          </div>
          <span className="hint-tag">Click any opponent comfort pick below to simulate locking/banning it across Games 1–5</span>
        </div>

        <div className="pinch-grid">
          {(pinchData?.roles ?? []).map((r) => {
            const tier = r.collapse_risk >= 65 ? 'critical' : r.collapse_risk >= 45 ? 'warn' : 'stable';
            return (
              <div key={r.role} className={`pinch-card ${tier}`}>
                <div className="pinch-card-head">
                  <div>
                    <span className="role-chip">{r.role}</span>
                    <h4>{r.player_name}</h4>
                  </div>
                  <div className={`risk-badge ${tier}`}>
                    <span className="risk-num">{r.collapse_risk}</span>
                    <span className="risk-sub">RISK</span>
                  </div>
                </div>

                <div className="pinch-metrics">
                  <div>
                    <span>Top-2 Share</span>
                    <strong>{Math.round(r.top2_share * 100)}%</strong>
                  </div>
                  <div>
                    <span>WR Cliff</span>
                    <strong className={r.wr_cliff_pct > 5 ? 'text-rose' : 'text-emerald'}>
                      {r.wr_cliff_pct > 0 ? `-${r.wr_cliff_pct.toFixed(0)}%` : `+${Math.abs(r.wr_cliff_pct).toFixed(0)}%`}
                    </strong>
                  </div>
                  <div>
                    <span>Proven Left</span>
                    <strong>{r.proven_remaining}</strong>
                  </div>
                </div>

                <div className="pinch-bar">
                  <div className={`pinch-fill ${tier}`} style={{ width: `${r.collapse_risk}%` }} />
                </div>

                <p className="pinch-note">{r.coach_note}</p>

                <div className="pinch-champs">
                  {r.top_available.map((c) => (
                    <button
                      key={c.champion}
                      className="pinch-champ-btn"
                      onClick={() => toggleSimPinch(c.champion)}
                      title={`Click to simulate locking/banning ${c.champion}`}
                    >
                      <ChampAvatar name={c.champion} icon={c.icon} size={24} />
                      <span>{c.champion}</span>
                      <em>{c.games}g · {Math.round(c.win_rate * 100)}%</em>
                    </button>
                  ))}
                  {r.locked_hits.map((ch) => (
                    <button
                      key={ch}
                      className="pinch-champ-btn locked"
                      onClick={() => toggleSimPinch(ch)}
                      title="Locked in Fearless / Simulation — click to unlock"
                    >
                      <Lock size={12} />
                      <span>{ch}</span>
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Data-Backed "How to Win" Insights + Draft Tendencies */}
      <div className="two-col">
        <section className="panel">
          <div className="panel-title-row">
            <div className="panel-title">
              <Target size={16} className="accent-sky" />
              <span>Data-Backed "How to Win" Playbook</span>
            </div>
          </div>
          <div className="insight-list">
            {insights.map((ins, i) => (
              <div key={i} className={`insight-card ${ins.severity}`}>
                <div className="insight-head">
                  <span className="insight-tag">{ins.tag}</span>
                  <span className="sample-n">n={ins.sample_n}</span>
                </div>
                <h4>{ins.title}</h4>
                <p>{ins.detail}</p>
              </div>
            ))}
          </div>
        </section>

        <section className="panel">
          <div className="panel-title-row">
            <div className="panel-title">
              <span>Draft Tendencies &amp; Game 3–5 Fearless Pivots</span>
            </div>
          </div>

          <div className="tendency-block">
            <h5>Most Banned Against {team.name} (Respect Bans)</h5>
            <div className="mini-chip-grid">
              {bans_against.slice(0, 6).map((b) => (
                <div key={b.champion} className="mini-stat-chip">
                  <ChampAvatar name={b.champion} icon={b.icon} size={26} />
                  <div>
                    <strong>{b.champion}</strong>
                    <span>{b.count}x ({Math.round(b.rate * 100)}%)</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="tendency-block">
            <h5>First-Rotation Priority (B1 / R1-R2)</h5>
            <div className="mini-chip-grid">
              {first_picks.slice(0, 6).map((fp) => (
                <div key={fp.champion} className="mini-stat-chip">
                  <ChampAvatar name={fp.champion} icon={fp.icon} size={26} />
                  <div>
                    <strong>{fp.champion}</strong>
                    <span>{fp.count}x · {Math.round(fp.win_rate * 100)}% WR</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="tendency-block">
            <h5>Deep Series Fearless Pivots (Games 3–5)</h5>
            <div className="mini-chip-grid">
              {fearless_pivots.slice(0, 6).map((p) => (
                <div key={p.champion} className="mini-stat-chip">
                  <ChampAvatar name={p.champion} icon={p.icon} size={26} />
                  <div>
                    <strong>{p.champion}</strong>
                    <span>G3+: {p.g3p_games}g · {Math.round(p.win_rate * 100)}% WR</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
};
