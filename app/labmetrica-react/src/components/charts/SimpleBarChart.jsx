import React, { useState } from 'react';

export function SimpleBarChart({
  data,
  xKey,
  yKey,
  getColor,
  defaultColor = '#2c4a8c',
  height = 280,
  showValues = true,
  angleLabels = false,
  xTitle = '',
  yTitle = '',
}) {
  const [hovered, setHovered] = useState(null);

  if (!data || data.length === 0) {
    return <div className="chart-empty">No chart data available.</div>;
  }

  const width = 560;
  const pad = { top: 24, right: 16, bottom: angleLabels ? 68 : 42, left: 46 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const maxVal = Math.max(...data.map((d) => Number(d[yKey]) || 0), 1);
  const niceMax = Math.ceil(maxVal * 1.15);
  const yTicks = 4;

  const barStep = innerW / data.length;
  const barWidth = Math.min(48, Math.max(14, barStep * 0.62));

  return (
    <div className="chart-container">
      <svg viewBox={`0 0 ${width} ${height}`} className="svg-chart" role="img">
        {/* Horizontal gridlines */}
        {Array.from({ length: yTicks + 1 }, (_, i) => {
          const val = (niceMax / yTicks) * i;
          const y = pad.top + innerH - (val / niceMax) * innerH;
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
              <text
                x={pad.left - 8}
                y={y + 4}
                textAnchor="end"
                fontSize="11"
                fill="#64748b"
              >
                {Number.isInteger(val) ? val : val.toFixed(1)}
              </text>
            </g>
          );
        })}

        {/* Bars */}
        {data.map((item, idx) => {
          const val = Number(item[yKey]) || 0;
          const barH = (val / niceMax) * innerH;
          const x = pad.left + idx * barStep + (barStep - barWidth) / 2;
          const y = pad.top + innerH - barH;
          const fill = getColor ? getColor(item) : defaultColor;
          const isHover = hovered === idx;

          return (
            <g
              key={String(item[xKey]) + idx}
              onMouseEnter={() => setHovered(idx)}
              onMouseLeave={() => setHovered(null)}
              style={{ cursor: 'pointer' }}
            >
              <rect
                x={x}
                y={y}
                width={barWidth}
                height={Math.max(barH, 0)}
                rx="4"
                fill={fill}
                opacity={hovered === null || isHover ? 1 : 0.65}
              />
              {showValues && (
                <text
                  x={x + barWidth / 2}
                  y={Math.max(y - 6, 12)}
                  textAnchor="middle"
                  fontSize="11"
                  fontWeight="600"
                  fill="#1e293b"
                >
                  {Number.isInteger(val) ? val : val.toFixed(1)}
                </text>
              )}
              <text
                x={x + barWidth / 2}
                y={pad.top + innerH + 16}
                textAnchor={angleLabels ? 'end' : 'middle'}
                transform={
                  angleLabels
                    ? `rotate(-28 ${x + barWidth / 2} ${pad.top + innerH + 16})`
                    : undefined
                }
                fontSize="11"
                fill="#475569"
              >
                {String(item[xKey])}
              </text>
            </g>
          );
        })}

        {xTitle && (
          <text
            x={pad.left + innerW / 2}
            y={height - 6}
            textAnchor="middle"
            fontSize="11"
            fill="#64748b"
          >
            {xTitle}
          </text>
        )}
        {yTitle && (
          <text
            x={14}
            y={pad.top + innerH / 2}
            textAnchor="middle"
            transform={`rotate(-90 14 ${pad.top + innerH / 2})`}
            fontSize="11"
            fill="#64748b"
          >
            {yTitle}
          </text>
        )}
      </svg>
      {hovered !== null && data[hovered] && (
        <div className="chart-tooltip">
          <strong>{data[hovered][xKey]}</strong>: {data[hovered][yKey]}
        </div>
      )}
    </div>
  );
}
