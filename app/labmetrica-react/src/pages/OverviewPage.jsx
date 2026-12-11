import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG, HAZARD_LEVELS } from '../data/chemistryData';
import {
  filterOverviewIngredients,
  computeOverviewMetrics,
  computeHazardCounts,
  computePhHistogram,
  computeMwBins,
  formatNumber,
} from '../utils/calculations';
import { HazardBadge, MetricCard, DataTable } from '../components/Common';
import { SimpleBarChart } from '../components/charts/SimpleBarChart';

const FILTER_BUTTONS = ['ALL', ...HAZARD_LEVELS];

export function OverviewPage({ ingredients }) {
  const [hazardFilter, setHazardFilter] = useState('ALL');
  const [search, setSearch] = useState('');

  const filtered = useMemo(
    () => filterOverviewIngredients(ingredients, hazardFilter, search),
    [ingredients, hazardFilter, search]
  );

  const metrics = useMemo(() => computeOverviewMetrics(filtered), [filtered]);
  const hazardCounts = useMemo(() => computeHazardCounts(filtered), [filtered]);
  const phHist = useMemo(() => computePhHistogram(filtered, 7), [filtered]);
  const mwBins = useMemo(() => computeMwBins(filtered), [filtered]);

  const columns = [
    { key: 'name', label: 'Name' },
    { key: 'formula', label: 'Formula', render: (v) => <code className="inline-code">{v}</code> },
    { key: 'mw', label: 'MW (g/mol)', align: 'right', render: (v) => formatNumber(v, 2) },
    { key: 'ph', label: 'pH', align: 'right' },
    { key: 'qty', label: 'Qty' },
    { key: 'purity', label: 'Purity (%)', align: 'right' },
    { key: 'cas', label: 'CAS' },
    {
      key: 'hazard',
      label: 'Hazard',
      render: (val) => <HazardBadge hazard={val} />,
    },
  ];

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>Labmetrica</h1>
      </div>

      <div className="overview-controls">
        <input
          type="search"
          className="text-input search-input"
          placeholder="🔍 Search name, formula, CAS..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <div className="filter-pill-group" role="group" aria-label="Filter by hazard">
          {FILTER_BUTTONS.map((btn) => (
            <button
              key={btn}
              type="button"
              className={`filter-pill ${hazardFilter === btn ? 'is-active' : ''}`}
              onClick={() => setHazardFilter(btn)}
            >
              {btn}
            </button>
          ))}
        </div>
      </div>

      <div className="metrics-grid metrics-grid--4">
        <MetricCard
          label="TOTAL INGREDIENTS"
          value={metrics.total}
          help="Registered in library"
        />
        <MetricCard
          label="AVG MOL. WEIGHT"
          value={Number.isFinite(metrics.avgMw) ? `${formatNumber(metrics.avgMw, 0)} g/mol` : '—'}
        />
        <MetricCard
          label="AVG pH"
          value={Number.isFinite(metrics.avgPh) ? metrics.avgPh.toFixed(2) : '—'}
          help="Across dataset"
        />
        <MetricCard
          label="DANGER RATIO"
          value={Number.isFinite(metrics.dangerRatio) ? `${metrics.dangerRatio.toFixed(1)}%` : '—'}
          help="High-hazard entries"
        />
      </div>

      <div className="charts-grid-3">
        <div className="card">
          <div className="card-eyebrow">DISTRIBUTION</div>
          <h3 className="card-title">Hazard Classification</h3>
          <SimpleBarChart
            data={hazardCounts}
            xKey="hazard"
            yKey="count"
            getColor={(d) => HAZARD_CONFIG[d.hazard]?.color || '#95a5a6'}
            height={260}
          />
        </div>

        <div className="card">
          <div className="card-eyebrow">ACIDITY PROFILE</div>
          <h3 className="card-title">pH Distribution</h3>
          <SimpleBarChart
            data={phHist}
            xKey="label"
            yKey="count"
            defaultColor="#2c4a8c"
            angleLabels
            height={260}
          />
        </div>

        <div className="card">
          <div className="card-eyebrow">MASS PROFILE</div>
          <h3 className="card-title">Mol. Weight Distribution</h3>
          <SimpleBarChart
            data={mwBins}
            xKey="label"
            yKey="count"
            defaultColor="#1a2f5e"
            height={260}
          />
        </div>
      </div>

      <div className="card">
        <div className="card-eyebrow">LIBRARY</div>
        <h3 className="card-title">
          Ingredients — {filtered.length} rows
        </h3>
        <DataTable columns={columns} rows={filtered} maxHeight={420} />
      </div>
    </div>
  );
}
