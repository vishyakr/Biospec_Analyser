import { describe, it, expect } from 'vitest';
import ingredients from '../src/data/ingredients.json';
import {
  USAGE_MAP,
  REACTION_DB,
  SOLUBILITY_REF,
  BUFFER_SYSTEMS,
  DEFAULT_STOCK,
} from '../src/data/chemistryData';
import {
  filterOverviewIngredients,
  computeOverviewMetrics,
  computeMwBins,
  computePhHistogram,
  computeFormulationSummary,
  computeRiskScores,
  getRiskInterpretation,
  getCombinedHazard,
  predictReactions,
  sortHandlingOrder,
  computeRequiredEquipment,
  computeDisposalGroups,
  getStockStatus,
  computeStockPercent,
  computeStockKpis,
  calculateSolubility,
  solveSimpleDilution,
  generateSerialDilution,
  calculateBufferRecipe,
  generatePhCurve,
  formatSafetyReportTxt,
  formatWorkflowReportTxt,
  formatBufferRecipeTxt,
} from '../src/utils/calculations';
import { parseCsv, toCsv } from '../src/utils/csv';

describe('Reference databases parity', () => {
  it('contains all 96 ingredients, 96 usage descriptions, 254 unique reactions, 40 solubility refs, 9 buffer systems', () => {
    expect(ingredients).toHaveLength(96);
    expect(Object.keys(USAGE_MAP)).toHaveLength(96);
    expect(Object.keys(REACTION_DB)).toHaveLength(254);
    expect(Object.keys(SOLUBILITY_REF)).toHaveLength(40);
    expect(Object.keys(BUFFER_SYSTEMS)).toHaveLength(9);
  });
});

describe('Overview & Formulation calculations', () => {
  it('filters by hazard and search across name, formula, and CAS', () => {
    const danger = filterOverviewIngredients(ingredients, 'DANGER', '');
    expect(danger.every((r) => r.hazard === 'DANGER')).toBe(true);
    expect(danger.length).toBeGreaterThan(0);

    const casSearch = filterOverviewIngredients(ingredients, 'ALL', '64-17-5');
    expect(casSearch.map((r) => r.name)).toEqual(['Ethanol']);
  });

  it('computes overview metrics, MW bins, and pH histogram', () => {
    const metrics = computeOverviewMetrics(ingredients);
    expect(metrics.total).toBe(96);
    expect(metrics.avgPh).toBeGreaterThan(6);
    expect(metrics.avgPh).toBeLessThan(8);
    expect(metrics.dangerRatio).toBeGreaterThan(0);

    const mwBins = computeMwBins(ingredients);
    expect(mwBins.reduce((s, b) => s + b.count, 0)).toBe(96);

    const phBins = computePhHistogram(ingredients, 7);
    expect(phBins).toHaveLength(7);
    expect(phBins.reduce((s, b) => s + b.count, 0)).toBe(96);
  });

  it('computes formulation risk levels correctly', () => {
    const safeForm = computeFormulationSummary([
      { ph: 7, mw: 50, hazard: 'SAFE' },
      { ph: 7, mw: 100, hazard: 'INFO' },
    ]);
    expect(safeForm.riskLevel).toBe('LOW');

    const medForm = computeFormulationSummary([
      { ph: 7, mw: 50, hazard: 'DANGER' },
      { ph: 7, mw: 100, hazard: 'DANGER' },
    ]);
    expect(medForm.riskLevel).toBe('MEDIUM');

    const highForm = computeFormulationSummary([
      { ph: 7, mw: 50, hazard: 'DANGER' },
      { ph: 7, mw: 100, hazard: 'DANGER' },
      { ph: 7, mw: 150, hazard: 'DANGER' },
    ]);
    expect(highForm.riskLevel).toBe('HIGH');
  });
});

