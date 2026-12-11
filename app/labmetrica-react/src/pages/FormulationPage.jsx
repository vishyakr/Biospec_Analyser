import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG } from '../data/chemistryData';
import {
  computeFormulationSummary,
  computeHazardCounts,
  formatNumber,
} from '../utils/calculations';
import { AlertBanner, HazardBadge, MetricCard, DataTable } from '../components/Common';
import { SimpleBarChart } from '../components/charts/SimpleBarChart';

const UNITS = ['g', 'mg', 'ml', 'µl', '%w/v'];

export function FormulationPage({ ingredients, formulation, setFormulation }) {
  const [selectedName, setSelectedName] = useState(ingredients[0]?.name || '');
  const [amount, setAmount] = useState(1.0);
  const [unit, setUnit] = useState('g');
  const [feedback, setFeedback] = useState('');

  const handleAdd = (e) => {
    e.preventDefault();
    const row = ingredients.find((item) => item.name === selectedName);
    if (!row) return;
    setFormulation((prev) => [
      ...prev,
      {
        id: `${row.name}-${Date.now()}-${Math.random()}`,
        name: row.name,
        formula: row.formula,
        amount: Number(amount),
        unit,
        mw: row.mw,
        ph: row.ph,
        purity: row.purity,
        hazard: row.hazard,
        cas: row.cas,
      },
    ]);
    setFeedback(`Added ${row.name}`);
  };

  const summary = useMemo(() => computeFormulationSummary(formulation), [formulation]);
  const hazardCounts = useMemo(() => computeHazardCounts(formulation), [formulation]);

  const columns = [
    { key: 'name', label: 'Name' },
    { key: 'formula', label: 'Formula', render: (v) => <code className="inline-code">{v}</code> },
    { key: 'amount', label: 'Amount', align: 'right' },
    { key: 'unit', label: 'Unit' },
    { key: 'mw', label: 'MW', align: 'right' },
    { key: 'ph', label: 'pH', align: 'right' },
    { key: 'purity', label: 'Purity (%)', align: 'right' },
    { key: 'hazard', label: 'Hazard', render: (v) => <HazardBadge hazard={v} /> },
    { key: 'cas', label: 'CAS' },
  ];

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>Formulation Builder</h1>
        <p className="page-subtitle">
          Add ingredients to build a formulation and get an overall safety profile.
        </p>
      </div>

      <form className="card builder-form" onSubmit={handleAdd}>
        <div className="form-field builder-select">
          <label className="field-label" htmlFor="form-ing-select">
            Select ingredient
          </label>
          <select
            id="form-ing-select"
            className="select-input"
            value={selectedName}
            onChange={(e) => setSelectedName(e.target.value)}
          >
            {ingredients.map((item) => (
              <option key={item.name} value={item.name}>
                {item.name}
              </option>
            ))}
          </select>
        </div>

        <div className="form-field">
          <label className="field-label" htmlFor="form-amount">
            Amount
          </label>
          <input
            id="form-amount"
            type="number"
            min="0.1"
            step="0.1"
            className="text-input"
            value={amount}
            onChange={(e) => setAmount(Math.max(0.1, Number(e.target.value) || 0.1))}
          />
        </div>

        <div className="form-field">
          <label className="field-label" htmlFor="form-unit">
            Unit
          </label>
          <select
            id="form-unit"
            className="select-input"
            value={unit}
            onChange={(e) => setUnit(e.target.value)}
          >
            {UNITS.map((u) => (
              <option key={u} value={u}>
                {u}
              </option>
            ))}
          </select>
        </div>

        <div className="builder-actions">
          <button type="submit" className="btn btn-primary">
            ➕ Add to formulation
          </button>
        </div>
      </form>

      {feedback && <AlertBanner type="success">{feedback}</AlertBanner>}

      {formulation.length > 0 ? (
        <>
          <div className="metrics-grid metrics-grid--4">
            <MetricCard label="Total Ingredients" value={summary.total} />
            <MetricCard
              label="Avg pH"
              value={Number.isFinite(summary.avgPh) ? summary.avgPh.toFixed(2) : '—'}
            />
            <MetricCard
              label="Avg Mol. Weight"
              value={Number.isFinite(summary.avgMw) ? `${formatNumber(summary.avgMw, 0)} g/mol` : '—'}
            />
            <MetricCard
              label="Danger Count"
              value={summary.dangerCount}
              delta={summary.dangerCount > 2 ? 'High risk' : 'Acceptable'}
              deltaTone={summary.dangerCount > 2 ? 'danger' : 'success'}
            />
          </div>

          {summary.riskLevel === 'LOW' && (
            <AlertBanner type="success">
              ✅ Overall Formulation Risk: LOW — No dangerous ingredients detected
            </AlertBanner>
          )}
          {summary.riskLevel === 'MEDIUM' && (
            <AlertBanner type="warning">
              ⚠️ Overall Formulation Risk: MEDIUM — {summary.dangerCount} dangerous ingredient(s) present
            </AlertBanner>
          )}
          {summary.riskLevel === 'HIGH' && (
            <AlertBanner type="error">
              🔴 Overall Formulation Risk: HIGH — {summary.dangerCount} dangerous ingredients detected
            </AlertBanner>
          )}

          <div className="card">
            <h3 className="card-title">Ingredient List</h3>
            <DataTable columns={columns} rows={formulation} maxHeight={340} />
          </div>

          <div className="card">
            <h3 className="card-title">Hazard Breakdown</h3>
            <SimpleBarChart
              data={hazardCounts}
              xKey="hazard"
              yKey="count"
              getColor={(d) => HAZARD_CONFIG[d.hazard]?.color || '#95a5a6'}
              height={240}
            />
          </div>

          <div>
            <button
              type="button"
              className="btn btn-danger-outline"
              onClick={() => {
                setFormulation([]);
                setFeedback('');
              }}
            >
              🗑️ Clear formulation
            </button>
          </div>
        </>
      ) : (
        <AlertBanner type="info">
          No ingredients added yet. Use the selector above to build your formulation.
        </AlertBanner>
      )}
    </div>
  );
}
