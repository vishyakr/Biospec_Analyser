import React, { useState, useRef, useEffect } from 'react';
import { HAZARD_CONFIG } from '../data/chemistryData';

export function HazardBadge({ hazard, size = 'sm' }) {
  const cfg = HAZARD_CONFIG[hazard] || HAZARD_CONFIG.UNKNOWN;
  return (
    <span
      className={`hazard-badge hazard-badge--${size}`}
      style={{ backgroundColor: cfg.bg, color: cfg.fg, borderColor: `${cfg.color}44` }}
    >
      <span>{cfg.icon}</span>
      <span>{cfg.label}</span>
    </span>
  );
}

export function HazardPill({ hazard }) {
  const cfg = HAZARD_CONFIG[hazard] || HAZARD_CONFIG.UNKNOWN;
  return (
    <span className="hazard-pill" style={{ backgroundColor: cfg.color }}>
      {cfg.icon} {cfg.label}
    </span>
  );
}

export function MetricCard({ label, value, help, delta, deltaTone = 'neutral' }) {
  return (
    <div className="metric-card" title={help || ''}>
      <div className="metric-label">
        <span>{label}</span>
        {help && (
          <span className="metric-help" title={help} aria-label={help}>
            ?
          </span>
        )}
      </div>
      <div className="metric-value">{value}</div>
      {delta && <div className={`metric-delta metric-delta--${deltaTone}`}>{delta}</div>}
    </div>
  );
}

export function AlertBanner({ type = 'info', children }) {
  return <div className={`alert-banner alert-banner--${type}`}>{children}</div>;
}

export function DataTable({ columns, rows, maxHeight = 400, emptyMessage = 'No data to display.' }) {
  if (!rows || rows.length === 0) {
    return <div className="empty-table">{emptyMessage}</div>;
  }

  return (
    <div className="table-wrap" style={{ maxHeight }}>
      <table className="data-table">
        <thead>
          <tr>
            {columns.map((col) => (
              <th key={col.key} style={col.align ? { textAlign: col.align } : undefined}>
                {col.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, idx) => (
            <tr key={row.id || row.name ? `${row.name}-${idx}` : idx}>
              {columns.map((col) => {
                const raw = row[col.key];
                const cellStyle = col.cellStyle ? col.cellStyle(raw, row) : undefined;
                const rendered = col.render ? col.render(raw, row) : raw;
                return (
                  <td
                    key={col.key}
                    style={{
                      ...(col.align ? { textAlign: col.align } : {}),
                      ...(cellStyle || {}),
                    }}
                  >
                    {rendered}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MultiSelect({
  label,
  options,
  selected,
  onChange,
  placeholder = 'Select options...',
  help,
}) {
  const [open, setOpen] = useState(false);
  const [filter, setFilter] = useState('');
  const containerRef = useRef(null);

  useEffect(() => {
    function handleOutside(e) {
      if (containerRef.current && !containerRef.current.contains(e.target)) {
        setOpen(false);
      }
    }
    document.addEventListener('mousedown', handleOutside);
    return () => document.removeEventListener('mousedown', handleOutside);
  }, []);

  const available = options.filter(
    (opt) =>
      !selected.includes(opt) &&
      opt.toLowerCase().includes(filter.trim().toLowerCase())
  );

  const toggleItem = (opt) => {
    if (selected.includes(opt)) {
      onChange(selected.filter((x) => x !== opt));
    } else {
      onChange([...selected, opt]);
      setFilter('');
    }
  };

  return (
    <div className="multiselect" ref={containerRef}>
      {label && (
        <label className="field-label" title={help || ''}>
          {label}
        </label>
      )}
      <div
        className={`multiselect-box ${open ? 'is-open' : ''}`}
        onClick={() => setOpen(true)}
      >
        <div className="multiselect-tags">
          {selected.map((item) => (
            <span key={item} className="multiselect-tag">
              {item}
              <button
                type="button"
                aria-label={`Remove ${item}`}
                onClick={(e) => {
                  e.stopPropagation();
                  onChange(selected.filter((x) => x !== item));
                }}
              >
                ×
              </button>
            </span>
          ))}
          <input
            type="text"
            className="multiselect-input"
            value={filter}
            placeholder={selected.length === 0 ? placeholder : ''}
            onFocus={() => setOpen(true)}
            onChange={(e) => {
              setFilter(e.target.value);
              setOpen(true);
            }}
          />
        </div>
        {selected.length > 0 && (
          <button
            type="button"
            className="multiselect-clear"
            title="Clear all"
            onClick={(e) => {
              e.stopPropagation();
              onChange([]);
            }}
          >
            Clear
          </button>
        )}
      </div>
      {open && (
        <div className="multiselect-dropdown">
          {available.length === 0 ? (
            <div className="multiselect-empty">No matching options</div>
          ) : (
            available.slice(0, 60).map((opt) => (
              <button
                key={opt}
                type="button"
                className="multiselect-option"
                onClick={() => toggleItem(opt)}
              >
                {opt}
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
