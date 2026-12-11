import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG, HAZARD_LEVELS } from '../data/chemistryData';
import { computeRiskScores, getRiskInterpretation } from '../utils/calculations';
import { toCsv, downloadTextFile } from '../utils/csv';
import { AlertBanner, DataTable, MultiSelect } from '../components/Common';
import { RiskHeatmapChart } from '../components/charts/RiskHeatmapChart';

const DIMS = ['Toxicity', 'pH Risk', 'Purity Risk', 'MW Complexity', 'Overall Risk'];

function overallCellStyle(val) {
  if (val >= 75) return { backgroundColor: '#fde8e8', color: '#c0392b', fontWeight: 600 };
  if (val >= 50) return { backgroundColor: '#fef9e7', color: '#d35400', fontWeight: 600 };
  if (val >= 25) return { backgroundColor: '#fffde7', color: '#b7950b', fontWeight: 600 };
  return { backgroundColor: '#eafaf1', color: '#1e8449', fontWeight: 600 };
}

function scoreColor(score) {
  if (score >= 75) return '#e74c3c';
  if (score >= 50) return '#f39c12';
  if (score >= 25) return '#f5c518';
  return '#27ae60';
}

export function RiskHeatmapPage({ ingredients }) {
  const [activeTab, setActiveTab] = useState('heatmap');
  const [selectedHazards, setSelectedHazards] = useState([...HAZARD_LEVELS]);
  const [topN, setTopN] = useState(30);
  const [lookupQuery, setLookupQuery] = useState('');

  const heatmapRows = useMemo(
    () => ingredients.map((r) => computeRiskScores(r)),
    [ingredients]
  );

  const filteredHm = useMemo(() => {
    const allowed = new Set(selectedHazards);
    return heatmapRows
      .filter((r) => allowed.has(r.hazard))
      .sort((a, b) => b['Overall Risk'] - a['Overall Risk'])
      .slice(0, topN);
  }, [heatmapRows, selectedHazards, topN]);

  const lookupMatches = useMemo(() => {
    const q = lookupQuery.trim().toLowerCase();
    if (!q) return [];
    return heatmapRows.filter((r) => r.name.toLowerCase().includes(q));
  }, [heatmapRows, lookupQuery]);

  const tableCols = [
    { key: 'name', label: 'Name' },
    { key: 'hazard', label: 'Hazard' },
    { key: 'Toxicity', label: 'Toxicity', align: 'right' },
    { key: 'pH Risk', label: 'pH Risk', align: 'right' },
    { key: 'Purity Risk', label: 'Purity Risk', align: 'right' },
    { key: 'MW Complexity', label: 'MW Complexity', align: 'right' },
    {
      key: 'Overall Risk',
      label: 'Overall Risk',
      align: 'right',
      cellStyle: (val) => overallCellStyle(val),
    },
  ];

  const handleDownload = () => {
    const csv = toCsv(filteredHm, ['name', 'hazard', ...DIMS]);
    downloadTextFile(csv, 'biospec_risk_heatmap.csv', 'text/csv;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🌡️ Risk Heatmap</h1>
        <p className="page-subtitle">
          Visual risk matrix of all ingredients across multiple hazard dimensions.
        </p>
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'heatmap' ? 'is-active' : ''}`}
          onClick={() => setActiveTab('heatmap')}
        >
          📊 Full Heatmap
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'lookup' ? 'is-active' : ''}`}
          onClick={() => setActiveTab('lookup')}
        >
          🔍 Ingredient Lookup
        </button>
      </div>

      {activeTab === 'heatmap' ? (
        <div className="page-stack">
          <div className="card form-grid-2">
            <MultiSelect
              label="Filter by hazard"
              options={HAZARD_LEVELS}
              selected={selectedHazards}
              onChange={setSelectedHazards}
            />
            <div className="form-field">
              <label className="field-label" htmlFor="hm-topn">
                Show top N by overall risk: <strong>{topN}</strong>
              </label>
              <input
                id="hm-topn"
                type="range"
                min={5}
                max={Math.max(5, ingredients.length)}
                value={Math.min(topN, Math.max(5, ingredients.length))}
                onChange={(e) => setTopN(Number(e.target.value))}
              />
            </div>
          </div>

          {filteredHm.length === 0 ? (
            <AlertBanner type="warning">No data to display. Adjust filters.</AlertBanner>
          ) : (
            <>
              <div className="card">
                <RiskHeatmapChart rows={filteredHm} />
              </div>

              <div className="card">
                <div className="card-header-row">
                  <h3 className="card-title">Risk Score Table</h3>
                  <button type="button" className="btn btn-secondary" onClick={handleDownload}>
                    ⬇️ Download risk scores CSV
                  </button>
                </div>
                <DataTable columns={tableCols} rows={filteredHm} maxHeight={400} />
              </div>
            </>
          )}
        </div>
      ) : (
        <div className="page-stack">
          <div className="card">
            <h3 className="card-title">🔍 Search a specific ingredient</h3>
            <input
              type="search"
              className="text-input"
              placeholder="Type ingredient name..."
              value={lookupQuery}
              onChange={(e) => setLookupQuery(e.target.value)}
            />
          </div>

          {!lookupQuery.trim() ? (
            <div className="empty-hero">
              <div className="empty-hero-icon">🔍</div>
              <div className="empty-hero-sub">
                Type an ingredient name above to see its full risk breakdown.
              </div>
            </div>
          ) : lookupMatches.length === 0 ? (
            <AlertBanner type="error">
              No ingredient found matching &lsquo;{lookupQuery}&rsquo;.
            </AlertBanner>
          ) : (
            lookupMatches.map((row) => {
              const cfg = HAZARD_CONFIG[row.hazard] || HAZARD_CONFIG.UNKNOWN;
              return (
                <div
                  key={row.name}
                  className="risk-card"
                  style={{ backgroundColor: cfg.bg, borderLeftColor: cfg.fg }}
                >
                  <div className="risk-card-head">
                    <span className="risk-card-title">{row.name}</span>
                    <span className="hazard-pill" style={{ backgroundColor: cfg.fg }}>
                      {cfg.icon} {row.hazard}
                    </span>
                  </div>

                  <div className="risk-bars">
                    {DIMS.map((dim) => {
                      const score = row[dim];
                      const barColor = scoreColor(score);
                      return (
                        <div key={dim} className="risk-bar-row">
                          <span className="risk-bar-label">{dim}</span>
                          <div className="risk-bar-track">
                            <div
                              className="risk-bar-fill"
                              style={{ width: `${score}%`, backgroundColor: barColor }}
                            />
                          </div>
                          <span className="risk-bar-val" style={{ color: barColor }}>
                            {Math.round(score)}
                          </span>
                        </div>
                      );
                    })}
                  </div>

                  <div
                    className="risk-interp"
                    style={{ borderColor: `${cfg.fg}44` }}
                  >
                    {getRiskInterpretation(row['Overall Risk'])}
                  </div>
                </div>
              );
            })
          )}
        </div>
      )}
    </div>
  );
}
