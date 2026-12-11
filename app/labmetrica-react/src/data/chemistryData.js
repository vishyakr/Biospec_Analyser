import extracted from './extractedDatabases.json';

export const ALLOWED_EMAILS = new Set([
  'vishyakr@gmail.com',
  'vishalk0062.sse@saveetha.com',
]);

export const ADMINS = new Set([
  'vishalk0062.sse@saveetha.com',
]);

export const ADMIN_ONLY_PAGES = new Set(['Stock Manager', 'Datasets']);

export const NAV_PAGES = [
  'Overview',
  'Ingredients',
  'Formulation Builder',
  'Analysis',
  'Datasets',
  'Quick Profiler',
  'Risk Heatmap',
  'Reaction Predictor',
  'Lab Workflow',
  'Stock Manager',
  'Solubility Calculator',
  'Dilution Calculator',
  'Buffer Calculator',
];

export const HAZARD_LEVELS = ['DANGER', 'WARNING', 'SAFE', 'INFO', 'UNKNOWN'];

export const HAZARD_CONFIG = {
  DANGER: {
    label: 'DANGER',
    icon: '🔴',
    color: '#e74c3c',
    fg: '#c0392b',
    bg: '#fde8e8',
  },
  WARNING: {
    label: 'WARNING',
    icon: '🟡',
    color: '#f39c12',
    fg: '#d35400',
    bg: '#fef9e7',
  },
  SAFE: {
    label: 'SAFE',
    icon: '🟢',
    color: '#27ae60',
    fg: '#1e8449',
    bg: '#eafaf1',
  },
  INFO: {
    label: 'INFO',
    icon: '🔵',
    color: '#3498db',
    fg: '#1a5276',
    bg: '#ebf5fb',
  },
  UNKNOWN: {
    label: 'UNKNOWN',
    icon: '⚪',
    color: '#95a5a6',
    fg: '#717d7e',
    bg: '#f2f3f4',
  },
};

export const SAFETY_NOTES = {
  DANGER: [
    '⚠️ Requires full PPE — gloves, goggles, lab coat mandatory',
    '⚠️ Store in designated hazardous chemical cabinet',
    '⚠️ Refer to SDS before handling',
    '⚠️ Dispose as hazardous waste — do not pour down drain',
  ],
  WARNING: [
    '🔶 Use gloves and eye protection when handling',
    '🔶 Avoid prolonged skin or inhalation exposure',
    '🔶 Store away from incompatible substances',
    '🔶 Check SDS for specific precautions',
  ],
  SAFE: [
    '✅ Generally safe under normal lab conditions',
    '✅ Standard PPE recommended as good practice',
    '✅ Store at room temperature unless noted',
    '✅ Dispose according to institutional guidelines',
  ],
  INFO: [
    'ℹ️ Controlled or monitored substance',
    'ℹ️ Follow institutional protocols for use',
    'ℹ️ Document usage in lab notebook',
    'ℹ️ Check local regulations before ordering',
  ],
  UNKNOWN: [
    '❓ Insufficient data available for this substance',
    '❓ Treat as potentially hazardous until confirmed',
    '❓ Consult supervisor before use',
  ],
};

export const HANDLING_TIPS = {
  DANGER: 'Use full PPE. Work in a fume hood. Refer to SDS before any handling.',
  WARNING: 'Wear gloves and eye protection. Avoid inhalation and prolonged skin contact.',
  SAFE: 'Standard lab PPE is sufficient. Follow institutional disposal guidelines.',
  INFO: 'Controlled substance — follow institutional protocols and document usage.',
  UNKNOWN: 'Treat as potentially hazardous. Consult supervisor before use.',
};

export const DEFAULT_STOCK = [
  ...['Ethanol', 'Methanol', 'Chloroform'].map((name) => ({
    name,
    unit: 'mL',
    stock: 500.0,
    threshold: 100.0,
    location: 'Shelf A1',
    lot: 'LOT-001',
    expiry: '2026-12-31',
  })),
  ...['Sodium Azide', 'Acrylamide', 'Tris Buffer'].map((name) => ({
    name,
    unit: 'g',
    stock: 50.0,
    threshold: 10.0,
    location: 'Shelf B2',
    lot: 'LOT-002',
    expiry: '2027-06-30',
  })),
];

export const USAGE_MAP = extracted.usageMap;
export const REACTION_DB = extracted.reactionDb;
export const SOLUBILITY_REF = extracted.solubilityRef;
export const BUFFER_SYSTEMS = extracted.bufferSystems;
