import React, { useState, useMemo } from 'react';
import { BUFFER_SYSTEMS } from '../data/chemistryData';
import {
  calculateBufferRecipe,
  generatePhCurve,
  formatBufferRecipeTxt,
} from '../utils/calculations';
import { downloadTextFile } from '../utils/csv';
import { AlertBanner, MetricCard } from '../components/Common';
import { BufferPhCurveChart } from '../components/charts/CurveCharts';

const SYSTEM_NAMES = Object.keys(BUFFER_SYSTEMS);

export function BufferPage() {
  const [bufChoice, setBufChoice] = useState(SYSTEM_NAMES[0]);
  const buf = BUFFER_SYSTEMS[bufChoice];
  const [phMin, phMax] = buf.range;

  const [targetPh, setTargetPh] = useState(Number(((phMin + phMax) / 2).toFixed(1)));
  const [totalConc, setTotalConc] = useState(100.0);
  const [finalVol, setFinalVol] = useState(100.0);

  const handleSystemChange = (name) => {
    setBufChoice(name);
    const [minR, maxR] = BUFFER_SYSTEMS[name].range;
    setTargetPh(Number(((minR + maxR) / 2).toFixed(1)));
  };

  const recipe = useMemo(
    () =>
      calculateBufferRecipe({
        buffer: buf,
        targetPh,
        totalConcMm: totalConc,
        finalVolMl: finalVol,
      }),
    [buf, targetPh, totalConc, finalVol]
  );

  const phCurve = useMemo(() => generatePhCurve(buf.pKa), [buf.pKa]);

  const handleDownload = () => {
    const txt = formatBufferRecipeTxt({
      bufChoice,
      buf,
      targetPh,
      totalConc,
      finalVol,
      recipe,
    });
    downloadTextFile(txt, 'biospec_buffer_recipe.txt', 'text/plain;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🧫 Buffer Calculator</h1>
        <p className="page-subtitle">
          Henderson–Hasselbalch buffer design. Calculate acid/base ratios for any target pH.
        </p>
      </div>

      <div className="card page-stack">
        <div className="form-field">
          <label className="field-label" htmlFor="buf-sys">Select buffer system</label>
          <select
            id="buf-sys"
            className="select-input"
            value={bufChoice}
            onChange={(e) => handleSystemChange(e.target.value)}
          >
            {SYSTEM_NAMES.map((name) => (
              <option key={name} value={name}>{name}</option>
            ))}
          </select>
        </div>

        <div className="form-grid-3">
          <div className="form-field">
            <label className="field-label" htmlFor="buf-ph">
              Target pH: <strong>{targetPh.toFixed(1)}</strong> ({phMin} – {phMax})
            </label>
            <input
              id="buf-ph"
              type="range"
              min={phMin}
              max={phMax}
              step={0.1}
              value={targetPh}
              onChange={(e) => setTargetPh(Number(e.target.value))}
            />
          </div>

          <div className="form-field">
            <label className="field-label" htmlFor="buf-conc">Total buffer concentration (mM)</label>
            <input
              id="buf-conc"
              type="number"
              min="1"
              max="2000"
              step="10"
              className="text-input"
              value={totalConc}
              onChange={(e) =>
                setTotalConc(Math.min(2000, Math.max(1, Number(e.target.value) || 1)))
              }
            />
          </div>

          <div className="form-field">
            <label className="field-label" htmlFor="buf-vol">Final volume (mL)</label>
            <input
              id="buf-vol"
              type="number"
              min="1"
              max="5000"
              step="10"
              className="text-input"
              value={finalVol}
              onChange={(e) =>
                setFinalVol(Math.min(5000, Math.max(1, Number(e.target.value) || 1)))
              }
            />
          </div>
        </div>
      </div>

      <div className="metrics-grid metrics-grid--4">
        <MetricCard label="Target pH" value={targetPh.toFixed(1)} />
        <MetricCard label="pKa of system" value={buf.pKa.toFixed(2)} />
        <MetricCard label="[Base] / [Acid]" value={recipe.ratio.toFixed(3)} />
        <MetricCard
          label="Buffer capacity"
          value={recipe.goodCapacity ? 'Good' : '⚠️ Poor'}
        />
      </div>

      <div className="form-grid-2">
        <div className="component-card component-card--acid">
          <div className="component-eyebrow">ACID COMPONENT</div>
          <div className="component-name">{buf.acid}</div>
          <div className="component-mass">{(recipe.massAcidG * 1000).toFixed(2)} mg</div>
          <div className="component-meta">
            {(recipe.molAcid * 1000).toFixed(4)} mmol · {(recipe.fAcid * 100).toFixed(1)}% of total
          </div>
        </div>

        <div className="component-card component-card--base">
          <div className="component-eyebrow">BASE COMPONENT</div>
          <div className="component-name">{buf.base}</div>
          <div className="component-mass">{(recipe.massBaseG * 1000).toFixed(2)} mg</div>
          <div className="component-meta">
            {(recipe.molBase * 1000).toFixed(4)} mmol · {(recipe.fBase * 100).toFixed(1)}% of total
          </div>
        </div>
      </div>

      {recipe.withinPka ? (
        <AlertBanner type="success">
          ✅ pH {targetPh.toFixed(1)} is within ±1 unit of pKa {buf.pKa}. This buffer has good
          capacity in this range.
        </AlertBanner>
      ) : (
        <AlertBanner type="warning">
          ⚠️ Target pH ({targetPh.toFixed(1)}) is more than 1 unit from pKa ({buf.pKa}). Buffer
          capacity will be low. Consider choosing a different buffer system.
        </AlertBanner>
      )}

      <div className="card">
        <h3 className="card-title">Preparation Protocol</h3>
        <ol className="protocol-steps">
          <li>
            Weigh <strong>{(recipe.massAcidG * 1000).toFixed(2)} mg</strong> of {buf.acid} and{' '}
            <strong>{(recipe.massBaseG * 1000).toFixed(2)} mg</strong> of {buf.base}.
          </li>
          <li>
            Dissolve both in approximately <strong>{(finalVol * 0.8).toFixed(0)} mL</strong> of
            ultrapure water.
          </li>
          <li>Mix thoroughly and check pH with a calibrated pH meter.</li>
          <li>
            Adjust to pH <strong>{targetPh.toFixed(1)}</strong> by adding small amounts of acid or
            base as needed.
          </li>
          <li>
            Bring to final volume of <strong>{finalVol.toFixed(0)} mL</strong> with ultrapure water.
          </li>
          <li>Filter-sterilise if required (0.22 µm) and store appropriately.</li>
        </ol>
      </div>

      <div className="card">
        <h3 className="card-title">pH–Composition Curve</h3>
        <p className="caption-muted">
          How pH changes as the acid/base ratio shifts across the full buffer range.
        </p>
        <BufferPhCurveChart
          points={phCurve}
          targetBasePct={recipe.fBase * 100}
          targetPh={targetPh}
          pKa={buf.pKa}
        />
      </div>

      <div>
        <button type="button" className="btn btn-primary" onClick={handleDownload}>
          ⬇️ Download buffer recipe as TXT
        </button>
      </div>
    </div>
  );
}
