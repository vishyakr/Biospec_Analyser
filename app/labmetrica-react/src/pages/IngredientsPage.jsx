import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG, SAFETY_NOTES } from '../data/chemistryData';
import { formatNumber } from '../utils/calculations';
import { AlertBanner, MetricCard } from '../components/Common';

export function IngredientsPage({ ingredients }) {
  const [searchDetail, setSearchDetail] = useState('');
  const [selectedName, setSelectedName] = useState('');

  const filtered = useMemo(() => {
    const q = searchDetail.trim().toLowerCase();
    if (!q) return ingredients;
    return ingredients.filter(
      (item) =>
        String(item.name || '').toLowerCase().includes(q) ||
        String(item.cas || '').toLowerCase().includes(q)
    );
  }, [ingredients, searchDetail]);

  const effectiveSelected = useMemo(() => {
    if (filtered.length === 0) return null;
    const match = filtered.find((item) => item.name === selectedName);
    return match || filtered[0];
  }, [filtered, selectedName]);

  const cfg = effectiveSelected
    ? HAZARD_CONFIG[effectiveSelected.hazard] || HAZARD_CONFIG.UNKNOWN
    : null;
  const notes = effectiveSelected
    ? SAFETY_NOTES[effectiveSelected.hazard] || ['No specific notes available.']
    : [];

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>Ingredient Detail</h1>
        <p className="page-subtitle">
          Select any ingredient to view its full safety profile.
        </p>
      </div>

      <div className="card form-grid-2">
        <div className="form-field">
          <label className="field-label" htmlFor="ing-detail-search">
            Search ingredient
          </label>
          <input
            id="ing-detail-search"
            type="search"
            className="text-input"
            placeholder="Type a name or CAS number..."
            value={searchDetail}
            onChange={(e) => setSearchDetail(e.target.value)}
          />
        </div>

        <div className="form-field">
          <label className="field-label" htmlFor="ing-detail-select">
            Select ingredient
          </label>
          <select
            id="ing-detail-select"
            className="select-input"
            value={effectiveSelected?.name || ''}
            onChange={(e) => setSelectedName(e.target.value)}
            disabled={filtered.length === 0}
          >
            {filtered.map((item) => (
              <option key={item.name} value={item.name}>
                {item.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {filtered.length === 0 ? (
        <AlertBanner type="warning">
          No ingredients found. Try a different search term.
        </AlertBanner>
      ) : (
        effectiveSelected && (
          <>
            <div className="card detail-hero">
              <div>
                <h2 className="detail-name">{effectiveSelected.name}</h2>
                <code className="formula-block">{effectiveSelected.formula}</code>
              </div>
              <div
                className="detail-hazard-box"
                style={{ backgroundColor: cfg.bg, color: cfg.fg }}
              >
                {cfg.icon} {effectiveSelected.hazard}
              </div>
            </div>

            <div className="metrics-grid metrics-grid--5">
              <MetricCard label="Mol. Weight" value={`${formatNumber(effectiveSelected.mw, 2)} g/mol`} />
              <MetricCard label="pH" value={effectiveSelected.ph} />
              <MetricCard label="Quantity" value={effectiveSelected.qty} />
              <MetricCard label="Purity" value={`${effectiveSelected.purity}%`} />
              <MetricCard label="CAS Number" value={effectiveSelected.cas} />
            </div>

            <div className="card">
              <h3 className="card-title">Safety Notes</h3>
              <ul className="safety-notes-list">
                {notes.map((note, idx) => (
                  <li key={idx}>{note}</li>
                ))}
              </ul>
              <p className="caption-muted">
                Data source: BioSpec internal database · CAS: {effectiveSelected.cas}
              </p>
            </div>
          </>
        )
      )}
    </div>
  );
}
