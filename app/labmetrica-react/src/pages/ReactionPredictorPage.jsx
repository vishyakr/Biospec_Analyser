import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG } from '../data/chemistryData';
import { getCombinedHazard, predictReactions } from '../utils/calculations';
import { AlertBanner, MultiSelect } from '../components/Common';

export function ReactionPredictorPage({ ingredients }) {
  const [selectedNames, setSelectedNames] = useState([]);

  const selectedRows = useMemo(() => {
    const picked = new Set(selectedNames);
    return ingredients.filter((r) => picked.has(r.name));
  }, [ingredients, selectedNames]);

  const worstHazard = useMemo(
    () => (selectedRows.length >= 2 ? getCombinedHazard(selectedRows) : null),
    [selectedRows]
  );

  const { known, unknown } = useMemo(
    () => (selectedNames.length >= 2 ? predictReactions(selectedNames) : { known: [], unknown: [] }),
    [selectedNames]
  );

  const cfg = worstHazard ? HAZARD_CONFIG[worstHazard] || HAZARD_CONFIG.UNKNOWN : null;

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>⚗️ Reaction &amp; Condition Predictor</h1>
        <p className="page-subtitle">
          Select 2 or more ingredients to predict interactions, required conditions, and combined hazard.
        </p>
      </div>

      <div className="card">
        <MultiSelect
          label="Select 2 or more ingredients"
          options={ingredients.map((r) => r.name)}
          selected={selectedNames}
          onChange={setSelectedNames}
          placeholder="Choose ingredients to see predicted reactions and conditions..."
        />
      </div>

      {selectedNames.length < 2 ? (
        <div className="empty-hero">
          <div className="empty-hero-icon">⚗️</div>
          <div className="empty-hero-title">Select at least 2 ingredients above</div>
          <div className="empty-hero-sub">
            The predictor will find known reactions, conditions, temperatures, and hazard changes.
          </div>
        </div>
      ) : (
        <>
          <div
            className="combined-hazard-banner"
            style={{ backgroundColor: cfg.bg, borderLeftColor: cfg.fg }}
          >
            <strong style={{ color: cfg.fg }}>
              {cfg.icon} Combined Hazard Level: {worstHazard}
            </strong>{' '}
            — based on highest-risk ingredient in selection
          </div>

          <div className="card">
            <h3 className="card-title">Known Reactions</h3>
            {known.length === 0 ? (
              <AlertBanner type="info">
                No known direct reactions found between selected ingredients. This does not mean
                they are safe to combine — always verify with SDS and literature.
              </AlertBanner>
            ) : (
              <div className="page-stack">
                {known.map((rxn) => {
                  const riseColor = String(rxn.hazard_rise || '').includes('DANGER')
                    ? '#e74c3c'
                    : '#f39c12';
                  return (
                    <div key={`${rxn.pair[0]}-${rxn.pair[1]}`} className="reaction-card">
                      <div className="reaction-title">
                        {rxn.pair[0]} + {rxn.pair[1]}
                      </div>
                      <div className="reaction-type">{rxn.type}</div>
                      <code className="reaction-eq">{rxn.equation}</code>
                      <table className="reaction-table">
                        <tbody>
                          <tr>
                            <td>⚗️ <strong>Conditions</strong></td>
                            <td>{rxn.conditions}</td>
                          </tr>
                          <tr>
                            <td>🌡️ <strong>Temperature</strong></td>
                            <td>{rxn.temp}</td>
                          </tr>
                          <tr>
                            <td>🧪 <strong>Outcome</strong></td>
                            <td>{rxn.outcome}</td>
                          </tr>
                          <tr>
                            <td>📈 <strong>Hazard change</strong></td>
                            <td style={{ color: riseColor, fontWeight: 600 }}>
                              {rxn.hazard_rise}
                            </td>
                          </tr>
                          <tr>
                            <td>⚠️ <strong>Warning</strong></td>
                            <td>{rxn.warning}</td>
                          </tr>
                        </tbody>
                      </table>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="card">
            <h3 className="card-title">Compatibility Notes</h3>
            {unknown.length === 0 ? (
              <p className="caption-muted">All selected pairs have documented interaction records above.</p>
            ) : (
              <ul className="compat-list">
                {unknown.map(([a, b]) => (
                  <li key={`${a}-${b}`}>
                    <strong>{a}</strong> + <strong>{b}</strong> — no reaction data in database. Verify
                    independently.
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  );
}
