import express from 'express';
import cors from 'cors';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const APP_ROOT = path.resolve(__dirname, '..');
const ENV_FILE = path.join(APP_ROOT, '.env');
if (fs.existsSync(ENV_FILE) && typeof process.loadEnvFile === 'function') {
  try {
    process.loadEnvFile(ENV_FILE);
  } catch {
    // Ignore unreadable .env and fall back to process.env
  }
}
const DATA_DIR = path.join(__dirname, 'data');
const INGREDIENTS_JSON = path.join(DATA_DIR, 'ingredients.json');
const INGREDIENTS_CSV = path.join(DATA_DIR, 'ingredients.csv');
const STOCK_JSON = path.join(DATA_DIR, 'stock.json');
const DIST_DIR = path.resolve(__dirname, '../dist');

export const ALLOWED_EMAILS = new Set([
  'vishyakr@gmail.com',
  'vishalk0062.sse@saveetha.com',
]);

export const ADMINS = new Set([
  'vishalk0062.sse@saveetha.com',
]);

const DEFAULT_STOCK = [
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

const REQUIRED_COLS = ['name', 'formula', 'mw', 'ph', 'qty', 'purity', 'cas', 'hazard'];

const sessions = new Map();
const oauthStates = new Set();

function parseCookies(cookieHeader = '') {
  const out = {};
  for (const part of cookieHeader.split(';')) {
    const idx = part.indexOf('=');
    if (idx === -1) continue;
    const key = part.slice(0, idx).trim();
    const val = part.slice(idx + 1).trim();
    out[key] = decodeURIComponent(val);
  }
  return out;
}

function readIngredients() {
  return JSON.parse(fs.readFileSync(INGREDIENTS_JSON, 'utf8'));
}

function escapeCsvCell(value) {
  const str = value === null || value === undefined ? '' : String(value);
  if (/[",\r\n]/.test(str)) return `"${str.replace(/"/g, '""')}"`;
  return str;
}

function writeIngredients(rows) {
  fs.writeFileSync(INGREDIENTS_JSON, JSON.stringify(rows, null, 2), 'utf8');
  const header = REQUIRED_COLS.join(',');
  const lines = rows.map((r) => REQUIRED_COLS.map((c) => escapeCsvCell(r[c])).join(','));
  fs.writeFileSync(INGREDIENTS_CSV, `${[header, ...lines].join('\n')}\n`, 'utf8');
}

function readStockState() {
  if (!fs.existsSync(STOCK_JSON)) {
    const initial = { stock: DEFAULT_STOCK, usageLog: [] };
    fs.writeFileSync(STOCK_JSON, JSON.stringify(initial, null, 2), 'utf8');
    return initial;
  }
  return JSON.parse(fs.readFileSync(STOCK_JSON, 'utf8'));
}

function writeStockState(state) {
  fs.writeFileSync(STOCK_JSON, JSON.stringify(state, null, 2), 'utf8');
}

function getCookieOptions() {
  const crossSite = process.env.CROSS_SITE_COOKIES === 'true';
  return {
    httpOnly: true,
    sameSite: crossSite ? 'none' : 'lax',
    secure: crossSite,
    path: '/',
  };
}

export function getAllowedCorsOrigins() {
  const port = Number(process.env.PORT || 3001);
  const origins = new Set([
    'http://localhost:5173',
    'http://127.0.0.1:5173',
    'http://localhost:4173',
    'http://127.0.0.1:4173',
    `http://localhost:${port}`,
    `http://127.0.0.1:${port}`,
  ]);

  const rawCors = process.env.CORS_ORIGINS || '';
  for (const entry of rawCors.split(',')) {
    const trimmed = entry.trim().replace(/\/+$/, '');
    if (trimmed) origins.add(trimmed);
  }

  if (process.env.FRONTEND_URL) {
    try {
      origins.add(new URL(process.env.FRONTEND_URL).origin);
    } catch {
      // Ignore malformed FRONTEND_URL
    }
  }
  return origins;
}

export function createApp() {
  const app = express();
  const allowedOrigins = getAllowedCorsOrigins();
  app.use(
    cors({
      origin(origin, callback) {
        // Allow same-origin / server-to-server / test requests without an Origin header,
        // and explicitly allowlisted browser origins only.
        if (!origin || allowedOrigins.has(origin)) {
          return callback(null, true);
        }
        return callback(null, false);
      },
      credentials: true,
    })
  );
  app.use(express.json({ limit: '5mb' }));

  app.get('/api/health', (_req, res) => {
    res.json({ status: 'ok', node: 'BIO-01' });
  });

  app.get('/api/auth/config', (_req, res) => {
    const googleOAuthConfigured = Boolean(
      process.env.GOOGLE_CLIENT_ID && process.env.GOOGLE_CLIENT_SECRET
    );
    res.json({ googleOAuthConfigured });
  });

  app.get('/api/auth/session', (req, res) => {
    const cookies = parseCookies(req.headers.cookie);
    const sid = cookies.labmetrica_sid;
    const user = sid ? sessions.get(sid) : null;
    if (!user) {
      return res.json({ authenticated: false, user: null });
    }
    return res.json({ authenticated: true, user });
  });

  app.post('/api/auth/login', (req, res) => {
    const email = String(req.body?.email || '').trim().toLowerCase();
    if (!email) {
      return res.status(400).json({ error: 'Email is required.' });
    }
    if (!ALLOWED_EMAILS.has(email)) {
      return res.status(403).json({
        error: "Your account doesn't have access to this app.",
        unauthorized: true,
        email,
      });
    }
    const user = {
      email,
      name: email.split('@')[0],
      isAdmin: ADMINS.has(email),
    };
    const sid = crypto.randomUUID();
    sessions.set(sid, user);
    res.cookie('labmetrica_sid', sid, getCookieOptions());
    return res.json({ authenticated: true, user });
  });

  app.post('/api/auth/logout', (req, res) => {
    const cookies = parseCookies(req.headers.cookie);
    if (cookies.labmetrica_sid) {
      sessions.delete(cookies.labmetrica_sid);
    }
    res.clearCookie('labmetrica_sid', getCookieOptions());
    res.json({ authenticated: false });
  });

  app.get('/api/auth/google', (req, res) => {
    const clientId = process.env.GOOGLE_CLIENT_ID;
    const redirectUri =
      process.env.GOOGLE_REDIRECT_URI ||
      `${req.protocol}://${req.get('host')}/api/auth/google/callback`;
    if (!clientId || !process.env.GOOGLE_CLIENT_SECRET) {
      return res.status(501).json({ error: 'Google OAuth is not configured on this server.' });
    }
    const state = crypto.randomUUID();
    oauthStates.add(state);
    const params = new URLSearchParams({
      client_id: clientId,
      redirect_uri: redirectUri,
      response_type: 'code',
      scope: 'openid email profile',
      state,
      prompt: 'select_account',
    });
    return res.redirect(`https://accounts.google.com/o/oauth2/v2/auth?${params.toString()}`);
  });

  app.get('/api/auth/google/callback', async (req, res) => {
    try {
      const { code, state } = req.query;
      if (!code || !state || !oauthStates.has(String(state))) {
        return res.status(400).send('Invalid OAuth state.');
      }
      oauthStates.delete(String(state));
      const redirectUri =
        process.env.GOOGLE_REDIRECT_URI ||
        `${req.protocol}://${req.get('host')}/api/auth/google/callback`;

      const tokenRes = await fetch('https://oauth2.googleapis.com/token', {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
          code: String(code),
          client_id: process.env.GOOGLE_CLIENT_ID || '',
          client_secret: process.env.GOOGLE_CLIENT_SECRET || '',
          redirect_uri: redirectUri,
          grant_type: 'authorization_code',
        }),
      });
      const tokenData = await tokenRes.json();
      const userRes = await fetch('https://openidconnect.googleapis.com/v1/userinfo', {
        headers: { Authorization: `Bearer ${tokenData.access_token}` },
      });
      const profile = await userRes.json();
      const email = String(profile.email || '').toLowerCase();

      const frontendUrl = process.env.FRONTEND_URL || '/';
      if (!ALLOWED_EMAILS.has(email)) {
        const sep = frontendUrl.includes('?') ? '&' : '?';
        return res.redirect(`${frontendUrl}${sep}auth_error=unauthorized`);
      }
      const sid = crypto.randomUUID();
      sessions.set(sid, {
        email,
        name: profile.name || email.split('@')[0],
        isAdmin: ADMINS.has(email),
      });
      res.cookie('labmetrica_sid', sid, getCookieOptions());
      return res.redirect(frontendUrl);
    } catch (err) {
      return res.status(500).send(`OAuth error: ${err.message}`);
    }
  });

  app.get('/api/ingredients', (_req, res) => {
    try {
      res.json({ ingredients: readIngredients() });
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  });

  app.post('/api/ingredients/merge', (req, res) => {
    try {
      const incoming = req.body?.rows;
      if (!Array.isArray(incoming) || incoming.length === 0) {
        return res.status(400).json({ error: 'No ingredient rows provided.' });
      }

      const missing = REQUIRED_COLS.filter((col) => !(col in incoming[0]));
      if (missing.length > 0) {
        return res.status(400).json({ error: `Missing columns: ${missing.join(', ')}` });
      }

      const existing = readIngredients();
      const seenNames = new Set(existing.map((r) => String(r.name)));
      const merged = [...existing];
      let added = 0;

      for (const row of incoming) {
        const name = String(row.name || '').trim();
        if (!name || seenNames.has(name)) continue;
        seenNames.add(name);
        merged.push({
          name,
          formula: String(row.formula || '').trim(),
          mw: Number(row.mw),
          ph: Number(row.ph),
          qty: String(row.qty || '').trim(),
          purity: Number(row.purity),
          cas: String(row.cas || '').trim(),
          hazard: String(row.hazard || 'UNKNOWN').trim().toUpperCase(),
        });
        added += 1;
      }

      writeIngredients(merged);
      return res.json({ count: merged.length, added, ingredients: merged });
    } catch (err) {
      return res.status(500).json({ error: err.message });
    }
  });

  app.get('/api/stock', (_req, res) => {
    try {
      res.json(readStockState());
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  });

  app.post('/api/stock', (req, res) => {
    try {
      const item = req.body;
      const name = String(item?.name || '').trim();
      if (!name) {
        return res.status(400).json({ error: 'Reagent name is required.' });
      }
      const state = readStockState();
      const exists = state.stock.some((s) => s.name.toLowerCase() === name.toLowerCase());
      if (exists) {
        return res.status(409).json({
          error: `'${name}' already exists in inventory. Use Log Usage to update quantity.`,
        });
      }
      state.stock.push({
        name,
        unit: item.unit || 'mL',
        stock: Number(item.stock) || 0,
        threshold: Number(item.threshold) || 0,
        location: String(item.location || '').trim(),
        lot: String(item.lot || '').trim(),
        expiry: String(item.expiry || '').trim(),
      });
      writeStockState(state);
      return res.json(state);
    } catch (err) {
      return res.status(500).json({ error: err.message });
    }
  });

  app.delete('/api/stock/:name', (req, res) => {
    try {
      const target = decodeURIComponent(req.params.name);
      const state = readStockState();
      state.stock = state.stock.filter((s) => s.name !== target);
      writeStockState(state);
      res.json(state);
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  });

  app.post('/api/stock/usage', (req, res) => {
    try {
      const { name, amount, user, note } = req.body || {};
      const numAmount = Number(amount);
      if (!name || !Number.isFinite(numAmount) || numAmount <= 0) {
        return res.status(400).json({ error: 'Valid reagent name and positive amount are required.' });
      }
      const state = readStockState();
      const entry = state.stock.find((s) => s.name === name);
      if (!entry) {
        return res.status(404).json({ error: `Reagent '${name}' not found.` });
      }
      if (numAmount > entry.stock) {
        return res.status(400).json({
          error: `Cannot deduct ${numAmount} ${entry.unit} — only ${entry.stock} ${entry.unit} in stock.`,
        });
      }

      entry.stock = Number((entry.stock - numAmount).toFixed(4));
      const now = new Date();
      const timestamp = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(
        2,
        '0'
      )}-${String(now.getDate()).padStart(2, '0')} ${String(now.getHours()).padStart(
        2,
        '0'
      )}:${String(now.getMinutes()).padStart(2, '0')}`;

      state.usageLog.push({
        timestamp,
        name,
        amount: numAmount,
        unit: entry.unit,
        user: String(user || '').trim() || '—',
        note: String(note || '').trim() || '—',
      });
      writeStockState(state);
      return res.json({ ...state, updatedItem: entry });
    } catch (err) {
      return res.status(500).json({ error: err.message });
    }
  });

  app.delete('/api/stock/usage', (_req, res) => {
    try {
      const state = readStockState();
      state.usageLog = [];
      writeStockState(state);
      res.json(state);
    } catch (err) {
      res.status(500).json({ error: err.message });
    }
  });

  if (fs.existsSync(DIST_DIR)) {
    app.use(express.static(DIST_DIR));
    app.get('*', (req, res, next) => {
      if (req.path.startsWith('/api')) return next();
      return res.sendFile(path.join(DIST_DIR, 'index.html'));
    });
  }

  return app;
}

const isDirectRun = process.argv[1] && path.resolve(process.argv[1]) === __filename;
if (isDirectRun) {
  const PORT = Number(process.env.PORT || 3001);
  const app = createApp();
  app.listen(PORT, () => {
    console.log(`LabMetrica API server running on http://localhost:${PORT}`);
  });
}
