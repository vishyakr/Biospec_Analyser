import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG } from '../data/chemistryData';
import { mean, computeHazardCounts, formatNumber } from '../utils/calculations';
import {
  parseCsv,
  toCsv,
  downloadTextFile,
  REQUIRED_INGREDIENT_COLUMNS,
} from '../utils/csv';
import { mergeIngredients } from '../services/api';
import { AlertBanner, HazardBadge, MetricCard, DataTable } from '../components/Common';
import { SimpleBarChart } from '../components/charts/SimpleBarChart';

const TEMPLATE_ROW = [
  {
    name: 'Example Compound',
    formula: 'C2H5OH',
    mw: 46.07,
    ph: 7.0,
    qty: '100ml',
    purity: 99.5,
    cas: '64-17-5',
    hazard: 'SAFE',
  },
];

export function DatasetsPage({ ingredients, onIngredientsUpdated }) {
  const [batchRows, setBatchRows] = useState(null);
  const [errorMsg, setErrorMsg] = useState('');
  const [mergeMsg, setMergeMsg] = useState('');
  const [merging, setMerging] = useState(false);

  const handleDownloadTemplate = () => {
    const csv = toCsv(TEMPLATE_ROW, REQUIRED_INGREDIENT_COLUMNS);
    downloadTextFile(csv, 'biospec_template.csv', 'text/csv;charset=utf-8');
  };

  const handleFileChange = async (e) => {
    setErrorMsg('');
    setMergeMsg('');
    setBatchRows(null);
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const { headers, rows } = parseCsv(text);
      const headerSet = new Set(headers);
      const missing = REQUIRED_INGREDIENT_COLUMNS.filter((c) => !headerSet.has(c));
      if (missing.length > 0) {
        setErrorMsg(`Missing columns: ${missing.join(', ')}`);
        return;
      }
      setBatchRows(rows);
    } catch (err) {
      setErrorMsg(`Error reading file: ${err.message}`);
    }
  };

  const handleMerge = async () => {
    if (!batchRows || batchRows.length === 0) return;
    setMerging(true);
    setErrorMsg('');
    try {
      const result = await mergeIngredients(batchRows, ingredients);
      onIngredientsUpdated(result.ingredients);
      setMergeMsg(
        `✅ Merged — database now has ${result.count} ingredients (${result.added} new added).`
      );
    } catch (err) {
      setErrorMsg(`Merge failed: ${err.message}`);
    } finally {
      setMerging(false);
    }
  };

  const dangerCount = useMemo(
    () => (batchRows ? batchRows.filter((r) => r.hazard === 'DANGER').length : 0),
    [batchRows]
  );
  const avgMw = useMemo(
    () => (batchRows ? mean(batchRows.map((r) => r.mw)) : NaN),
    [batchRows]
  );
  const avgPh = useMemo(
    () => (batchRows ? mean(batchRows.map((r) => r.ph)) : NaN),
    [batchRows]
  );
  const hazardCounts = useMemo(
    () => (batchRows ? computeHazardCounts(batchRows) : []),
    [batchRows]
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

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>Batch Ingredient Upload</h1>
        <p className="page-subtitle">
          Upload your own CSV file to analyse a custom ingredient list.
        </p>
      </div>

      <div className="card">
        <h3 className="card-title">Required CSV format</h3>
        <code className="formula-block">
          name, formula, mw, ph, qty, purity, cas, hazard
        </code>
        <p className="body-note">
          Hazard must be one of: <strong>DANGER, WARNING, SAFE, INFO, UNKNOWN</strong>
        </p>
        <button type="button" className="btn btn-secondary" onClick={handleDownloadTemplate}>
          ⬇️ Download template CSV
        </button>
      </div>

      <div className="card">
        <h3 className="card-title">Upload your file</h3>
        <label className="file-drop">
          <input type="file" accept=".csv,text/csv" onChange={handleFileChange} />
          <span>Choose a CSV file to inspect and merge</span>
        </label>
      </div>

      {errorMsg && <AlertBanner type="error">{errorMsg}</AlertBanner>}

      {batchRows && (
        <>
          <AlertBanner type="success">
            ✅ File loaded — {batchRows.length} ingredients found
          </AlertBanner>

          <div className="metrics-grid metrics-grid--4">
            <MetricCard label="Total" value={batchRows.length} />
            <MetricCard label="Danger" value={dangerCount} />
            <MetricCard
              label="Avg MW"
              value={Number.isFinite(avgMw) ? `${formatNumber(avgMw, 0)} g/mol` : '—'}
            />
            <MetricCard
              label="Avg pH"
              value={Number.isFinite(avgPh) ? avgPh.toFixed(2) : '—'}
            />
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

          <div className="card">
            <h3 className="card-title">Uploaded Ingredients</h3>
            <DataTable columns={columns} rows={batchRows} maxHeight={360} />
          </div>

          <div className="button-row">
            <button
              type="button"
              className="btn btn-primary"
              disabled={merging}
              onClick={handleMerge}
            >
              {merging ? 'Merging...' : '➕ Merge into main database'}
            </button>
          </div>
          {mergeMsg && <AlertBanner type="success">{mergeMsg}</AlertBanner>}
        </>
      )}
    </div>
  );
}
