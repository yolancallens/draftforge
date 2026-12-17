import React from 'react';
import { Compass, Flame, Shield } from 'lucide-react';
import type { TeamScouting } from '../types';

interface Props {
  ourScouting: TeamScouting | null;
  enemyScouting: TeamScouting | null;
}

export const TacticalMap: React.FC<Props> = ({ ourScouting, enemyScouting }) => {
  if (!enemyScouting || !ourScouting) {
    return <div className="panel">Loading GRID macro telemetry...</div>;
  }

  const em = enemyScouting.macro;
  const om = ourScouting.macro;
  const kills = enemyScouting.early_kills;

  const topScuttlePct = Math.round(em.scuttle_top_share * 100);
  const botScuttlePct = 100 - topScuttlePct;
  const topPlatePct = Math.round(em.plates_top_share * 100);
  const midPlatePct = Math.round(em.plates_mid_share * 100);
  const botPlatePct = Math.round(em.plates_bot_share * 100);

  const pct = (v: number | null) => (v === null ? '—' : `${Math.round(v * 100)}%`);

  return (
    <div className="macro-view">
      <div className="macro-grid">
        {/* ORIGINAL TWIST #2: Custom Vector SVG Tactical Schematic (Zero Riot Map IP) */}
        <section className="panel map-panel">
          <div className="panel-title-row">
            <div className="panel-title">
              <Compass size={16} className="accent-sky" />
              <span>{enemyScouting.team.name} — Early-Game Tactical Schematic (0–15 min)</span>
            </div>
            <span className="hint-tag">{kills.length} early kills · {em.scuttle_n} scuttles · {em.plates_n} plates</span>
          </div>

          <div className="svg-wrap">
            <svg viewBox="0 0 500 500" className="tactical-svg" role="img" aria-label="Custom tactical lane and objective schematic">
              <defs>
                <radialGradient id="killGlow" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#fb7185" stopOpacity="0.65" />
                  <stop offset="100%" stopColor="#fb7185" stopOpacity="0" />
                </radialGradient>
                <radialGradient id="fbGlow" cx="50%" cy="50%" r="50%">
                  <stop offset="0%" stopColor="#fbbf24" stopOpacity="0.95" />
                  <stop offset="100%" stopColor="#fbbf24" stopOpacity="0" />
                </radialGradient>
              </defs>

              {/* Base field */}
              <rect x="12" y="12" width="476" height="476" rx="18" fill="#09111c" stroke="#1e293b" strokeWidth="2" />

              {/* Subtle tactical grid */}
              {[100, 200, 300, 400].map((v) => (
                <g key={v} stroke="#142033" strokeWidth="1">
                  <line x1={v} y1="14" x2={v} y2="486" />
                  <line x1="14" y1={v} x2="486" y2={v} />
                </g>
              ))}

              {/* Schematic Lanes (Top, Mid, Bot) */}
              <path d="M 54 446 L 54 54 L 446 54" fill="none" stroke="#1e293b" strokeWidth="20" strokeLinecap="round" strokeLinejoin="round" />
              <path d="M 54 446 L 446 446 L 446 54" fill="none" stroke="#1e293b" strokeWidth="20" strokeLinecap="round" strokeLinejoin="round" />
              <line x1="60" y1="440" x2="440" y2="60" stroke="#1e293b" strokeWidth="18" strokeLinecap="round" />

              {/* River diagonal */}
              <line x1="86" y1="86" x2="414" y2="414" stroke="#0c2a44" strokeWidth="26" strokeLinecap="round" opacity="0.8" />

              {/* Blue & Red Nexus Bases */}
              <circle cx="56" cy="444" r="22" fill="#0ea5e9" fillOpacity="0.22" stroke="#38bdf8" strokeWidth="2" />
              <text x="56" y="448" textAnchor="middle" fill="#7dd3fc" fontSize="11" fontWeight="700">BLUE</text>
              <circle cx="444" cy="56" r="22" fill="#f43f5e" fillOpacity="0.22" stroke="#fb7185" strokeWidth="2" />
              <text x="444" y="60" textAnchor="middle" fill="#fda4af" fontSize="11" fontWeight="700">RED</text>

              {/* Voidgrub / Baron Pit (Top-River) */}
              <circle cx="166" cy="158" r="26" fill="#7c3aed" fillOpacity="0.18" stroke="#a78bfa" strokeWidth="1.5" strokeDasharray="4 3" />
              <text x="166" y="155" textAnchor="middle" fill="#c4b5fd" fontSize="10" fontWeight="700">GRUBS</text>
              <text x="166" y="168" textAnchor="middle" fill="#f8fafc" fontSize="11" fontWeight="800">{pct(em.first_voidgrub_rate)}</text>

              {/* Dragon Pit (Bot-River) */}
              <circle cx="336" cy="342" r="26" fill="#0ea5e9" fillOpacity="0.18" stroke="#38bdf8" strokeWidth="1.5" strokeDasharray="4 3" />
              <text x="336" y="339" textAnchor="middle" fill="#7dd3fc" fontSize="10" fontWeight="700">DRAKE</text>
              <text x="336" y="352" textAnchor="middle" fill="#f8fafc" fontSize="11" fontWeight="800">{pct(em.first_dragon_rate)}</text>

              {/* Real GRID Early-Game Kill & First-Blood Heatmap */}
              {kills.map((k, idx) => {
                // GRID y=0 is bottom, y=1 is top -> invert for SVG
                const cx = 24 + k.x * 452;
                const cy = 476 - k.y * 452;
                return (
                  <g key={idx}>
                    <circle cx={cx} cy={cy} r={k.fb ? 13 : 9} fill={k.fb ? 'url(#fbGlow)' : 'url(#killGlow)'} />
                    <circle cx={cx} cy={cy} r={k.fb ? 3.5 : 2.3} fill={k.fb ? '#fbbf24' : '#fb7185'} opacity={k.fb ? 0.95 : 0.72} />
                  </g>
                );
              })}

              {/* 3:30 Scuttle Pathing Callout Badges */}
              <g transform="translate(115, 200)">
                <rect x="-46" y="-14" width="92" height="28" rx="7" fill="#0f172a" stroke="#38bdf8" strokeWidth="1.2" opacity="0.95" />
                <text x="0" y="4" textAnchor="middle" fill="#e2e8f0" fontSize="11" fontWeight="700">TOP CRAB {topScuttlePct}%</text>
              </g>
              <g transform="translate(382, 296)">
                <rect x="-46" y="-14" width="92" height="28" rx="7" fill="#0f172a" stroke="#38bdf8" strokeWidth="1.2" opacity="0.95" />
                <text x="0" y="4" textAnchor="middle" fill="#e2e8f0" fontSize="11" fontWeight="700">BOT CRAB {botScuttlePct}%</text>
              </g>

              {/* Lane Plate Pressure Badges */}
              <g transform="translate(110, 44)">
                <rect x="-46" y="-12" width="92" height="22" rx="6" fill="#0f172a" stroke="#334155" />
                <text x="0" y="3" textAnchor="middle" fill="#94a3b8" fontSize="10" fontWeight="700">TOP PLATES {topPlatePct}%</text>
              </g>
              <g transform="translate(250, 250)">
                <rect x="-46" y="-12" width="92" height="22" rx="6" fill="#0f172a" stroke="#334155" />
                <text x="0" y="3" textAnchor="middle" fill="#94a3b8" fontSize="10" fontWeight="700">MID PLATES {midPlatePct}%</text>
              </g>
              <g transform="translate(390, 456)">
                <rect x="-46" y="-12" width="92" height="22" rx="6" fill="#0f172a" stroke="#334155" />
                <text x="0" y="3" textAnchor="middle" fill="#94a3b8" fontSize="10" fontWeight="700">BOT PLATES {botPlatePct}%</text>
              </g>
            </svg>
          </div>

          <div className="map-legend">
            <span><i className="dot fb" /> First Blood ({pct(em.first_blood_rate)} FB rate)</span>
            <span><i className="dot kill" /> Early Kill (&le;15m)</span>
            <span><i className="dot obj" /> First Objective Share (n={em.games})</span>
          </div>
        </section>

        {/* Side-by-Side Macro Comparison */}
        <section className="panel macro-compare-panel">
          <div className="panel-title-row">
            <div className="panel-title">
              <Shield size={16} className="accent-emerald" />
              <span>Head-to-Head Macro Identity: {ourScouting.team.name} vs {enemyScouting.team.name}</span>
            </div>
          </div>

          <div className="compare-table">
            <div className="cmp-head">
              <span>Metric (GRID Telemetry)</span>
              <span className="blue-text">{ourScouting.team.name} (n={om.games})</span>
              <span className="red-text">{enemyScouting.team.name} (n={em.games})</span>
            </div>

            {[
              ['First Blood Rate', pct(om.first_blood_rate), pct(em.first_blood_rate)],
              ['First Voidgrubs Rate', pct(om.first_voidgrub_rate), pct(em.first_voidgrub_rate)],
              ['First Dragon Rate', pct(om.first_dragon_rate), pct(em.first_dragon_rate)],
              ['Topside Scuttle Share', pct(om.scuttle_top_share), pct(em.scuttle_top_share)],
              ['Avg Dragons / Game', `${om.avg_dragons}`, `${em.avg_dragons}`],
              ['Avg Voidgrubs / Game', `${om.avg_voidgrubs}`, `${em.avg_voidgrubs}`],
              ['Avg Barons / Game', `${om.avg_barons}`, `${em.avg_barons}`],
              ['Avg Game Length', `${om.avg_duration_min}m`, `${em.avg_duration_min}m`],
              ['Early Game WR (≤29m)', `${pct(om.early_wr)} (n=${om.early_n})`, `${pct(em.early_wr)} (n=${em.early_n})`],
              ['Late Game WR (≥34m)', `${pct(om.late_wr)} (n=${om.late_n})`, `${pct(em.late_wr)} (n=${em.late_n})`],
            ].map(([label, ours, theirs]) => (
              <div key={label} className="cmp-row">
                <span className="cmp-metric">{label}</span>
                <strong className="blue-text">{ours}</strong>
                <strong className="red-text">{theirs}</strong>
              </div>
            ))}
          </div>

          <div className="macro-takeaway">
            <div className="panel-title" style={{ marginBottom: 8 }}>
              <Flame size={15} className="accent-amber" />
              <span>Draft-to-Macro Coach Translation</span>
            </div>
            <p>
              <strong>{enemyScouting.team.name}</strong> allocates{' '}
              <strong>{topPlatePct}% Top / {midPlatePct}% Mid / {botPlatePct}% Bot</strong> of their turret plates (n={em.plates_n}) and contests{' '}
              <strong>{topScuttlePct}%</strong> of Topside Scuttles.{' '}
              {em.early_wr !== null && em.late_wr !== null && em.early_wr > em.late_wr + 0.08
                ? `They snowball hard in short games (${pct(em.early_wr)} ≤29m) but fade late (${pct(em.late_wr)} ≥34m) — prioritize waveclear and scaling insurance in Phase 2.`
                : em.early_wr !== null && em.late_wr !== null && em.late_wr > em.early_wr + 0.08
                ? `They excel in extended teamfights (${pct(em.late_wr)} ≥34m) — draft early jungle-mid tempo and force Voidgrub/Herald plates before 20 minutes.`
                : `Their tempo profile is balanced (${em.avg_duration_min}m avg) — win draft through Fearless comfort pinches and lane counter-picks.`}
            </p>
          </div>
        </section>
      </div>
    </div>
  );
};
