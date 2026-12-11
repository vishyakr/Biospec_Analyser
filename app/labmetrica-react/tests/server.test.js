import { describe, it, expect, beforeAll, afterAll } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import { createApp } from '../server/index.js';

const STOCK_JSON = path.resolve('server/data/stock.json');
let server;
let baseUrl;
let originalStockFile = null;

beforeAll(async () => {
  if (fs.existsSync(STOCK_JSON)) {
    originalStockFile = fs.readFileSync(STOCK_JSON, 'utf8');
  }
  const app = createApp();
  await new Promise((resolve) => {
    server = app.listen(0, '127.0.0.1', () => {
      const addr = server.address();
      baseUrl = `http://127.0.0.1:${addr.port}`;
      resolve();
    });
  });
});

afterAll(async () => {
  if (originalStockFile !== null) {
    fs.writeFileSync(STOCK_JSON, originalStockFile, 'utf8');
  } else if (fs.existsSync(STOCK_JSON)) {
    fs.unlinkSync(STOCK_JSON);
  }
  if (server) {
    await new Promise((resolve) => server.close(resolve));
  }
});

describe('Node.js backend API', () => {
  it('responds ok on /api/health', async () => {
    const res = await fetch(`${baseUrl}/api/health`);
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body).toEqual({ status: 'ok', node: 'BIO-01' });
  });

  it('enforces ALLOWED_EMAILS and ADMINS on /api/auth/login', async () => {
    const badRes = await fetch(`${baseUrl}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: 'unauthorized@example.com' }),
    });
    expect(badRes.status).toBe(403);

    const adminRes = await fetch(`${baseUrl}/api/auth/login`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: 'vishalk0062.sse@saveetha.com' }),
    });
    expect(adminRes.status).toBe(200);
    const adminBody = await adminRes.json();
    expect(adminBody.authenticated).toBe(true);
    expect(adminBody.user.isAdmin).toBe(true);
  });

  it('serves all 96 ingredients from /api/ingredients', async () => {
    const res = await fetch(`${baseUrl}/api/ingredients`);
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.ingredients).toHaveLength(96);
  });

  it('supports adding stock, logging usage, preventing over-deduction, and removing stock', async () => {
    const getRes = await fetch(`${baseUrl}/api/stock`);
    expect(getRes.status).toBe(200);
    const initial = await getRes.json();
    expect(initial.stock.length).toBeGreaterThanOrEqual(6);

    const addRes = await fetch(`${baseUrl}/api/stock`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Vitest Reagent',
        unit: 'mL',
        stock: 25,
        threshold: 10,
        location: 'Test Shelf',
        lot: 'LOT-T1',
        expiry: '2028-01-01',
      }),
    });
    expect(addRes.status).toBe(200);

    const overRes = await fetch(`${baseUrl}/api/stock/usage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'Vitest Reagent', amount: 30, user: 'VT', note: 'Test' }),
    });
    expect(overRes.status).toBe(400);

    const useRes = await fetch(`${baseUrl}/api/stock/usage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'Vitest Reagent', amount: 15, user: 'VT', note: 'Run 1' }),
    });
    expect(useRes.status).toBe(200);
    const useBody = await useRes.json();
    expect(useBody.updatedItem.stock).toBe(10);
    expect(useBody.usageLog.some((u) => u.name === 'Vitest Reagent')).toBe(true);

    const delRes = await fetch(`${baseUrl}/api/stock/${encodeURIComponent('Vitest Reagent')}`, {
      method: 'DELETE',
    });
    expect(delRes.status).toBe(200);
  });

  it('enforces explicit CORS origin allowlist', async () => {
    const allowedRes = await fetch(`${baseUrl}/api/health`, {
      headers: { Origin: 'http://localhost:5173' },
    });
    expect(allowedRes.status).toBe(200);
    expect(allowedRes.headers.get('access-control-allow-origin')).toBe('http://localhost:5173');

    const deniedRes = await fetch(`${baseUrl}/api/health`, {
      headers: { Origin: 'https://untrusted.example.com' },
    });
    expect(deniedRes.status).toBe(200);
    expect(deniedRes.headers.get('access-control-allow-origin')).toBeNull();
  });
});
