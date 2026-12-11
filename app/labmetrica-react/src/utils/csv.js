export const REQUIRED_INGREDIENT_COLUMNS = [
  'name',
  'formula',
  'mw',
  'ph',
  'qty',
  'purity',
  'cas',
  'hazard',
];

/**
 * Parse an RFC-4180 CSV string into header array and row objects.
 */
export function parseCsv(text) {
  const clean = text.replace(/^\uFEFF/, '');
  const records = [];
  let row = [];
  let cell = '';
  let inQuotes = false;

  for (let i = 0; i < clean.length; i += 1) {
    const ch = clean[i];
    const next = clean[i + 1];

    if (inQuotes) {
      if (ch === '"' && next === '"') {
        cell += '"';
        i += 1;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        cell += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ',') {
      row.push(cell);
      cell = '';
    } else if (ch === '\r' && next === '\n') {
      row.push(cell);
      records.push(row);
      row = [];
      cell = '';
      i += 1;
    } else if (ch === '\n' || ch === '\r') {
      row.push(cell);
      records.push(row);
      row = [];
      cell = '';
    } else {
      cell += ch;
    }
  }

  if (cell.length > 0 || row.length > 0) {
    row.push(cell);
    records.push(row);
  }

  const nonEmpty = records.filter((r) => r.some((v) => v.trim() !== ''));
  if (nonEmpty.length === 0) {
    return { headers: [], rows: [] };
  }

  const headers = nonEmpty[0].map((h) => h.trim());
  const rows = nonEmpty.slice(1).map((vals) => {
    const obj = {};
    headers.forEach((h, idx) => {
      const raw = (vals[idx] ?? '').trim();
      if (h === 'mw' || h === 'ph' || h === 'purity') {
        const num = Number(raw);
        obj[h] = raw !== '' && Number.isFinite(num) ? num : null;
      } else {
        obj[h] = raw;
      }
    });
    return obj;
  });

  return { headers, rows };
}

function escapeCsvCell(value) {
  const str = value === null || value === undefined ? '' : String(value);
  if (/[",\r\n]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

export function toCsv(rows, columns) {
  if (!rows || rows.length === 0) {
    return columns ? `${columns.join(',')}\n` : '';
  }
  const cols = columns || Object.keys(rows[0]);
  const headerLine = cols.map(escapeCsvCell).join(',');
  const dataLines = rows.map((row) =>
    cols.map((col) => escapeCsvCell(row[col])).join(',')
  );
  return `${[headerLine, ...dataLines].join('\n')}\n`;
}

export function downloadTextFile(content, filename, mimeType = 'text/plain;charset=utf-8') {
  const blob = new Blob([content], { type: mimeType });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  document.body.removeChild(anchor);
  URL.revokeObjectURL(url);
}
