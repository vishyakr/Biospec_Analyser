import React, { useState } from 'react';

const DIMS = ['Toxicity', 'pH Risk', 'Purity Risk', 'MW Complexity', 'Overall Risk'];

function hexToRgb(hex) {
  const clean = hex.replace('#', '');
  return [
    parseInt(clean.slice(0, 2), 16),
    parseInt(clean.slice(2, 4), 16),
    parseInt(clean.slice(4, 6), 16),
  ];
}

function interpolateColor(score) {
  const stops = [
    { pos: 0, rgb: hexToRgb('#1a9e56') },
    { pos: 40, rgb: hexToRgb('#f5c518') },
    { pos: 70, rgb: hexToRgb('#f39c12') },
    { pos: 100, rgb: hexToRgb('#e74c3c') },
  ];
  const clamped = Math.max(0, Math.min(100, score));
  for (let i = 0; i < stops.length - 1; i += 1) {
    const a = stops[i];
    const b = stops[i + 1];
    if (clamped >= a.pos && clamped <= b.pos) {
      const t = (clamped - a.pos) / (b.pos - a.pos);
      const r = Math.round(a.rgb[0] + (b.rgb[0] - a.rgb[0]) * t);
      const g = Math.round(a.rgb[1] + (b.rgb[1] - a.rgb[1]) * t);
      const bl = Math.round(a.rgb[2] + (b.rgb[2] - a.rgb[2]) * t);
      return `rgb(${r}, ${g}, ${bl})`;
    }
  }
  return '#e74c3c';
}

export function RiskHeatmapChart({ rows }) {
  const [hoverInfo, setHoverInfo] = useState(null);

  if (!rows || rows.length === 0) {
    return <div className="chart-empty">No data to display.</div>;
  }

  return (
    <div className="heatmap-wrapper">
      <div className="heatmap-legend">
        <span>0 Safe</span>
        <div className="heatmap-colorbar" />
        <span>100 Max Risk</span>
      </div>
      <div className="heatmap-scroll">
        <table className="heatmap-table">
          <thead>
            <tr>
              <th className="heatmap-name-col">Ingredient</th>
              {DIMS.map((d) => (
                <th key={d}>{d}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.name}>
                <td className="heatmap-name-cell">{row.name}</td>
                {DIMS.map((dim) => {
                  const val = row[dim];
                  const bg = interpolateColor(val);
                  const darkText = val >= 28 && val <= 65;
                  return (
                    <td
                      key={dim}
                      className="heatmap-cell"
                      style={{
                        backgroundColor: bg,
                        color: darkText ? '#1e293b' : '#ffffff',
                      }}
                      onMouseEnter={() =>
                        setHoverInfo({ name: row.name, dim, val: val.toFixed(1) })
                      }
                      onMouseLeave={() => setHoverInfo(null)}
                    >
                      {Math.round(val)}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {hoverInfo && (
        <div className="chart-tooltip">
          <strong>{hoverInfo.name}</strong> · {hoverInfo.dim}: {hoverInfo.val}
        </div>
      )}
    </div>
  );
}
