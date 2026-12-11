import React, { useState, useMemo } from 'react';
import { solveSimpleDilution, generateSerialDilution } from '../utils/calculations';
import { toCsv, downloadTextFile } from '../utils/csv';
import { AlertBanner, MetricCard, DataTable } from '../components/Common';
import { SerialDilutionChart } from '../components/charts/CurveCharts';

const UNIT_OPTS = ['M', 'mM', 'µM', 'nM', 'mg/mL', 'µg/mL', 'ng/mL', '%'];
const SERIAL_UNITS = ['M', 'mM', 'µM', 'nM', 'mg/mL', 'µg/mL'];
const VOL_OPTS = ['mL', 'µL', 'L'];
const FACTOR_OPTS = ['1:2', '1:3', '1:4', '1:5', '1:10', 'Custom'];

export function DilutionPage() {
  const [mode, setMode] = useState('simple');

  // Simple dilution state
  const [c1Val, setC1Val] = useState(10.0);
  const [c1Unit, setC1Unit] = useState('M');
  const [v1Val, setV1Val] = useState(0.0);
  const [v1Unit, setV1Unit] = useState('mL');
  const [c2Val, setC2Val] = useState(1.0);
  const [c2Unit, setC2Unit] = useState('mM');
  const [v2Val, setV2Val] = useState(100.0);
  const [v2Unit, setV2Unit] = useState('mL');

  // Serial dilution state
  const [stockConc, setStockConc] = useState(10.0);
  const [stockUnit, setStockUnit] = useState('M');
  const [nSteps, setNSteps] = useState(6);
  const [dilutionF, setDilutionF] = useState('1:2');
  const [customFactor, setCustomFactor] = useState(2.0);
  const [volPerStep, setVolPerStep] = useState(1.0);

  const simpleRes = useMemo(
    () =>
      solveSimpleDilution({
        c1Val,
        c1Unit,
        v1Val,
        v1Unit,
        c2Val,
        c2Unit,
        v2Val,
        v2Unit,
      }),
    [c1Val, c1Unit, v1Val, v1Unit, c2Val, c2Unit, v2Val, v2Unit]
  );

  const dfNum = dilutionF === 'Custom' ? customFactor : Number(dilutionF.split(':')[1]);

  const serialRows = useMemo(
    () =>
      generateSerialDilution({
        stockConc,
        stockUnit,
        nSteps,
        dilutionFactor: dfNum,
        volPerStep,
      }),
    [stockConc, stockUnit, nSteps, dfNum, volPerStep]
  );

  const serialCols = [
    { key: 'step', label: 'Step' },
    { key: 'concLabel', label: 'Concentration' },
    { key: 'dilutionLabel', label: 'Dilution' },
    { key: 'fromPrevious', label: 'From previous (mL)', align: 'right' },
    { key: 'diluent', label: 'Diluent (mL)', align: 'right' },
    { key: 'finalVol', label: 'Final vol (mL)', align: 'right' },
  ];

  const handleDownloadSerial = () => {
    const csvRows = serialRows.map((r) => ({
      Step: r.step,
      Concentration: r.concLabel,
      Dilution: r.dilutionLabel,
      'From previous (mL)': r.fromPrevious,
      'Diluent (mL)': r.diluent,
      'Final vol (mL)': r.finalVol,
    }));
    const csv = toCsv(csvRows);
    downloadTextFile(csv, 'biospec_serial_dilution.csv', 'text/csv;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🔽 Dilution Calculator</h1>
        <p className="page-subtitle">C₁V₁ = C₂V₂ solver and serial dilution planner.</p>
      </div>

      <div className="tabs-bar">
        <button
          type="button"
          className={`tab-btn ${mode === 'simple' ? 'is-active' : ''}`}
          onClick={() => setMode('simple')}
        >
          Simple Dilution (C₁V₁ = C₂V₂)
        </button>
        <button
          type="button"
          className={`tab-btn ${mode === 'serial' ? 'is-active' : ''}`}
          onClick={() => setMode('serial')}
        >
          Serial Dilution
        </button>
      </div>

      {mode === 'simple' ? (
        <div className="page-stack">
          <div className="card page-stack">
            <div>
              <h3 className="card-title">Simple Dilution — C₁V₁ = C₂V₂</h3>
              <p className="caption-muted">
                Fill in any three values and leave V₁ blank (set to 0) to solve for it.
              </p>
            </div>

            <div className="form-grid-2">
              <div className="subpanel page-stack">
                <strong>Stock solution (1)</strong>
                <div className="form-grid-2">
                  <div className="form-field">
                    <label className="field-label" htmlFor="c1v">C₁ — Stock concentration</label>
                    <input
                      id="c1v"
                      type="number"
                      min="0"
                      step="0.1"
                      className="text-input"
                      value={c1Val}
                      onChange={(e) => setC1Val(Math.max(0, Number(e.target.value) || 0))}
                    />
                  </div>
                  <div className="form-field">
                    <label className="field-label" htmlFor="c1u">C₁ unit</label>
                    <select
                      id="c1u"
                      className="select-input"
                      value={c1Unit}
                      onChange={(e) => setC1Unit(e.target.value)}
                    >
                      {UNIT_OPTS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="form-grid-2">
                  <div className="form-field">
                    <label className="field-label" htmlFor="v1v">V₁ — Volume to take (0 = solve)</label>
                    <input
                      id="v1v"
                      type="number"
                      min="0"
                      step="0.1"
                      className="text-input"
                      value={v1Val}
                      onChange={(e) => setV1Val(Math.max(0, Number(e.target.value) || 0))}
                    />
                  </div>
                  <div className="form-field">
                    <label className="field-label" htmlFor="v1u">V₁ unit</label>
                    <select
                      id="v1u"
                      className="select-input"
                      value={v1Unit}
                      onChange={(e) => setV1Unit(e.target.value)}
                    >
                      {VOL_OPTS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>

              <div className="subpanel page-stack">
                <strong>Working solution (2)</strong>
                <div className="form-grid-2">
                  <div className="form-field">
                    <label className="field-label" htmlFor="c2v">C₂ — Target concentration</label>
                    <input
                      id="c2v"
                      type="number"
                      min="0"
                      step="0.1"
                      className="text-input"
                      value={c2Val}
                      onChange={(e) => setC2Val(Math.max(0, Number(e.target.value) || 0))}
                    />
                  </div>
                  <div className="form-field">
                    <label className="field-label" htmlFor="c2u">C₂ unit</label>
                    <select
                      id="c2u"
                      className="select-input"
                      value={c2Unit}
                      onChange={(e) => setC2Unit(e.target.value)}
                    >
                      {UNIT_OPTS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                </div>
                <div className="form-grid-2">
                  <div className="form-field">
                    <label className="field-label" htmlFor="v2v">V₂ — Final volume</label>
                    <input
                      id="v2v"
                      type="number"
                      min="0"
                      step="1"
                      className="text-input"
                      value={v2Val}
                      onChange={(e) => setV2Val(Math.max(0, Number(e.target.value) || 0))}
                    />
                  </div>
                  <div className="form-field">
                    <label className="field-label" htmlFor="v2u">V₂ unit</label>
                    <select
                      id="v2u"
                      className="select-input"
                      value={v2Unit}
                      onChange={(e) => setV2Unit(e.target.value)}
                    >
                      {VOL_OPTS.map((u) => (
                        <option key={u} value={u}>{u}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="card page-stack">
            <h3 className="card-title">Result</h3>
            {simpleRes.mode === 'error' && <AlertBanner type="error">{simpleRes.message}</AlertBanner>}
            {simpleRes.mode === 'prompt' && <AlertBanner type="info">{simpleRes.message}</AlertBanner>}

            {simpleRes.mode === 'solved' && (
              <>
                <div className="metrics-grid metrics-grid--3">
                  <MetricCard
                    label="Volume to take (V₁)"
                    value={`${simpleRes.v1SolvedMl.toFixed(4)} mL`}
                  />
                  <MetricCard
                    label="Diluent to add"
                    value={`${simpleRes.diluentMl.toFixed(4)} mL`}
                  />
                  <MetricCard
                    label="Dilution factor"
                    value={simpleRes.dilutionFactor ? `1 : ${simpleRes.dilutionFactor.toFixed(1)}` : '—'}
                  />
                </div>
                <div className="prep-note">
                  <h4>Protocol</h4>
                  <p>
                    Take <strong>{simpleRes.v1SolvedMl.toFixed(3)} mL</strong> of stock ({c1Val}{' '}
                    {c1Unit}) and add <strong>{simpleRes.diluentMl.toFixed(3)} mL</strong> of
                    diluent to reach a final volume of <strong>{v2Val} {v2Unit}</strong> at{' '}
                    <strong>{c2Val} {c2Unit}</strong>.
                  </p>
                </div>
              </>
            )}

            {simpleRes.mode === 'verify' && (
              <>
                <div className="metrics-grid metrics-grid--3">
                  <MetricCard
                    label="Calculated C₂"
                    value={`${simpleRes.calculatedC2.toFixed(4)} (normalised units)`}
                  />
                  <MetricCard
                    label="Diluent to add"
                    value={`${simpleRes.diluentMl.toFixed(4)} mL`}
                  />
                  <MetricCard
                    label="Dilution factor"
                    value={simpleRes.dilutionFactor ? `1 : ${simpleRes.dilutionFactor.toFixed(1)}` : '—'}
                  />
                </div>
                <AlertBanner type="info">
                  All four values provided — showing verification. Set V₁ = 0 to solve for it.
                </AlertBanner>
              </>
            )}
          </div>
        </div>
      ) : (
        <div className="page-stack">
          <div className="card page-stack">
            <h3 className="card-title">Serial Dilution Planner</h3>
            <div className="form-grid-3">
              <div className="form-field">
                <label className="field-label" htmlFor="sd-stock">Stock concentration</label>
                <div className="form-grid-2">
                  <input
                    id="sd-stock"
                    type="number"
                    min="0.0001"
                    step="0.1"
                    className="text-input"
                    value={stockConc}
                    onChange={(e) =>
                      setStockConc(Math.max(0.0001, Number(e.target.value) || 0.0001))
                    }
                  />
                  <select
                    className="select-input"
                    value={stockUnit}
                    onChange={(e) => setStockUnit(e.target.value)}
                  >
                    {SERIAL_UNITS.map((u) => (
                      <option key={u} value={u}>{u}</option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-field">
                <label className="field-label" htmlFor="sd-steps">
                  Number of dilution steps: <strong>{nSteps}</strong>
                </label>
                <input
                  id="sd-steps"
                  type="range"
                  min={2}
                  max={12}
                  value={nSteps}
                  onChange={(e) => setNSteps(Number(e.target.value))}
                />
              </div>

              <div className="form-field">
                <label className="field-label" htmlFor="sd-factor">Dilution factor per step</label>
                <select
                  id="sd-factor"
                  className="select-input"
                  value={dilutionF}
                  onChange={(e) => setDilutionF(e.target.value)}
                >
                  {FACTOR_OPTS.map((f) => (
                    <option key={f} value={f}>{f}</option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-grid-2">
              {dilutionF === 'Custom' && (
                <div className="form-field">
                  <label className="field-label" htmlFor="sd-custom">
                    Enter custom factor (e.g. 2.5 for 1:2.5)
                  </label>
                  <input
                    id="sd-custom"
                    type="number"
                    min="1.01"
                    step="0.1"
                    className="text-input"
                    value={customFactor}
                    onChange={(e) =>
                      setCustomFactor(Math.max(1.01, Number(e.target.value) || 1.01))
                    }
                  />
                </div>
              )}

              <div className="form-field">
                <label className="field-label" htmlFor="sd-vol">Volume per tube (mL)</label>
                <input
                  id="sd-vol"
                  type="number"
                  min="0.01"
                  step="0.1"
                  className="text-input"
                  value={volPerStep}
                  onChange={(e) =>
                    setVolPerStep(Math.max(0.01, Number(e.target.value) || 0.01))
                  }
                />
              </div>
            </div>
          </div>

          <div className="card">
            <div className="card-header-row">
              <h3 className="card-title">Serial Dilution Table</h3>
              <button type="button" className="btn btn-secondary" onClick={handleDownloadSerial}>
                ⬇️ Download serial dilution table as CSV
              </button>
            </div>
            <DataTable columns={serialCols} rows={serialRows} maxHeight={380} />
          </div>

          <div className="card">
            <h3 className="card-title">Concentration Profile</h3>
            <SerialDilutionChart rows={serialRows} unit={stockUnit} />
            <p className="caption-muted">Y-axis is log scale.</p>
          </div>
        </div>
      )}
    </div>
  );
}
