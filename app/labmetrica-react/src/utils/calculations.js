import { REACTION_DB } from '../data/chemistryData';

export function mean(values) {
  const nums = values.filter((v) => typeof v === 'number' && Number.isFinite(v));
  if (nums.length === 0) return NaN;
  return nums.reduce((acc, v) => acc + v, 0) / nums.length;
}

export function formatNumber(val, decimals = 0) {
  if (!Number.isFinite(val)) return '—';
  return val.toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

/**
 * Page 1 — Overview metrics and chart binning.
 */
export function filterOverviewIngredients(ingredients, hazardFilter, search) {
  const q = (search || '').trim().toLowerCase();
  return ingredients.filter((item) => {
    if (hazardFilter && hazardFilter !== 'ALL' && item.hazard !== hazardFilter) {
      return false;
    }
    if (!q) return true;
    return (
      String(item.name || '').toLowerCase().includes(q) ||
      String(item.formula || '').toLowerCase().includes(q) ||
      String(item.cas || '').toLowerCase().includes(q)
    );
  });
}

export function computeOverviewMetrics(filtered) {
  const total = filtered.length;
  const avgMw = mean(filtered.map((r) => r.mw));
  const avgPh = mean(filtered.map((r) => r.ph));
  const dangerCount = filtered.filter((r) => r.hazard === 'DANGER').length;
  const dangerRatio = total > 0 ? (dangerCount / total) * 100 : NaN;
  return { total, avgMw, avgPh, dangerRatio };
}

export function computeHazardCounts(rows) {
  const counts = new Map();
  for (const r of rows) {
    counts.set(r.hazard, (counts.get(r.hazard) || 0) + 1);
  }
  return [...counts.entries()]
    .map(([hazard, count]) => ({ hazard, count }))
    .sort((a, b) => b.count - a.count);
}

/**
 * Replicates pd.cut(temp["mw"], bins=[0, 100, 250, 500, 1000, inf], labels=...)
 * Note: pd.cut uses (left, right] intervals by default.
 */
export function computeMwBins(rows) {
  const bins = [
    { label: '<100', min: 0, max: 100, count: 0 },
    { label: '100-250', min: 100, max: 250, count: 0 },
    { label: '250-500', min: 250, max: 500, count: 0 },
    { label: '500-1k', min: 500, max: 1000, count: 0 },
    { label: '1k+', min: 1000, max: Infinity, count: 0 },
  ];
  for (const r of rows) {
    const mw = r.mw;
    if (!Number.isFinite(mw)) continue;
    for (const b of bins) {
      if (mw > b.min && mw <= b.max) {
        b.count += 1;
        break;
      }
    }
  }
  return bins;
}

/**
 * Computes histogram bins for pH (nbins = 7).
 */
export function computePhHistogram(rows, nbins = 7) {
  const vals = rows.map((r) => r.ph).filter((v) => typeof v === 'number' && Number.isFinite(v));
  if (vals.length === 0) return [];
  const minVal = Math.min(...vals);
  const maxVal = Math.max(...vals);
  if (minVal === maxVal) {
    return [{ label: `${minVal.toFixed(1)}`, start: minVal, end: maxVal, count: vals.length }];
  }
  const start = Math.floor(minVal);
  const end = Math.ceil(maxVal);
  const step = (end - start) / nbins;
  const bins = Array.from({ length: nbins }, (_, idx) => {
    const bStart = start + idx * step;
    const bEnd = start + (idx + 1) * step;
    return {
      label: `${bStart.toFixed(1)}–${bEnd.toFixed(1)}`,
      start: bStart,
      end: bEnd,
      count: 0,
    };
  });
  for (const v of vals) {
    let idx = Math.floor((v - start) / step);
    if (idx >= nbins) idx = nbins - 1;
    if (idx < 0) idx = 0;
    bins[idx].count += 1;
  }
  return bins;
}

/**
 * Page 3 — Formulation Builder summary.
 */
export function computeFormulationSummary(items) {
  const total = items.length;
  const avgPh = mean(items.map((r) => r.ph));
  const avgMw = mean(items.map((r) => r.mw));
  const dangerCount = items.filter((r) => r.hazard === 'DANGER').length;
  let riskLevel = 'LOW';
  if (dangerCount > 2) riskLevel = 'HIGH';
  else if (dangerCount > 0) riskLevel = 'MEDIUM';
  return { total, avgPh, avgMw, dangerCount, riskLevel };
}

/**
 * Page 4 — Safety Report TXT formatter (exact format from app.py).
 */
export function formatSafetyReportTxt(rows) {
  const dangerCount = rows.filter((r) => r.hazard === 'DANGER').length;
  const warningCount = rows.filter((r) => r.hazard === 'WARNING').length;
  const safeCount = rows.filter((r) => r.hazard === 'SAFE').length;
  const avgPurity = mean(rows.map((r) => r.purity));
  const avgMw = mean(rows.map((r) => r.mw));

  const lines = [
    'BIOSPEC ANALYSER — SAFETY REPORT',
    '='.repeat(40),
    `Total ingredients : ${rows.length}`,
    `Danger entries    : ${dangerCount}`,
    `Warning entries   : ${warningCount}`,
    `Safe entries      : ${safeCount}`,
    `Average purity    : ${Number.isFinite(avgPurity) ? avgPurity.toFixed(1) : 'nan'}%`,
    `Average mol. wt   : ${Number.isFinite(avgMw) ? Math.round(avgMw).toLocaleString('en-US') : 'nan'} g/mol`,
    '='.repeat(40),
    '',
    'INGREDIENT LIST',
    '',
  ];

  for (const r of rows) {
    lines.push(
      `${r.name} | ${r.formula} | MW: ${r.mw} | pH: ${r.ph} | Hazard: ${r.hazard} | CAS: ${r.cas}`
    );
  }
  return lines.join('\n');
}

/**
 * Page 7 — Risk Heatmap score computation (exact algorithm from app.py lines 760-777).
 */
export function computeRiskScores(row) {
  const toxMap = {
    DANGER: 95,
    WARNING: 55,
    SAFE: 10,
    INFO: 30,
    UNKNOWN: 50,
  };
  const tox = toxMap[row.hazard] ?? 50;
  const phRisk = Math.min(Math.abs(row.ph - 7.0) * 14, 100);
  const purityRisk = Math.max(0, 100 - row.purity);
  const mw = row.mw;
  let mwRisk = 90;
  if (mw < 100) mwRisk = 20;
  else if (mw < 500) mwRisk = 40;
  else if (mw < 1000) mwRisk = 60;
  else if (mw < 10000) mwRisk = 75;

  const overall = Number(
    (tox * 0.5 + phRisk * 0.2 + purityRisk * 0.1 + mwRisk * 0.2).toFixed(1)
  );

  return {
    name: row.name,
    hazard: row.hazard,
    Toxicity: tox,
    'pH Risk': Number(phRisk.toFixed(1)),
    'Purity Risk': Number(purityRisk.toFixed(1)),
    'MW Complexity': mwRisk,
    'Overall Risk': overall,
  };
}

export function getRiskInterpretation(overall) {
  if (overall >= 75) return '🔴 High risk ingredient — strict handling protocols required';
  if (overall >= 50) return '🟡 Moderate risk — standard precautions and PPE required';
  if (overall >= 25) return '🟠 Low-moderate risk — general lab safety sufficient';
  return '🟢 Low risk — safe under normal laboratory conditions';
}

/**
 * Page 8 — Reaction Predictor.
 */
export function getCombinedHazard(selectedRows) {
  const hazardOrder = { DANGER: 4, WARNING: 3, INFO: 2, UNKNOWN: 1, SAFE: 0 };
  const inverseOrder = { 4: 'DANGER', 3: 'WARNING', 2: 'INFO', 1: 'UNKNOWN', 0: 'SAFE' };
  let worst = 0;
  for (const r of selectedRows) {
    const val = hazardOrder[r.hazard] ?? 0;
    if (val > worst) worst = val;
  }
  return inverseOrder[worst] || 'SAFE';
}

function toTitleCase(str) {
  return str.replace(/\b\w/g, (c) => c.toUpperCase());
}

export function predictReactions(selectedNames) {
  const lower = selectedNames.map((s) => s.toLowerCase());
  const known = [];
  const unknown = [];

  for (let i = 0; i < lower.length; i += 1) {
    for (let j = i + 1; j < lower.length; j += 1) {
      const pair = [lower[i], lower[j]];
      const canonicalKey = [...pair].sort().join('||');
      const rxn = REACTION_DB[canonicalKey];
      const labelA = toTitleCase(pair[0]);
      const labelB = toTitleCase(pair[1]);
      if (rxn) {
        known.push({ pair: [labelA, labelB], ...rxn });
      } else {
        unknown.push([labelA, labelB]);
      }
    }
  }
  return { known, unknown };
}

/**
 * Page 9 — Lab Workflow Assistant.
 */
export function sortHandlingOrder(selectedRows) {
  const rank = { SAFE: 0, INFO: 1, UNKNOWN: 2, WARNING: 3, DANGER: 4 };
  return [...selectedRows].sort(
    (a, b) => (rank[a.hazard] ?? 2) - (rank[b.hazard] ?? 2)
  );
}

export function computeRequiredEquipment(selectedRows) {
  const eq = new Set([
    'Measuring cylinder',
    'Analytical balance',
    'Lab coat',
    'Nitrile gloves',
    'Safety goggles',
  ]);

  const organicSolvents = new Set([
    'chloroform',
    'phenol',
    'formaldehyde',
    'toluene',
    'pyridine',
    'dimethylformamide',
  ]);
  const flammables = new Set([
    'ethanol',
    'methanol',
    'acetone',
    'isopropanol',
    'acetonitrile',
  ]);
  const acids = new Set([
    'hydrochloric acid',
    'sulfuric acid',
    'phosphoric acid',
    'acetic acid',
    'trichloroacetic acid',
  ]);
  const bases = new Set([
    'sodium hydroxide',
    'potassium hydroxide',
    'sodium carbonate',
  ]);

  for (const row of selectedRows) {
    const name = String(row.name || '').toLowerCase();
    const { hazard, ph, mw } = row;
    if (hazard === 'DANGER') {
      ['Fume hood', 'Face shield', 'Chemical splash goggles', 'Acid/base resistant gloves'].forEach(
        (x) => eq.add(x)
      );
    }
    if (ph < 3 || ph > 11) {
      ['pH meter', 'Acid/base resistant containers', 'Neutralising agent on standby'].forEach((x) =>
        eq.add(x)
      );
    }
    if (mw > 10000) {
      ['Centrifuge', 'Micropipettes', 'Eppendorf tubes'].forEach((x) => eq.add(x));
    }
    if (organicSolvents.has(name)) {
      ['Fume hood', 'Organic solvent waste container'].forEach((x) => eq.add(x));
    }
    if (flammables.has(name)) {
      ['No open flames warning sign', 'Flammables storage cabinet'].forEach((x) => eq.add(x));
    }
    if (acids.has(name)) {
      ['Acid cabinet', 'Neutralising agent (NaHCO₃)', 'Acid-resistant bench mat'].forEach((x) =>
        eq.add(x)
      );
    }
    if (bases.has(name)) {
      ['Base-resistant gloves', 'pH meter', 'Neutralising acid on standby'].forEach((x) =>
        eq.add(x)
      );
    }
  }
  return [...eq].sort();
}

export function computeDisposalGroups(selectedRows) {
  const disposal = {
    'Organic / halogenated waste': [],
    'Heavy metal waste': [],
    'Biological waste': [],
    'Aqueous hazardous waste': [],
    'General / non-hazardous': [],
  };

  const organicSet = new Set([
    'chloroform',
    'toluene',
    'phenol',
    'methanol',
    'acetone',
    'ethanol',
    'isopropanol',
    'dimethylformamide',
    'acetonitrile',
    'pyridine',
    'formaldehyde',
    'trichloroacetic acid',
  ]);
  const metalSet = new Set([
    'mercury chloride',
    'copper sulfate',
    'silver nitrate',
    'zinc chloride',
    'zinc sulfate',
    'ferric chloride',
  ]);
  const bioSet = new Set([
    'bovine serum albumin',
    'proteinase k',
    'agarose',
    'agar',
    'streptomycin',
    'ampicillin',
    'kanamycin',
    'tetracycline',
  ]);

  for (const row of selectedRows) {
    const name = String(row.name || '').toLowerCase();
    if (organicSet.has(name)) disposal['Organic / halogenated waste'].push(row.name);
    else if (metalSet.has(name)) disposal['Heavy metal waste'].push(row.name);
    else if (bioSet.has(name)) disposal['Biological waste'].push(row.name);
    else if (row.hazard === 'SAFE' || row.hazard === 'INFO') {
      disposal['General / non-hazardous'].push(row.name);
    } else {
      disposal['Aqueous hazardous waste'].push(row.name);
    }
  }
  return disposal;
}

export function formatWorkflowReportTxt(sortedRows, equipment, disposal) {
  const lines = [
    'BIOSPEC ANALYSER — LAB WORKFLOW REPORT',
    '='.repeat(45),
    '',
    'SAFE HANDLING ORDER:',
  ];
  sortedRows.forEach((row, idx) => {
    lines.push(`  #${idx + 1} ${row.name} (${row.hazard}) — pH ${row.ph} · MW ${row.mw} g/mol`);
  });
  lines.push('', 'EQUIPMENT NEEDED:');
  equipment.forEach((item) => lines.push(`  - ${item}`));
  lines.push('', 'DISPOSAL:');
  Object.entries(disposal).forEach(([group, items]) => {
    if (items.length > 0) lines.push(`  ${group}: ${items.join(', ')}`);
  });
  return lines.join('\n');
}

/**
 * Page 10 — Stock Manager helpers.
 */
export function getStockStatus(item) {
  const ratio = item.threshold > 0 ? item.stock / item.threshold : 999;
  if (ratio <= 0.5) return 'CRITICAL';
  if (ratio <= 1.0) return 'LOW';
  if (ratio <= 2.0) return 'MONITOR';
  return 'OK';
}

export function getStockStatusDisplay(item) {
  const status = getStockStatus(item);
  const icons = {
    CRITICAL: '🔴 CRITICAL',
    LOW: '🟡 LOW',
    MONITOR: '🟠 MONITOR',
    OK: '🟢 OK',
  };
  return icons[status];
}

export function computeStockPercent(item) {
  if (item.threshold <= 0) return 100;
  const raw = (item.stock / (item.threshold * 5)) * 100;
  const clipped = Math.min(100, Math.max(0, raw));
  return Number(clipped.toFixed(1));
}

export function computeStockKpis(stock) {
  const total = stock.length;
  const lowItems = stock.filter((s) => s.stock <= s.threshold);
  const criticalItems = stock.filter((s) => s.stock <= s.threshold * 0.5);
  return {
    total,
    ok: total - lowItems.length,
    low: lowItems.length,
    critical: criticalItems.length,
    lowNames: lowItems.map((s) => s.name),
    criticalNames: criticalItems.map((s) => s.name),
  };
}

export function formatStockReportTxt(stock, usageLog) {
  const now = new Date();
  const ts = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, '0')}-${String(
    now.getDate()
  ).padStart(2, '0')} ${String(now.getHours()).padStart(2, '0')}:${String(
    now.getMinutes()
  ).padStart(2, '0')}`;
  const enriched = stock.map((r) => ({ ...r, status: getStockStatus(r) }));
  const lowOrCrit = enriched.filter((r) => r.status === 'LOW' || r.status === 'CRITICAL').length;

  const lines = [
    'BIOSPEC ANALYSER — STOCK MANAGER REPORT',
    '='.repeat(45),
    `Generated : ${ts}`,
    `Total reagents : ${enriched.length}`,
    `Low / critical : ${lowOrCrit}`,
    '',
    'INVENTORY:',
    '',
  ];

  for (const r of enriched) {
    lines.push(
      `  ${String(r.name).padEnd(30, ' ')}  ${r.stock.toFixed(2).padStart(10, ' ')} ${String(
        r.unit
      ).padEnd(6, ' ')}  Threshold: ${r.threshold.toFixed(2)}  Location: ${
        r.location
      }  Lot: ${r.lot}  Exp: ${r.expiry}  Status: ${r.status}`
    );
  }

  if (usageLog && usageLog.length > 0) {
    lines.push('', 'USAGE LOG:', '');
    for (const entry of usageLog) {
      lines.push(
        `  [${entry.timestamp}]  ${String(entry.name).padEnd(25, ' ')}  -${entry.amount} ${
          entry.unit
        }  by ${entry.user}  — ${entry.note}`
      );
    }
  }
  return lines.join('\n');
}

/**
 * Page 11 — Solubility Calculator (exact formulas from app.py lines 2720-2793).
 */
export function calculateSolubility({
  mw,
  purity,
  concVal,
  concUnit,
  volVal,
  volUnit,
  solubilityLimit = null,
}) {
  const concToMolar = {
    'M (mol/L)': 1.0,
    mM: 1e-3,
    µM: 1e-6,
    nM: 1e-9,
  };
  const volToL = { mL: 1e-3, L: 1.0, µL: 1e-6 };

  const volL = volVal * volToL[volUnit];
  const volMl = volUnit === 'mL' ? volVal : volVal * volToL[volUnit] * 1000;
  const purityF = purity / 100.0;
  const isMassBased = concUnit === 'mg/mL' || concUnit === 'µg/mL' || concUnit === '%w/v';

  let massG = 0;
  let moles = 0;
  let molarConc = 0;

  if (isMassBased) {
    if (concUnit === 'mg/mL') massG = (concVal * volMl) / 1000;
    else if (concUnit === 'µg/mL') massG = (concVal * volMl) / 1e6;
    else massG = (concVal * volMl) / 100;

    moles = massG / mw;
    molarConc = volL > 0 ? moles / volL : 0;
  } else {
    const concM = concVal * concToMolar[concUnit];
    moles = concM * volL;
    massG = moles * mw;
    molarConc = concM;
  }

  const massCorrectedG = massG / purityF;

  let solubilityStatus = 'unknown';
  let maxMassG = null;
  if (solubilityLimit !== null && solubilityLimit !== undefined) {
    maxMassG = (solubilityLimit * volMl) / 100;
    if (solubilityLimit >= 999) solubilityStatus = 'miscible';
    else if (massCorrectedG <= maxMassG) solubilityStatus = 'passed';
    else solubilityStatus = 'exceeded';
  }

  return {
    isMassBased,
    volL,
    volMl,
    massG,
    massCorrectedG,
    moles,
    molarConc,
    solubilityLimit,
    maxMassG,
    solubilityStatus,
  };
}

/**
 * Page 12 — Dilution Calculator.
 */
export function concToBase(val, unit) {
  const m = {
    M: 1e6,
    mM: 1e3,
    µM: 1.0,
    nM: 1e-3,
    'mg/mL': 1e3,
    'µg/mL': 1.0,
    'ng/mL': 1e-3,
    '%': 1e4,
  };
  return val * (m[unit] ?? 1.0);
}

export function solveSimpleDilution({ c1Val, c1Unit, v1Val, v1Unit, c2Val, c2Unit, v2Val, v2Unit }) {
  const scale = { mL: 1.0, µL: 1e-3, L: 1000.0 };
  const v1Ml = v1Val * scale[v1Unit];
  const v2Ml = v2Val * scale[v2Unit];
  const c1B = concToBase(c1Val, c1Unit);
  const c2B = concToBase(c2Val, c2Unit);

  if (v1Val === 0 && c1B > 0 && v2Ml > 0) {
    if (c2B > c1B) {
      return { mode: 'error', message: '🔴 Target concentration is higher than stock — cannot dilute to a higher concentration.' };
    }
    const v1SolvedMl = (c2B * v2Ml) / c1B;
    const diluentMl = Math.max(v2Ml - v1SolvedMl, 0);
    const dilutionFactor = v1SolvedMl > 0 ? v2Ml / v1SolvedMl : null;
    return {
      mode: 'solved',
      v1SolvedMl,
      diluentMl,
      dilutionFactor,
    };
  }

  if (v1Ml > 0 && c1B > 0 && v2Ml > 0 && c2B > 0) {
    const calculatedC2 = (c1B * v1Ml) / v2Ml;
    const diluentMl = Math.max(v2Ml - v1Ml, 0);
    const dilutionFactor = v1Ml > 0 ? v2Ml / v1Ml : null;
    return {
      mode: 'verify',
      calculatedC2,
      diluentMl,
      dilutionFactor,
    };
  }

  return {
    mode: 'prompt',
    message: 'Fill in C₁, C₂, and V₂. Set V₁ = 0 to calculate how much stock to take.',
  };
}

export function generateSerialDilution({ stockConc, stockUnit, nSteps, dilutionFactor, volPerStep }) {
  const rows = [];
  for (let i = 0; i < nSteps; i += 1) {
    const factorPow = dilutionFactor ** i;
    const conc = stockConc / factorPow;
    const vStock = volPerStep / dilutionFactor;
    const vDiluent = volPerStep - vStock;
    const isIntPow = Math.abs(factorPow - Math.round(factorPow)) < 1e-9;

    rows.push({
      step: i > 0 ? `Tube ${i + 1}` : 'Stock',
      conc,
      concLabel: `${Number(conc.toPrecision(6))} ${stockUnit}`,
      dilutionLabel: isIntPow ? `1:${Math.round(factorPow)}` : `1:${factorPow.toFixed(2)}`,
      fromPrevious: i > 0 ? vStock.toFixed(3) : '—',
      diluent: i > 0 ? vDiluent.toFixed(3) : '—',
      finalVol: volPerStep.toFixed(2),
    });
  }
  return rows;
}

/**
 * Page 13 — Buffer Calculator (Henderson–Hasselbalch).
 */
export function calculateBufferRecipe({ buffer, targetPh, totalConcMm, finalVolMl }) {
  const { pKa, mw_acid: mwAcid, mw_base: mwBase } = buffer;
  const ratio = 10 ** (targetPh - pKa);
  const fBase = ratio / (1 + ratio);
  const fAcid = 1.0 - fBase;

  const concM = totalConcMm / 1000.0;
  const volL = finalVolMl / 1000.0;
  const totalMol = concM * volL;

  const molAcid = fAcid * totalMol;
  const molBase = fBase * totalMol;

  const massAcidG = molAcid * mwAcid;
  const massBaseG = molBase * mwBase;
  const goodCapacity = ratio > 0.1 && ratio < 10;
  const withinPka = targetPh >= pKa - 1 && targetPh <= pKa + 1;

  return {
    ratio,
    fBase,
    fAcid,
    molAcid,
    molBase,
    massAcidG,
    massBaseG,
    goodCapacity,
    withinPka,
  };
}

export function generatePhCurve(pKa) {
  const points = [];
  for (let i = 1; i < 100; i += 1) {
    const frac = i / 100;
    const ph = pKa + Math.log10(frac / (1 - frac));
    points.push({ basePercent: i, ph });
  }
  return points;
}

export function formatBufferRecipeTxt({ bufChoice, buf, targetPh, totalConc, finalVol, recipe }) {
  return (
    `BIOSPEC ANALYSER — BUFFER CALCULATOR REPORT\n` +
    `${'='.repeat(45)}\n` +
    `Buffer system : ${bufChoice}\n` +
    `Target pH     : ${targetPh.toFixed(1)}\n` +
    `pKa           : ${buf.pKa}\n` +
    `Total conc.   : ${totalConc} mM\n` +
    `Final volume  : ${finalVol} mL\n\n` +
    `RECIPE:\n` +
    `  ${buf.acid.padEnd(45, ' ')}  ${(recipe.massAcidG * 1000).toFixed(2)} mg  (${(
      recipe.molAcid * 1000
    ).toFixed(4)} mmol)\n` +
    `  ${buf.base.padEnd(45, ' ')}  ${(recipe.massBaseG * 1000).toFixed(2)} mg  (${(
      recipe.molBase * 1000
    ).toFixed(4)} mmol)\n\n` +
    `PREPARATION:\n` +
    `  Dissolve both components in ~${(finalVol * 0.8).toFixed(0)} mL water,\n` +
    `  adjust pH to ${targetPh.toFixed(1)} with pH meter, bring to ${finalVol.toFixed(0)} mL.\n`
  );
}
