import React, { useState, useMemo } from 'react';
import { SOLUBILITY_REF } from '../data/chemistryData';
import { calculateSolubility } from '../utils/calculations';
import { AlertBanner, MetricCard } from '../components/Common';

const CONC_UNITS = ['M (mol/L)', 'mM', 'µM', 'nM', 'mg/mL', 'µg/mL', '%w/v'];
const VOL_UNITS = ['mL', 'L', 'µL'];

export function SolubilityPage({ ingredients }) {
  const [useDb, setUseDb] = useState(true);
  const [ingChoice, setIngChoice] = useState(ingredients[0]?.name || '');
  const [mwInput, setMwInput] = useState(Number(ingredients[0]?.mw) || 180.16);
  const [purityInput, setPurityInput] = useState(Number(ingredients[0]?.purity) || 100.0);
  const [concVal, setConcVal] = useState(1.0);
  const [concUnit, setConcUnit] = useState('M (mol/L)');
  const [volVal, setVolVal] = useState(100.0);
  const [volUnit, setVolUnit] = useState('mL');

  const handleToggleDb = (checked) => {
    setUseDb(checked);
    if (checked) {
      const row = ingredients.find((r) => r.name === ingChoice) || ingredients[0];
      if (row) {
        setIngChoice(row.name);
        setMwInput(Number(row.mw));
        setPurityInput(Number(row.purity));
      }
    } else {
      setMwInput(180.16);
      setPurityInput(100.0);
    }
  };

  const handleSelectIng = (name) => {
    setIngChoice(name);
    const row = ingredients.find((r) => r.name === name);
    if (row) {
      setMwInput(Number(row.mw));
      setPurityInput(Number(row.purity));
    }
  };

  const lookName = useDb ? (ingChoice || '').toLowerCase() : '';
  const solLimit = SOLUBILITY_REF[lookName] ?? null;

  const result = useMemo(
    () =>
      calculateSolubility({
        mw: mwInput,
        purity: purityInput,
        concVal,
        concUnit,
        volVal,
        volUnit,
        solubilityLimit: solLimit,
      }),
    [mwInput, purityInput, concVal, concUnit, volVal, volUnit, solLimit]
  );

  const label = useDb && ingChoice ? ingChoice : 'compound';

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>⚗️ Solubility Calculator</h1>
        <p className="page-subtitle">
          Calculate how much solute to weigh out for a target solution. Purity-corrected.
        </p>
      </div>

      <div className="form-grid-2-lg">
        <div className="card page-stack">
          <h3 className="card-title">Inputs</h3>

          <label className="toggle-row">
            <input
              type="checkbox"
              checked={useDb}
              onChange={(e) => handleToggleDb(e.target.checked)}
            />
            <span>Pick from ingredient library</span>
          </label>

          {useDb && (
            <div className="form-field">
              <label className="field-label" htmlFor="sol-ing">Select ingredient</label>
              <select
                id="sol-ing"
                className="select-input"
                value={ingChoice}
                onChange={(e) => handleSelectIng(e.target.value)}
              >
                {ingredients.map((r) => (
                  <option key={r.name} value={r.name}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
          )}

          <div className="form-grid-2">
            <div className="form-field">
              <label className="field-label" htmlFor="sol-mw">Molecular weight (g/mol)</label>
              <input
                id="sol-mw"
                type="number"
                min="1"
                step="0.01"
                className="text-input"
                value={mwInput}
                onChange={(e) => setMwInput(Math.max(1, Number(e.target.value) || 1))}
              />
            </div>

            <div className="form-field">
              <label className="field-label" htmlFor="sol-purity">Purity (%)</label>
              <input
                id="sol-purity"
                type="number"
                min="1"
                max="100"
                step="0.1"
                className="text-input"
                value={purityInput}
                onChange={(e) =>
                  setPurityInput(Math.min(100, Math.max(1, Number(e.target.value) || 1)))
                }
              />
            </div>
          </div>

          <div className="divider" />

          <div className="form-grid-2">
            <div className="form-field">
              <label className="field-label" htmlFor="sol-conc">Target concentration</label>
              <input
                id="sol-conc"
                type="number"
                min="0.0001"
                step="0.1"
                className="text-input"
                value={concVal}
                onChange={(e) => setConcVal(Math.max(0.0001, Number(e.target.value) || 0.0001))}
              />
            </div>
            <div className="form-field">
              <label className="field-label" htmlFor="sol-cunit">Unit</label>
              <select
                id="sol-cunit"
                className="select-input"
                value={concUnit}
                onChange={(e) => setConcUnit(e.target.value)}
              >
                {CONC_UNITS.map((u) => (
                  <option key={u} value={u}>{u}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="form-grid-2">
            <div className="form-field">
              <label className="field-label" htmlFor="sol-vol">Final volume</label>
              <input
                id="sol-vol"
                type="number"
                min="0.001"
                step="1"
                className="text-input"
                value={volVal}
                onChange={(e) => setVolVal(Math.max(0.001, Number(e.target.value) || 0.001))}
              />
            </div>
            <div className="form-field">
              <label className="field-label" htmlFor="sol-vunit">Unit</label>
              <select
                id="sol-vunit"
                className="select-input"
                value={volUnit}
                onChange={(e) => setVolUnit(e.target.value)}
              >
                {VOL_UNITS.map((u) => (
                  <option key={u} value={u}>{u}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div className="card page-stack">
          <h3 className="card-title">Result</h3>

          {result.isMassBased ? (
            <div className="metrics-stack">
              <MetricCard
                label="Mass to weigh (pure)"
                value={`${(result.massG * 1000).toFixed(4)} mg (${result.massG.toFixed(6)} g)`}
              />
              <MetricCard
                label="Mass to weigh (purity-corrected)"
                value={`${(result.massCorrectedG * 1000).toFixed(4)} mg (${result.massCorrectedG.toFixed(
                  6
                )} g)`}
              />
              <MetricCard
                label="Equivalent molar conc."
                value={`${(result.molarConc * 1000).toFixed(4)} mM`}
              />
            </div>
          ) : (
            <div className="metrics-stack">
              <MetricCard
                label="Moles required"
                value={`${result.moles.toFixed(6)} mol (${(result.moles * 1000).toFixed(4)} mmol)`}
              />
              <MetricCard
                label="Mass to weigh (pure)"
                value={`${(result.massG * 1000).toFixed(4)} mg (${result.massG.toFixed(6)} g)`}
              />
              <MetricCard
                label="Mass to weigh (purity-corrected)"
                value={`${(result.massCorrectedG * 1000).toFixed(4)} mg (${result.massCorrectedG.toFixed(
                  6
                )} g)`}
              />
            </div>
          )}

          {result.solubilityStatus === 'miscible' && (
            <AlertBanner type="success">
              ✅ <strong>Solubility:</strong> Miscible with water in all proportions.
            </AlertBanner>
          )}
          {result.solubilityStatus === 'passed' && (
            <AlertBanner type="success">
              ✅ <strong>Solubility check passed.</strong> Max soluble:{' '}
              {(result.maxMassG * 1000).toFixed(1)} mg in {result.volMl.toFixed(0)} mL (ref:{' '}
              {result.solubilityLimit} g / 100 mL).
            </AlertBanner>
          )}
          {result.solubilityStatus === 'exceeded' && (
            <AlertBanner type="error">
              🔴 <strong>Solubility limit exceeded!</strong> Max soluble:{' '}
              {(result.maxMassG * 1000).toFixed(1)} mg in {result.volMl.toFixed(0)} mL (ref:{' '}
              {result.solubilityLimit} g / 100 mL). Consider heating, alternate solvent, or lower
              concentration.
            </AlertBanner>
          )}
          {result.solubilityStatus === 'unknown' && (
            <AlertBanner type="info">
              ℹ️ No solubility reference on file for this compound. Verify independently.
            </AlertBanner>
          )}

          {!result.isMassBased && (
            <div className="prep-note">
              <h4>Preparation note</h4>
              <p>
                Weigh out <strong>{(result.massCorrectedG * 1000).toFixed(2)} mg</strong> of{' '}
                {label} (purity-corrected for {purityInput}%). Dissolve in approximately 80% of
                the final volume ({(volVal * 0.8).toFixed(1)} {volUnit}) of solvent, mix
                thoroughly, then bring to final volume ({volVal} {volUnit}).
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
