import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG } from '../data/chemistryData';
import {
  sortHandlingOrder,
  computeRequiredEquipment,
  computeDisposalGroups,
  formatWorkflowReportTxt,
  formatNumber,
} from '../utils/calculations';
import { downloadTextFile } from '../utils/csv';
import { AlertBanner, MultiSelect } from '../components/Common';

const CHECKLIST_ITEMS = [
  'SDS sheets available for all ingredients',
  'Fume hood operational and tested',
  'Waste disposal containers prepared',
  'Experiment logged in lab notebook',
  'Eyewash station and fire extinguisher accessible',
  'Supervisor informed',
];

export function LabWorkflowPage({ ingredients }) {
  const [selectedNames, setSelectedNames] = useState([]);
  const [checked, setChecked] = useState({});

  const selectedRows = useMemo(() => {
    const picked = new Set(selectedNames);
    return ingredients.filter((r) => picked.has(r.name));
  }, [ingredients, selectedNames]);

  const sortedRows = useMemo(() => sortHandlingOrder(selectedRows), [selectedRows]);
  const equipment = useMemo(() => computeRequiredEquipment(selectedRows), [selectedRows]);
  const disposal = useMemo(() => computeDisposalGroups(selectedRows), [selectedRows]);

  const hasDanger = selectedRows.some((r) => r.hazard === 'DANGER');
  const hasWarning = selectedRows.some((r) => r.hazard === 'WARNING');

  const handleDownload = () => {
    const txt = formatWorkflowReportTxt(sortedRows, equipment, disposal);
    downloadTextFile(txt, 'biospec_lab_workflow.txt', 'text/plain;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🧪 Lab Workflow Assistant</h1>
        <p className="page-subtitle">
          Select ingredients for your experiment and get a safe step-by-step protocol.
        </p>
      </div>

      <div className="card">
        <MultiSelect
          label="Select ingredients for your experiment"
          options={ingredients.map((r) => r.name)}
          selected={selectedNames}
          onChange={setSelectedNames}
          placeholder="The assistant generates a safe handling order and full protocol..."
        />
      </div>

      {selectedRows.length === 0 ? (
        <div className="empty-hero">
          <div className="empty-hero-icon">🧪</div>
          <div className="empty-hero-title">Select ingredients above to generate your workflow</div>
          <div className="empty-hero-sub">
            Get handling order, PPE checklist, equipment list and disposal guidelines.
          </div>
        </div>
      ) : (
        <>
          <div className="card">
            <h3 className="card-title">✅ Pre-Experiment Checklist</h3>
            {hasDanger ? (
              <AlertBanner type="error">
                🔴 <strong>PPE Required:</strong> Lab coat · Nitrile gloves · Safety goggles · Face
                shield · Fume hood mandatory
              </AlertBanner>
            ) : hasWarning ? (
              <AlertBanner type="warning">
                🟡 <strong>PPE Required:</strong> Lab coat · Nitrile gloves · Safety goggles · Fume
                hood recommended
              </AlertBanner>
            ) : (
              <AlertBanner type="success">
                🟢 <strong>PPE Required:</strong> Lab coat · Gloves · Standard eye protection
              </AlertBanner>
            )}

            <ul className="checklist">
              {CHECKLIST_ITEMS.map((item) => (
                <li key={item}>
                  <label className="checkbox-label">
                    <input
                      type="checkbox"
                      checked={Boolean(checked[item])}
                      onChange={(e) =>
                        setChecked((prev) => ({ ...prev, [item]: e.target.checked }))
                      }
                    />
                    <span>{item}</span>
                  </label>
                </li>
              ))}
            </ul>
          </div>

          <div className="card">
            <h3 className="card-title">🔢 Safe Handling Order</h3>
            <p className="caption-muted">Handle safest ingredients first, most hazardous last.</p>
            <div className="page-stack">
              {sortedRows.map((row, idx) => {
                const cfg = HAZARD_CONFIG[row.hazard] || HAZARD_CONFIG.UNKNOWN;
                return (
                  <div
                    key={row.name}
                    className="workflow-step-card"
                    style={{ backgroundColor: cfg.bg, borderLeftColor: cfg.fg }}
                  >
                    <div className="workflow-step-main">
                      <span className="workflow-step-num" style={{ color: cfg.fg }}>
                        #{idx + 1}
                      </span>
                      <span className="workflow-step-name">{row.name}</span>
                      <code className="inline-code">{row.formula}</code>
                    </div>
                    <div className="workflow-step-meta">
                      <span style={{ color: cfg.fg }}>
                        {cfg.icon} {row.hazard}
                      </span>
                      <span>
                        pH {row.ph} · MW {formatNumber(row.mw, 2)} g/mol · Purity {row.purity}%
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="form-grid-2">
            <div className="card">
              <h3 className="card-title">🧰 Equipment Needed</h3>
              <ul className="bullet-list">
                {equipment.map((eq) => (
                  <li key={eq}>{eq}</li>
                ))}
              </ul>
            </div>

            <div className="card">
              <h3 className="card-title">🗑️ Disposal Guidelines</h3>
              <div className="disposal-list">
                {Object.entries(disposal).map(([group, items]) =>
                  items.length > 0 ? (
                    <div key={group} className="disposal-item">
                      <strong>{group}:</strong> {items.join(', ')}
                    </div>
                  ) : null
                )}
              </div>
            </div>
          </div>

          <div>
            <button type="button" className="btn btn-primary" onClick={handleDownload}>
              ⬇️ Download workflow as TXT
            </button>
          </div>
        </>
      )}
    </div>
  );
}
