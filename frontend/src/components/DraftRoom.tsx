import React, { useMemo, useState } from 'react';
import { RotateCcw, ShieldAlert, Sparkles, Lock, FastForward, Undo2, Search } from 'lucide-react';
import type { ChampionMeta, DraftEvalResponse, Role, TeamSummary } from '../types';

const ROLES: ('ALL' | Role)[] = ['ALL', 'TOP', 'JGL', 'MID', 'BOT', 'SUP'];

interface Props {
  blueTeam: TeamSummary;
  redTeam: TeamSummary;
  gameNumber: number;
  champions: ChampionMeta[];
  fearlessLocked: string[];
  bansBlue: string[];
  bansRed: string[];
  picksBlue: string[];
  picksRed: string[];
  evalData: DraftEvalResponse | null;
  onApplyChamp: (champ: string) => void;
  onUndo: () => void;
  onResetGame: () => void;
  onCommitGameToSeries: () => void;
}

export const ChampAvatar: React.FC<{ name: string; icon?: string; size?: number; dimmed?: boolean }> = ({
  name,
  icon,
  size = 38,
  dimmed = false,
}) => {
  const [failed, setFailed] = useState(false);
  const initials = name
    .split(/[\s']+/)
    .map((w) => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase();

  return (
    <div
      className={`champ-avatar ${dimmed ? 'dimmed' : ''}`}
      style={{ width: size, height: size }}
      title={name}
    >
      {icon && !failed ? (
        <img src={icon} alt={name} onError={() => setFailed(true)} loading="lazy" />
      ) : (
        <span>{initials}</span>
      )}
    </div>
  );
};

export const DraftRoom: React.FC<Props> = ({
  blueTeam,
  redTeam,
  gameNumber,
  champions,
  fearlessLocked,
  bansBlue,
  bansRed,
  picksBlue,
  picksRed,
  evalData,
  onApplyChamp,
  onUndo,
  onResetGame,
  onCommitGameToSeries,
}) => {
  const [query, setQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState<'ALL' | Role>('ALL');

  const iconByChamp = useMemo(() => {
    const m: Record<string, string> = {};
    for (const c of champions) m[c.name] = c.icon;
    return m;
  }, [champions]);

  const unavailable = useMemo(
    () => new Set([...fearlessLocked, ...bansBlue, ...bansRed, ...picksBlue, ...picksRed]),
    [fearlessLocked, bansBlue, bansRed, picksBlue, picksRed]
  );

  const lockedSet = useMemo(() => new Set(fearlessLocked), [fearlessLocked]);

  const filteredChamps = useMemo(() => {
    const q = query.trim().toLowerCase();
    return champions.filter((c) => {
      if (roleFilter !== 'ALL' && !c.roles.includes(roleFilter)) return false;
      if (q && !c.name.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [champions, query, roleFilter]);

  const blueProb = evalData?.blue_win_prob ?? 50;
  const redProb = evalData?.red_win_prob ?? 50;
  const nextStep = evalData?.next_step ?? null;
  const breakdown = evalData?.factor_breakdown_blue_pct;
  const pinchTarget = evalData?.enemy_pinch?.priority_target ?? null;

  const blueRoleForChamp = (ch: string): string => {
    if (!evalData?.blue_roles) return '';
    for (const [r, name] of Object.entries(evalData.blue_roles)) {
      if (name === ch) return r;
    }
    return '';
  };
  const redRoleForChamp = (ch: string): string => {
    if (!evalData?.red_roles) return '';
    for (const [r, name] of Object.entries(evalData.red_roles)) {
      if (name === ch) return r;
    }
    return '';
  };

  const fmtDelta = (v: number) => `${v >= 0 ? '+' : ''}${v.toFixed(1)}%`;

  return (
    <div className="draft-room">
      {/* Live Win-Rate Impact Gauge */}
      <section className="panel winrate-panel">
        <div className="wr-header">
          <div className="wr-team blue">
            <span className="side-dot blue" />
            <span className="team-label">{blueTeam.name}</span>
            <span className="wr-pct">{blueProb.toFixed(1)}%</span>
          </div>
          <div className="wr-center">
            {nextStep ? (
              <span className={`turn-pill ${nextStep.side}`}>
                GAME {gameNumber} · {nextStep.label} ({nextStep.side.toUpperCase()} {nextStep.action.toUpperCase()})
              </span>
            ) : (
              <span className="turn-pill complete">GAME {gameNumber} DRAFT COMPLETE</span>
            )}
          </div>
          <div className="wr-team red">
            <span className="wr-pct">{redProb.toFixed(1)}%</span>
            <span className="team-label">{redTeam.name}</span>
            <span className="side-dot red" />
          </div>
        </div>

        <div className="wr-bar-track">
          <div className="wr-bar-blue" style={{ width: `${blueProb}%` }} />
          <div className="wr-bar-midline" />
        </div>

        {breakdown && (
          <div className="factor-strip">
            <span className="factor-label">Blue WR Edge Breakdown:</span>
            <span className={`factor-pill ${breakdown.team_side_baseline >= 0 ? 'pos' : 'neg'}`}>
              Side Base {fmtDelta(breakdown.team_side_baseline)}
            </span>
            <span className={`factor-pill ${breakdown.player_mastery >= 0 ? 'pos' : 'neg'}`}>
              Mastery {fmtDelta(breakdown.player_mastery)}
            </span>
            <span className={`factor-pill ${breakdown.team_synergy >= 0 ? 'pos' : 'neg'}`}>
              Synergy {fmtDelta(breakdown.team_synergy)}
            </span>
            <span className={`factor-pill ${breakdown.counter_matchups >= 0 ? 'pos' : 'neg'}`}>
              Counters {fmtDelta(breakdown.counter_matchups)}
            </span>
            <span className={`factor-pill ${breakdown.fearless_pool_depth >= 0 ? 'pos' : 'neg'}`}>
              Fearless Depth {fmtDelta(breakdown.fearless_pool_depth)}
            </span>
          </div>
        )}
      </section>

      {/* 3-Column Draft Stage */}
      <div className="draft-grid">
        {/* BLUE SIDE */}
        <aside className="panel side-col blue-col">
          <div className="side-col-head">
            <h3>BLUE SIDE</h3>
            <span className="sub">{blueTeam.name}</span>
          </div>

          <div className="ban-row">
            {Array.from({ length: 5 }).map((_, i) => {
              const ch = bansBlue[i];
              const isActive = nextStep?.side === 'blue' && nextStep?.action === 'ban' && bansBlue.length === i;
              return (
                <div key={i} className={`ban-slot ${isActive ? 'active-blue' : ''}`}>
                  {ch ? <ChampAvatar name={ch} icon={iconByChamp[ch]} size={40} dimmed /> : <span>B{i + 1}</span>}
                </div>
              );
            })}
          </div>

          <div className="pick-list">
            {Array.from({ length: 5 }).map((_, i) => {
              const ch = picksBlue[i];
              const isActive = nextStep?.side === 'blue' && nextStep?.action === 'pick' && picksBlue.length === i;
              return (
                <div key={i} className={`pick-slot blue ${isActive ? 'active-blue' : ''} ${ch ? 'filled' : ''}`}>
                  <div className="pick-slot-left">
                    {ch ? <ChampAvatar name={ch} icon={iconByChamp[ch]} size={44} /> : <div className="pick-placeholder">BP{i + 1}</div>}
                    <div>
                      <div className="pick-name">{ch || `Blue Pick ${i + 1}`}</div>
                      <div className="pick-role">{ch ? blueRoleForChamp(ch) || 'FLEX' : isActive ? 'Selecting now...' : 'Open slot'}</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          <div className="draft-controls">
            <button className="btn secondary" onClick={onUndo} disabled={bansBlue.length + bansRed.length + picksBlue.length + picksRed.length === 0}>
              <Undo2 size={14} /> Undo
            </button>
            <button className="btn secondary" onClick={onResetGame}>
              <RotateCcw size={14} /> Reset G{gameNumber}
            </button>
          </div>
          {evalData?.draft_complete && gameNumber < 5 && (
            <button className="btn primary full" onClick={onCommitGameToSeries} style={{ marginTop: 10 }}>
              <FastForward size={15} /> Lock 10 Picks → Start Game {gameNumber + 1}
            </button>
          )}
        </aside>

        {/* CENTER: RECOMMENDATIONS + CHAMPION POOL */}
        <main className="center-col">
          {/* Live Coach Recommendations */}
          <section className="panel recs-panel">
            <div className="panel-title-row">
              <div className="panel-title">
                <Sparkles size={16} className="accent-sky" />
                <span>
                  {nextStep
                    ? `Live Coach Recommendations — ${nextStep.label} (${nextStep.side === 'blue' ? blueTeam.name : redTeam.name} ${nextStep.action.toUpperCase()})`
                    : 'Draft Complete — Lock into Fearless Series'}
                </span>
              </div>
              {nextStep && <span className="hint-tag">Click any card to apply</span>}
            </div>

            {evalData && evalData.recommendations.length > 0 ? (
              <div className="rec-grid">
                {evalData.recommendations.slice(0, 4).map((rec) => (
                  <button
                    key={rec.champion}
                    className={`rec-card ${rec.action}`}
                    onClick={() => onApplyChamp(rec.champion)}
                  >
                    <div className="rec-top">
                      <ChampAvatar name={rec.champion} icon={rec.icon} size={36} />
                      <div className="rec-meta">
                        <div className="rec-name">
                          {rec.champion} <span className="role-chip">{rec.role}</span>
                        </div>
                        <div className="rec-stats">
                          <span className="delta-pos">+{rec.win_delta_pct.toFixed(1)}% impact</span>
                          <span className="sample-n">n={rec.sample_n}</span>
                        </div>
                      </div>
                    </div>
                    <p className="rec-reason">{rec.reason}</p>
                  </button>
                ))}
              </div>
            ) : (
              <div className="empty-inline">
                All 20 draft actions complete for Game {gameNumber}. Click <strong>Lock 10 Picks → Start Game {Math.min(5, gameNumber + 1)}</strong> to simulate Fearless lockouts!
              </div>
            )}
          </section>

          {/* Fearless Locked Strip */}
          {fearlessLocked.length > 0 && (
            <section className="panel fearless-bar">
              <div className="fearless-title">
                <Lock size={14} className="accent-amber" />
                <span>FEARLESS LOCKED ({fearlessLocked.length} unavailable in Game {gameNumber}):</span>
              </div>
              <div className="fearless-chips">
                {fearlessLocked.map((ch) => (
                  <span key={ch} className="locked-chip">
                    <ChampAvatar name={ch} icon={iconByChamp[ch]} size={20} dimmed />
                    {ch}
                  </span>
                ))}
              </div>
            </section>
          )}

          {/* Champion Selector */}
          <section className="panel champ-pool-panel">
            <div className="pool-toolbar">
              <div className="search-box">
                <Search size={14} />
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search champion (e.g. Orianna, Vi, K'Sante)..."
                />
              </div>
              <div className="role-tabs">
                {ROLES.map((r) => (
                  <button
                    key={r}
                    className={`role-tab ${roleFilter === r ? 'active' : ''}`}
                    onClick={() => setRoleFilter(r)}
                  >
                    {r}
                  </button>
                ))}
              </div>
            </div>

            <div className="champ-grid">
              {filteredChamps.map((c) => {
                const isLocked = lockedSet.has(c.name);
                const isTaken = unavailable.has(c.name);
                return (
                  <button
                    key={c.name}
                    className={`champ-tile ${isTaken ? 'taken' : ''} ${isLocked ? 'fearless-locked' : ''}`}
                    disabled={isTaken || !nextStep}
                    onClick={() => onApplyChamp(c.name)}
                    title={`${c.name} (${c.roles.join('/')}) · ${(c.presence * 100).toFixed(0)}% presence · ${(c.win_rate * 100).toFixed(0)}% WR (n=${c.picks})`}
                  >
                    <ChampAvatar name={c.name} icon={c.icon} size={46} dimmed={isTaken} />
                    <span className="tile-name">{c.name}</span>
                    <span className="tile-sub">
                      {isLocked ? 'LOCKED' : `${Math.round(c.presence * 100)}% P/B`}
                    </span>
                  </button>
                );
              })}
            </div>
          </section>
        </main>

        {/* RED SIDE */}
        <aside className="panel side-col red-col">
          <div className="side-col-head">
            <h3>RED SIDE</h3>
            <span className="sub">{redTeam.name}</span>
          </div>

          <div className="ban-row">
            {Array.from({ length: 5 }).map((_, i) => {
              const ch = bansRed[i];
              const isActive = nextStep?.side === 'red' && nextStep?.action === 'ban' && bansRed.length === i;
              return (
                <div key={i} className={`ban-slot ${isActive ? 'active-red' : ''}`}>
                  {ch ? <ChampAvatar name={ch} icon={iconByChamp[ch]} size={40} dimmed /> : <span>B{i + 1}</span>}
                </div>
              );
            })}
          </div>

          <div className="pick-list">
            {Array.from({ length: 5 }).map((_, i) => {
              const ch = picksRed[i];
              const isActive = nextStep?.side === 'red' && nextStep?.action === 'pick' && picksRed.length === i;
              return (
                <div key={i} className={`pick-slot red ${isActive ? 'active-red' : ''} ${ch ? 'filled' : ''}`}>
                  <div className="pick-slot-left">
                    {ch ? <ChampAvatar name={ch} icon={iconByChamp[ch]} size={44} /> : <div className="pick-placeholder">RP{i + 1}</div>}
                    <div>
                      <div className="pick-name">{ch || `Red Pick ${i + 1}`}</div>
                      <div className="pick-role">{ch ? redRoleForChamp(ch) || 'FLEX' : isActive ? 'Selecting now...' : 'Open slot'}</div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {/* Live Enemy Series Pinch Callout */}
          {pinchTarget && (
            <div className="pinch-callout">
              <div className="pinch-callout-head">
                <ShieldAlert size={15} className="accent-amber" />
                <span>LIVE PINCH TARGET</span>
                <span className="risk-pill">{pinchTarget.collapse_risk}/100</span>
              </div>
              <div className="pinch-callout-player">
                <strong>{pinchTarget.player_name}</strong> ({pinchTarget.role}) · {pinchTarget.proven_remaining} proven left
              </div>
              <p className="pinch-callout-note">{pinchTarget.coach_note}</p>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
};