describe('Risk Heatmap scoring', () => {
  it('matches exact Python compute_scores formula', () => {
    const hcl = ingredients.find((r) => r.name === 'Hydrochloric Acid');
    const scores = computeRiskScores(hcl);
    // tox=95, phRisk=min(|1-7|*14, 100)=84, purityRisk=100-37=63, mwRisk=20 (<100)
    // overall = round(95*0.5 + 84*0.2 + 63*0.1 + 20*0.2, 1) = 47.5+16.8+6.3+4.0 = 74.6
    expect(scores.Toxicity).toBe(95);
    expect(scores['pH Risk']).toBe(84);
    expect(scores['Purity Risk']).toBe(63);
    expect(scores['MW Complexity']).toBe(20);
    expect(scores['Overall Risk']).toBe(74.6);
    expect(getRiskInterpretation(scores['Overall Risk'])).toContain('Moderate risk');
    expect(getRiskInterpretation(80)).toContain('High risk');
  });
});

describe('Reaction Predictor & Lab Workflow', () => {
  it('predicts known reactions and combined hazard', () => {
    const selected = ingredients.filter((r) =>
      ['Sodium Azide', 'Hydrochloric Acid', 'Ethanol'].includes(r.name)
    );
    expect(getCombinedHazard(selected)).toBe('DANGER');

    const { known, unknown } = predictReactions([
      'Sodium Azide',
      'Hydrochloric Acid',
      'Ethanol',
    ]);
    expect(known.some((r) => r.type.includes('Acid-Azide'))).toBe(true);
    expect(unknown.length).toBeGreaterThan(0);

    const newRxns = predictReactions([
      'Mercury Chloride',
      'Sodium Hydroxide',
      'Acetonitrile',
      'Magnesium Sulfate',
    ]);
    expect(newRxns.known.some((r) => r.type.includes('Mercury(II) Oxide'))).toBe(true);
    expect(newRxns.known.some((r) => r.type.includes('QuEChERS'))).toBe(true);
  });

  it('sorts handling order safest-first and assigns equipment & disposal', () => {
    const selected = ingredients.filter((r) =>
      ['Chloroform', 'Ethanol', 'Mercury Chloride', 'Bovine Serum Albumin'].includes(r.name)
    );
    const sorted = sortHandlingOrder(selected);
    expect(sorted[0].hazard).toBe('SAFE');
    expect(sorted[sorted.length - 1].hazard).toBe('DANGER');

    const equipment = computeRequiredEquipment(selected);
    expect(equipment).toContain('Fume hood');
    expect(equipment).toContain('Centrifuge'); // BSA mw = 66500 > 10000

    const disposal = computeDisposalGroups(selected);
    expect(disposal['Organic / halogenated waste']).toContain('Chloroform');
    expect(disposal['Heavy metal waste']).toContain('Mercury Chloride');
    expect(disposal['Biological waste']).toContain('Bovine Serum Albumin');

    const txt = formatWorkflowReportTxt(sorted, equipment, disposal);
    expect(txt).toContain('BIOSPEC ANALYSER — LAB WORKFLOW REPORT');
  });
});

describe('Stock Manager calculations', () => {
  it('evaluates stock status thresholds and KPIs', () => {
    expect(getStockStatus({ stock: 5, threshold: 10 })).toBe('CRITICAL');
    expect(getStockStatus({ stock: 10, threshold: 10 })).toBe('LOW');
    expect(getStockStatus({ stock: 15, threshold: 10 })).toBe('MONITOR');
    expect(getStockStatus({ stock: 50, threshold: 10 })).toBe('OK');
    expect(computeStockPercent({ stock: 50, threshold: 10 })).toBe(100);

    const kpis = computeStockKpis(DEFAULT_STOCK);
    expect(kpis.total).toBe(6);
    expect(kpis.ok).toBe(6);
    expect(kpis.low).toBe(0);
    expect(kpis.critical).toBe(0);
  });
});

