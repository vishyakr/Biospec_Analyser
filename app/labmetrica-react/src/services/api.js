import fallbackIngredients from '../data/ingredients.json';
import { ALLOWED_EMAILS, ADMINS, DEFAULT_STOCK } from '../data/chemistryData';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '');
const REQUIRE_BACKEND =
  String(import.meta.env.VITE_REQUIRE_BACKEND || '').toLowerCase() === 'true';

function isStaticPagesDemo() {
  return (
    !REQUIRE_BACKEND &&
    !API_BASE_URL &&
    typeof window !== 'undefined' &&
    window.location.hostname.endsWith('github.io')
  );
}

export function isBackendRequired() {
  return REQUIRE_BACKEND;
}

export function getApiBaseUrl() {
  return API_BASE_URL;
}

export function getApiUrl(path) {
  const cleanPath = path.startsWith('/') ? path : `/${path}`;
  return `${API_BASE_URL}${cleanPath}`;
}

const STORAGE_KEYS = {
  AUTH: 'labmetrica_user',
  INGREDIENTS: 'labmetrica_ingredients',
  STOCK: 'labmetrica_stock_state',
};

async function requestJson(url, options = {}) {
  const res = await fetch(getApiUrl(url), {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const contentType = res.headers.get('content-type') || '';
  if (!contentType.includes('application/json') && !res.ok) {
    const err = new Error(`Non-JSON error response (${res.status})`);
    err.status = res.status;
    err.isHttpError = true;
    throw err;
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const err = new Error(data.error || `Request failed (${res.status})`);
    err.status = res.status;
    err.isHttpError = true;
    err.data = data;
    throw err;
  }
  return data;
}

function shouldAllowOfflineFallback(err) {
  // Never fall back to localStorage when backend is explicitly required
  // or when the server returned an actual HTTP error status (4xx/5xx).
  return !REQUIRE_BACKEND && !err?.isHttpError;
}

export async function getAuthConfig() {
  if (isStaticPagesDemo()) return { googleOAuthConfigured: false };
  try {
    return await requestJson('/api/auth/config');
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    return { googleOAuthConfigured: false };
  }
}

export async function getSession() {
  if (isStaticPagesDemo()) {
    const saved = localStorage.getItem(STORAGE_KEYS.AUTH);
    return saved
      ? { authenticated: true, user: JSON.parse(saved) }
      : { authenticated: false, user: null };
  }
  try {
    return await requestJson('/api/auth/session');
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const saved = localStorage.getItem(STORAGE_KEYS.AUTH);
    return saved
      ? { authenticated: true, user: JSON.parse(saved) }
      : { authenticated: false, user: null };
  }
}

export async function loginWithEmail(email) {
  const clean = String(email || '').trim().toLowerCase();
  if (isStaticPagesDemo()) {
    if (!ALLOWED_EMAILS.has(clean)) {
      const e = new Error("Your account doesn't have access to this app.");
      e.status = 403;
      e.data = { unauthorized: true, email: clean };
      throw e;
    }
    const user = { email: clean, name: clean.split('@')[0], isAdmin: ADMINS.has(clean) };
    localStorage.setItem(STORAGE_KEYS.AUTH, JSON.stringify(user));
    return { authenticated: true, user };
  }
  try {
    const data = await requestJson('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email: clean }),
    });
    localStorage.setItem(STORAGE_KEYS.AUTH, JSON.stringify(data.user));
    return data;
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    // Offline fallback only when backend is unreachable and not required
    if (!ALLOWED_EMAILS.has(clean)) {
      const e = new Error("Your account doesn't have access to this app.");
      e.status = 403;
      e.data = { unauthorized: true, email: clean };
      throw e;
    }
    const user = { email: clean, name: clean.split('@')[0], isAdmin: ADMINS.has(clean) };
    localStorage.setItem(STORAGE_KEYS.AUTH, JSON.stringify(user));
    return { authenticated: true, user };
  }
}

export async function logoutSession() {
  if (isStaticPagesDemo()) {
    localStorage.removeItem(STORAGE_KEYS.AUTH);
    return;
  }
  try {
    await requestJson('/api/auth/logout', { method: 'POST' });
    localStorage.removeItem(STORAGE_KEYS.AUTH);
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    localStorage.removeItem(STORAGE_KEYS.AUTH);
  }
}

export async function fetchIngredients() {
  if (isStaticPagesDemo()) {
    const cached = localStorage.getItem(STORAGE_KEYS.INGREDIENTS);
    return {
      ingredients: cached ? JSON.parse(cached) : fallbackIngredients,
      backendOnline: false,
    };
  }
  try {
    const data = await requestJson('/api/ingredients');
    return { ingredients: data.ingredients, backendOnline: true };
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const cached = localStorage.getItem(STORAGE_KEYS.INGREDIENTS);
    return {
      ingredients: cached ? JSON.parse(cached) : fallbackIngredients,
      backendOnline: false,
    };
  }
}

export async function mergeIngredients(rows, currentIngredients) {
  try {
    return await requestJson('/api/ingredients/merge', {
      method: 'POST',
      body: JSON.stringify({ rows }),
    });
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const seen = new Set(currentIngredients.map((r) => String(r.name)));
    const merged = [...currentIngredients];
    let added = 0;
    for (const row of rows) {
      if (!row.name || seen.has(row.name)) continue;
      seen.add(row.name);
      merged.push(row);
      added += 1;
    }
    localStorage.setItem(STORAGE_KEYS.INGREDIENTS, JSON.stringify(merged));
    return { count: merged.length, added, ingredients: merged };
  }
}

function readLocalStock() {
  const saved = localStorage.getItem(STORAGE_KEYS.STOCK);
  return saved ? JSON.parse(saved) : { stock: DEFAULT_STOCK, usageLog: [] };
}

function writeLocalStock(state) {
  localStorage.setItem(STORAGE_KEYS.STOCK, JSON.stringify(state));
}

export async function fetchStockState() {
  if (isStaticPagesDemo()) return readLocalStock();
  try {
    return await requestJson('/api/stock');
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    return readLocalStock();
  }
}

export async function addStockItem(item) {
  try {
    return await requestJson('/api/stock', {
      method: 'POST',
      body: JSON.stringify(item),
    });
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const state = readLocalStock();
    if (state.stock.some((s) => s.name.toLowerCase() === item.name.trim().toLowerCase())) {
      throw new Error(`'${item.name}' already exists in inventory. Use Log Usage to update quantity.`);
    }
    state.stock.push(item);
    writeLocalStock(state);
    return state;
  }
}

export async function removeStockItem(name) {
  try {
    return await requestJson(`/api/stock/${encodeURIComponent(name)}`, {
      method: 'DELETE',
    });
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const state = readLocalStock();
    state.stock = state.stock.filter((s) => s.name !== name);
    writeLocalStock(state);
    return state;
  }
}

export async function logStockUsage(payload) {
  try {
    return await requestJson('/api/stock/usage', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const state = readLocalStock();
    const entry = state.stock.find((s) => s.name === payload.name);
    if (!entry) throw new Error('Reagent not found.');
    if (payload.amount > entry.stock) {
      throw new Error(
        `Cannot deduct ${payload.amount} ${entry.unit} — only ${entry.stock} ${entry.unit} in stock.`
      );
    }
    entry.stock = Number((entry.stock - payload.amount).toFixed(4));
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
      name: payload.name,
      amount: payload.amount,
      unit: entry.unit,
      user: payload.user || '—',
      note: payload.note || '—',
    });
    writeLocalStock(state);
    return { ...state, updatedItem: entry };
  }
}

export async function clearStockUsageLog() {
  try {
    return await requestJson('/api/stock/usage', { method: 'DELETE' });
  } catch (err) {
    if (!shouldAllowOfflineFallback(err)) throw err;
    const state = readLocalStock();
    state.usageLog = [];
    writeLocalStock(state);
    return state;
  }
}
