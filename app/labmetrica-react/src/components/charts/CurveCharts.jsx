import React, { useState } from 'react';

export function SerialDilutionChart({ rows, unit }) {
  const [hovered, setHovered] = useState(null);

  if (!rows || rows.length === 0) return null;

  const width = 680;
  const height = 290;
  const pad = { top: 20, right: 24, bottom: 44, left: 64 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const logs = rows.map((r) => Math.log10(Math.max(r.conc, 1e-12)));
  const minLog = Math.min(...logs);
  const maxLog = Math.max(...logs);
  const span = Math.max(maxLog - minLog, 1);

  const coords = rows.map((r, i) => {
    const x =
      rows.length === 1
        ? pad.left + innerW / 2
        : pad.left + (i / (rows.length - 1)) * innerW;
    const y = pad.top + innerH - ((logs[i] - minLog) / span) * innerH;
    return { x, y, row: r };
  });

  const polyline = coords.map((c) => `${c.x},${c.y}`).join(' ');
  const yTicks = [0, 0.33, 0.67, 1].map((t) => {
    const lv = minLog + t * span;
    return { y: pad.top + innerH - t * innerH, val: 10 ** lv };
  });

  return (
    <div className="chart-container">
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img">
        {yTicks.map((tk, i) => (
          <g key={i}>
            <line
              x1={pad.left}
              x2={width - pad.right}
              y1={tk.y}
              y2={tk.y}
              stroke="#e5e9f2"
              strokeDasharray="3 3"
            />
            <text x={pad.left - 8} y={tk.y + 4} textAnchor="end" fontSize="11" fill="#64748b">
              {tk.val < 0.01 || tk.val >= 10000 ? tk.val.toExponential(1) : Number(tk.val.toPrecision(3))}
            </text>
          </g>
        ))}

        <polyline fill="none" stroke="#2c4a8c" strokeWidth="2.5" points={polyline} />
        {coords.map((c, idx) => (
          <g
            key={c.row.step}
            onMouseEnter={() => setHovered(idx)}
            onMouseLeave={() => setHovered(null)}
            style={{ cursor: 'pointer' }}
          >
            <circle cx={c.x} cy={c.y} r="5" fill="#2c4a8c" stroke="#fff" strokeWidth="1.5" />
            <text
              x={c.x}
              y={pad.top + innerH + 18}
              textAnchor="middle"
              fontSize="11"
              fill="#475569"
            >
              {c.row.step}
            </text>
          </g>
        ))}
        <text x={14} y={pad.top + innerH / 2} textAnchor="middle" transform={`rotate(-90 14 ${pad.top + innerH / 2})`} fontSize="11" fill="#64748b">
          Concentration ({unit})
        </text>
      </svg>
      {hovered !== null && rows[hovered] && (
        <div className="chart-tooltip">
          <strong>{rows[hovered].step}</strong>: {rows[hovered].concLabel} ({rows[hovered].dilutionLabel})
        </div>
      )}
    </div>
  );
}

export function BufferPhCurveChart({ points, targetBasePct, targetPh, pKa }) {
  if (!points || points.length === 0) return null;

  const width = 680;
  const height = 300;
  const pad = { top: 24, right: 72, bottom: 44, left: 52 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const phs = points.map((p) => p.ph);
  const minPh = Math.floor(Math.min(...phs, targetPh, pKa) * 2) / 2;
  const maxPh = Math.ceil(Math.max(...phs, targetPh, pKa) * 2) / 2;
  const span = Math.max(maxPh - minPh, 1);

  const toX = (pct) => pad.left + (pct / 100) * innerW;
  const toY = (ph) => pad.top + innerH - ((ph - minPh) / span) * innerH;

  const polyline = points.map((p) => `${toX(p.basePercent)},${toY(p.ph)}`).join(' ');
  const pkaY = toY(pKa);
  const targetX = toX(targetBasePct);
  const targetY = toY(targetPh);

  return (
    <div className="chart-container">
      <div className="inline-legend">
        <span>
          <i className="legend-dot" style={{ background: '#2c4a8c' }} /> pH Curve
        </span>
        <span>
          <i className="legend-dot" style={{ background: '#e74c3c' }} /> Your target ({targetPh.toFixed(1)})
        </span>
        <span>
          <i className="legend-dash legend-dash--green" /> pKa = {pKa}
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img">
        {[0, 0.25, 0.5, 0.75, 1].map((t, i) => {
          const val = minPh + t * span;
          const y = pad.top + innerH - t * innerH;
          return (
            <g key={i}>
              <line x1={pad.left} x2={width - pad.right} y1={y} y2={y} stroke="#e5e9f2" strokeDasharray="3 3" />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
                {val.toFixed(1)}
              </text>
            </g>
          );
        })}

        {[0, 25, 50, 75, 100].map((pct) => (
          <text
            key={pct}
            x={toX(pct)}
            y={pad.top + innerH + 18}
            textAnchor="middle"
            fontSize="11"
            fill="#64748b"
          >
            {pct}%
          </text>
        ))}

        {/* pKa horizontal dotted line */}
        <line
          x1={pad.left}
          x2={width - pad.right}
          y1={pkaY}
          y2={pkaY}
          stroke="#27ae60"
          strokeWidth="1.8"
          strokeDasharray="4 4"
        />
        <text x={width - pad.right + 6} y={pkaY + 4} fontSize="11" fontWeight="600" fill="#27ae60">
          pKa = {pKa}
        </text>

        <polyline fill="none" stroke="#2c4a8c" strokeWidth="2.5" points={polyline} />
        <circle cx={targetX} cy={targetY} r="7" fill="#e74c3c" stroke="#fff" strokeWidth="2" />

        <text
          x={pad.left + innerW / 2}
          y={height - 6}
          textAnchor="middle"
          fontSize="11"
          fill="#64748b"
        >
          Base fraction (%)
        </text>
        <text
          x={14}
          y={pad.top + innerH / 2}
          textAnchor="middle"
          transform={`rotate(-90 14 ${pad.top + innerH / 2})`}
          fontSize="11"
          fill="#64748b"
        >
          pH
        </text>
      </svg>
    </div>
  );
}
