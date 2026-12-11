import React, { useState } from 'react';
import { getStockStatus } from '../../utils/calculations';

const STATUS_COLOR = {
  CRITICAL: '#e74c3c',
  LOW: '#f39c12',
  MONITOR: '#f0ad4e',
  OK: '#27ae60',
};

export function StockLevelChart({ stock }) {
  const [hovered, setHovered] = useState(null);

  if (!stock || stock.length === 0) {
    return <div className="chart-empty">No reagents in stock.</div>;
  }

  const width = 740;
  const height = 340;
  const pad = { top: 32, right: 24, bottom: 72, left: 56 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const maxVal = Math.max(
    ...stock.map((s) => Math.max(Number(s.stock) || 0, Number(s.threshold) || 0)),
    10
  );
  const niceMax = Math.ceil(maxVal * 1.18);
  const step = innerW / stock.length;
  const barW = Math.min(54, Math.max(18, step * 0.56));

  const thresholdPoints = stock
    .map((s, idx) => {
      const x = pad.left + idx * step + step / 2;
      const y = pad.top + innerH - ((Number(s.threshold) || 0) / niceMax) * innerH;
      return `${x},${y}`;
    })
    .join(' ');

  return (
    <div className="chart-container">
      <div className="inline-legend">
        <span>
          <i className="legend-dot" style={{ background: '#27ae60' }} /> Current Stock
        </span>
        <span>
          <i className="legend-dash" /> Reorder Threshold
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img">
        {[0, 0.25, 0.5, 0.75, 1].map((t, i) => {
          const val = niceMax * t;
          const y = pad.top + innerH - t * innerH;
          return (
            <g key={i}>
              <line
                x1={pad.left}
                x2={width - pad.right}
                y1={y}
                y2={y}
                stroke="#e5e9f2"
                strokeDasharray={i === 0 ? undefined : '3 3'}
              />
              <text x={pad.left - 8} y={y + 4} textAnchor="end" fontSize="11" fill="#64748b">
                {Math.round(val)}
              </text>
            </g>
          );
        })}

        {stock.map((item, idx) => {
          const val = Number(item.stock) || 0;
          const barH = (val / niceMax) * innerH;
          const x = pad.left + idx * step + (step - barW) / 2;
          const y = pad.top + innerH - barH;
          const status = getStockStatus(item);
          const fill = STATUS_COLOR[status];

          return (
            <g
              key={item.name}
              onMouseEnter={() => setHovered(idx)}
              onMouseLeave={() => setHovered(null)}
              style={{ cursor: 'pointer' }}
            >
              <rect
                x={x}
                y={y}
                width={barW}
                height={Math.max(barH, 0)}
                rx="4"
                fill={fill}
              />
              <text
                x={x + barW / 2}
                y={Math.max(y - 6, 12)}
                textAnchor="middle"
                fontSize="11"
                fontWeight="600"
                fill="#334155"
              >
                {item.unit}
              </text>
              <text
                x={x + barW / 2}
                y={pad.top + innerH + 16}
                textAnchor="end"
                transform={`rotate(-25 ${x + barW / 2} ${pad.top + innerH + 16})`}
                fontSize="11"
                fill="#475569"
              >
                {item.name}
              </text>
            </g>
          );
        })}

        {/* Threshold dashed line */}
        {stock.length > 1 && (
          <polyline
            fill="none"
            stroke="#e74c3c"
            strokeWidth="2"
            strokeDasharray="6 4"
            points={thresholdPoints}
          />
        )}
        {stock.map((s, idx) => {
          const x = pad.left + idx * step + step / 2;
          const y = pad.top + innerH - ((Number(s.threshold) || 0) / niceMax) * innerH;
          return (
            <line
              key={`m-${s.name}`}
              x1={x - 7}
              x2={x + 7}
              y1={y}
              y2={y}
              stroke="#e74c3c"
              strokeWidth="2.5"
            />
          );
        })}
      </svg>
      {hovered !== null && stock[hovered] && (
        <div className="chart-tooltip">
          <strong>{stock[hovered].name}</strong>: {stock[hovered].stock} {stock[hovered].unit} (threshold:{' '}
          {stock[hovered].threshold} {stock[hovered].unit})
        </div>
      )}
    </div>
  );
}
