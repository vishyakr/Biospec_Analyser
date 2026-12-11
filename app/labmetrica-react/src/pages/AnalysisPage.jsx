import React, { useState, useMemo } from 'react';
import { HAZARD_LEVELS } from '../data/chemistryData';
import { mean, formatSafetyReportTxt } from '../utils/calculations';
import { toCsv, downloadTextFile, REQUIRED_INGREDIENT_COLUMNS } from '../utils/csv';
import { HazardBadge, MetricCard, DataTable, MultiSelect } from '../components/Common';

export function AnalysisPage({ ingredients }) {
  const [hazardSelect, setHazardSelect] = useState([...HAZARD_LEVELS]);
  const [nameSelect, setNameSelect] = useState([]);

  const reportRows = useMemo(() => {
    if (nameSelect.length > 0) {
      const picked = new Set(nameSelect);
      return ingredients.filter((r) => picked.has(r.name));
    }
    const allowed = new Set(hazardSelect);
    return ingredients.filter((r) => allowed.has(r.hazard));
  }, [ingredients, hazardSelect, nameSelect]);

  const dangerEntries = useMemo(
    () => reportRows.filter((r) => r.hazard === 'DANGER').length,
    [reportRows]
  );
  const avgPurity = useMemo(
    () => mean(reportRows.map((r) => r.purity)),
    [reportRows]
  );

  const columns = [
    { key: 'name', label: 'Name' },
    { key: 'formula', label: 'Formula', render: (v) => <code className="inline-code">{v}</code> },
    { key: 'mw', label: 'MW', align: 'right' },
    { key: 'ph', label: 'pH', align: 'right' },
    { key: 'qty', label: 'Qty' },
    { key: 'purity', label: 'Purity (%)', align: 'right' },
    { key: 'cas', label: 'CAS' },
    { key: 'hazard', label: 'Hazard', render: (v) => <HazardBadge hazard={v} /> },
  ];

  const handleDownloadCsv = () => {
    const csv = toCsv(reportRows, REQUIRED_INGREDIENT_COLUMNS);
    downloadTextFile(csv, 'biospec_safety_report.csv', 'text/csv;charset=utf-8');
  };

  const handleDownloadTxt = () => {
    const txt = formatSafetyReportTxt(reportRows);
    downloadTextFile(txt, 'biospec_safety_report.txt', 'text/plain;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>Safety Report Export</h1>
        <p className="page-subtitle">
          Generate and download a safety report for any set of ingredients.
        </p>
      </div>

      <div className="card">
        <h3 className="card-title">Select ingredients to include</h3>
        <div className="form-grid-2">
          <MultiSelect
            label="Filter by hazard"
            options={HAZARD_LEVELS}
            selected={hazardSelect}
            onChange={setHazardSelect}
            placeholder="Choose hazards..."
          />
          <MultiSelect
            label="Or pick specific ingredients"
            options={ingredients.map((r) => r.name)}
            selected={nameSelect}
            onChange={setNameSelect}
            placeholder="Pick specific ingredients..."
          />
        </div>
      </div>

      <div className="card">
        <p className="section-lead">
          <strong>{reportRows.length} ingredients</strong> will be included in the report.
        </p>
        <DataTable columns={columns} rows={reportRows} maxHeight={380} />
      </div>

      <div className="metrics-grid metrics-grid--3">
        <MetricCard label="Total" value={reportRows.length} />
        <MetricCard label="Danger entries" value={dangerEntries} />
        <MetricCard
          label="Avg purity"
          value={Number.isFinite(avgPurity) ? `${avgPurity.toFixed(1)}%` : '—'}
        />
      </div>

      <div className="card">
        <h3 className="card-title">Download Report</h3>
        <div className="button-row">
          <button type="button" className="btn btn-primary" onClick={handleDownloadCsv}>
            ⬇️ Download as CSV
          </button>
          <button type="button" className="btn btn-secondary" onClick={handleDownloadTxt}>
            ⬇️ Download as TXT
          </button>
        </div>
      </div>
    </div>
  );
}