describe('Solubility, Dilution & Buffer Calculators', () => {
  it('calculates molar solubility with purity correction and solubility limits', () => {
    const res = calculateSolubility({
      mw: 58.44,
      purity: 99.9,
      concVal: 1.0,
      concUnit: 'M (mol/L)',
      volVal: 100.0,
      volUnit: 'mL',
      solubilityLimit: 35.7,
    });
    expect(res.moles).toBeCloseTo(0.1, 6);
    expect(res.massG).toBeCloseTo(5.844, 4);
    expect(res.massCorrectedG).toBeCloseTo(5.844 / 0.999, 5);
    expect(res.solubilityStatus).toBe('passed');

    const miscible = calculateSolubility({
      mw: 46.07,
      purity: 99.8,
      concVal: 10,
      concUnit: '%w/v',
      volVal: 100,
      volUnit: 'mL',
      solubilityLimit: 1000.0,
    });
    expect(miscible.massG).toBeCloseTo(10, 6);
    expect(miscible.solubilityStatus).toBe('miscible');
  });

  it('solves C1V1=C2V2 and serial dilutions accurately', () => {
    const solved = solveSimpleDilution({
      c1Val: 10,
      c1Unit: 'M',
      v1Val: 0,
      v1Unit: 'mL',
      c2Val: 1,
      c2Unit: 'mM',
      v2Val: 100,
      v2Unit: 'mL',
    });
    expect(solved.mode).toBe('solved');
    expect(solved.v1SolvedMl).toBeCloseTo(0.01, 6);
    expect(solved.diluentMl).toBeCloseTo(99.99, 6);
    expect(solved.dilutionFactor).toBeCloseTo(10000, 4);

    const err = solveSimpleDilution({
      c1Val: 1,
      c1Unit: 'mM',
      v1Val: 0,
      v1Unit: 'mL',
      c2Val: 10,
      c2Unit: 'mM',
      v2Val: 100,
      v2Unit: 'mL',
    });
    expect(err.mode).toBe('error');

    const serial = generateSerialDilution({
      stockConc: 10,
      stockUnit: 'M',
      nSteps: 4,
      dilutionFactor: 2,
      volPerStep: 1.0,
    });
    expect(serial).toHaveLength(4);
    expect(serial[0].step).toBe('Stock');
    expect(serial[3].conc).toBeCloseTo(1.25, 6);
    expect(serial[3].dilutionLabel).toBe('1:8');
  });

  it('computes Henderson-Hasselbalch buffer recipe and TXT report', () => {
    const buf = BUFFER_SYSTEMS['Acetate (pH 3.6 – 5.6)'];
    const recipe = calculateBufferRecipe({
      buffer: buf,
      targetPh: 4.76,
      totalConcMm: 100,
      finalVolMl: 100,
    });
    expect(recipe.ratio).toBeCloseTo(1.0, 5);
    expect(recipe.fAcid).toBeCloseTo(0.5, 5);
    expect(recipe.fBase).toBeCloseTo(0.5, 5);
    expect(recipe.goodCapacity).toBe(true);
    expect(recipe.withinPka).toBe(true);
    expect(generatePhCurve(buf.pKa)).toHaveLength(99);

    const txt = formatBufferRecipeTxt({
      bufChoice: 'Acetate (pH 3.6 – 5.6)',
      buf,
      targetPh: 4.76,
      totalConc: 100,
      finalVol: 100,
      recipe,
    });
    expect(txt).toContain('BIOSPEC ANALYSER — BUFFER CALCULATOR REPORT');
  });
});

describe('CSV and TXT utilities', () => {
  it('round-trips CSV with quoted commas and formats safety report', () => {
    const rows = [
      {
        name: 'Buffer, Custom',
        formula: 'CH2O',
        mw: 30.03,
        ph: 4,
        qty: '100ml',
        purity: 37,
        cas: '50-00-0',
        hazard: 'DANGER',
      },
    ];
    const csv = toCsv(rows);
    const parsed = parseCsv(csv);
    expect(parsed.rows).toHaveLength(1);
    expect(parsed.rows[0].name).toBe('Buffer, Custom');
    expect(parsed.rows[0].mw).toBe(30.03);

    const txt = formatSafetyReportTxt(ingredients.slice(0, 3));
    expect(txt).toContain('BIOSPEC ANALYSER — SAFETY REPORT');
    expect(txt).toContain('Total ingredients : 3');
  });
});
