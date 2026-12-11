import React, { useState, useMemo, useEffect } from 'react';
import {
  computeStockKpis,
  getStockStatus,
  getStockStatusDisplay,
  computeStockPercent,
  formatStockReportTxt,
} from '../utils/calculations';
import { toCsv, downloadTextFile } from '../utils/csv';
import {
  fetchStockState,
  addStockItem,
  removeStockItem,
  logStockUsage,
  clearStockUsageLog,
} from '../services/api';
import { AlertBanner, MetricCard, DataTable } from '../components/Common';
import { StockLevelChart } from '../components/charts/StockLevelChart';
import { SimpleBarChart } from '../components/charts/SimpleBarChart';

const UNITS = ['mL', 'L', 'g', 'mg', 'µg', 'units'];
const OTHER_OPTION = '— Enter manually —';

function statusCellStyle(val) {
  const s = String(val);
  if (s.includes('CRITICAL')) return { backgroundColor: '#fde8e8', color: '#c0392b', fontWeight: 600 };
  if (s.includes('LOW')) return { backgroundColor: '#fef9e7', color: '#d35400', fontWeight: 600 };
  if (s.includes('MONITOR')) return { backgroundColor: '#fff3e0', color: '#e65100', fontWeight: 600 };
  if (s.includes('OK')) return { backgroundColor: '#eafaf1', color: '#1e8449', fontWeight: 600 };
  return undefined;
}

export function StockManagerPage({ ingredients }) {
  const [stock, setStock] = useState([]);
  const [usageLog, setUsageLog] = useState([]);
  const [activeTab, setActiveTab] = useState('inventory');
  const [statusMessage, setStatusMessage] = useState(null);

  // Add / Remove state
  const [dbPick, setDbPick] = useState(OTHER_OPTION);
  const [rName, setRName] = useState('');
  const [rUnit, setRUnit] = useState('mL');
  const [rStock, setRStock] = useState(100);
  const [rThreshold, setRThreshold] = useState(20);
  const [rLocation, setRLocation] = useState('');
  const [rLot, setRLot] = useState('');
  const [rExpiry, setRExpiry] = useState('');
  const [removeName, setRemoveName] = useState('');

  // Log usage state
  const [uName, setUName] = useState('');
  const [uAmount, setUAmount] = useState(1.0);
  const [uUser, setUUser] = useState('');
  const [uNote, setUNote] = useState('');

  useEffect(() => {
    fetchStockState()
      .then((data) => {
        setStock(data.stock || []);
        setUsageLog(data.usageLog || []);
        if (data.stock?.length) {
          setRemoveName(data.stock[0].name);
          setUName(data.stock[0].name);
        }
      })
      .catch((err) => {
        setStatusMessage({ type: 'error', text: err.message || 'Failed to load stock state.' });
      });
  }, []);

  const kpis = useMemo(() => computeStockKpis(stock), [stock]);

  const inventoryDisplay = useMemo(
    () =>
      stock.map((item) => ({
        ...item,
        status: getStockStatusDisplay(item),
        stockPct: computeStockPercent(item),
      })),
    [stock]
  );

  const selectedUnitForUsage = useMemo(
    () => stock.find((s) => s.name === uName)?.unit || '',
    [stock, uName]
  );

  const usageSummary = useMemo(() => {
    const totals = new Map();
    for (const entry of usageLog) {
      totals.set(entry.name, (totals.get(entry.name) || 0) + Number(entry.amount));
    }
    return [...totals.entries()]
      .map(([name, totalUsed]) => ({ name, totalUsed: Number(totalUsed.toFixed(4)) }))
      .sort((a, b) => b.totalUsed - a.totalUsed);
  }, [usageLog]);

  const handleDbPickChange = (val) => {
    setDbPick(val);
    setRName(val === OTHER_OPTION ? '' : val);
  };

  const handleAddReagent = async (e) => {
    e.preventDefault();
    setStatusMessage(null);
    if (!rName.trim()) {
      setStatusMessage({ type: 'error', text: 'Reagent name is required.' });
      return;
    }
    try {
      const next = await addStockItem({
        name: rName.trim(),
        unit: rUnit,
        stock: Number(rStock),
        threshold: Number(rThreshold),
        location: rLocation,
        lot: rLot,
        expiry: rExpiry,
      });
      setStock(next.stock);
      setStatusMessage({ type: 'success', text: `✅ '${rName.trim()}' added to inventory.` });
      setDbPick(OTHER_OPTION);
      setRName('');
      setRLocation('');
      setRLot('');
      setRExpiry('');
    } catch (err) {
      setStatusMessage({ type: 'warning', text: err.message });
    }
  };

  const handleRemoveReagent = async () => {
    if (!removeName) return;
    setStatusMessage(null);
    try {
      const next = await removeStockItem(removeName);
      setStock(next.stock);
      setRemoveName(next.stock[0]?.name || '');
      setStatusMessage({ type: 'success', text: `'${removeName}' removed.` });
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message });
    }
  };

  const handleLogUsage = async (e) => {
    e.preventDefault();
    setStatusMessage(null);
    try {
      const result = await logStockUsage({
        name: uName,
        amount: Number(uAmount),
        user: uUser,
        note: uNote,
      });
      setStock(result.stock);
      setUsageLog(result.usageLog);
      const updated = result.updatedItem;
      const alerts = [
        `✅ Logged ${uAmount} ${selectedUnitForUsage} of ${uName}. Remaining: ${updated.stock} ${updated.unit}.`,
      ];
      let msgType = 'success';
      if (updated.stock <= updated.threshold * 0.5) {
        msgType = 'error';
        alerts.push(`🔴 CRITICAL: ${uName} is now below 50% of the reorder threshold!`);
      } else if (updated.stock <= updated.threshold) {
        msgType = 'warning';
        alerts.push(`🟡 LOW STOCK: ${uName} has reached the reorder threshold.`);
      }
      setStatusMessage({ type: msgType, text: alerts.join(' ') });
      setUAmount(1.0);
      setUUser('');
      setUNote('');
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message });
    }
  };

  const handleClearLog = async () => {
    setStatusMessage(null);
    try {
      const next = await clearStockUsageLog();
      setUsageLog(next.usageLog);
      setStatusMessage({ type: 'info', text: 'Usage log cleared.' });
    } catch (err) {
      setStatusMessage({ type: 'error', text: err.message });
    }
  };

  const invColumns = [
    { key: 'name', label: 'Name' },
    { key: 'stock', label: 'Stock', align: 'right' },
    { key: 'unit', label: 'Unit' },
    { key: 'threshold', label: 'Threshold', align: 'right' },
    { key: 'location', label: 'Location' },
    { key: 'lot', label: 'Lot' },
    { key: 'expiry', label: 'Expiry' },
    { key: 'status', label: 'Status', cellStyle: statusCellStyle },
    { key: 'stockPct', label: 'Stock %', align: 'right', render: (v) => `${v}%` },
  ];

  const logColumns = [
    { key: 'timestamp', label: 'Timestamp' },
    { key: 'name', label: 'Reagent' },
    { key: 'amount', label: 'Amount', align: 'right' },
    { key: 'unit', label: 'Unit' },
    { key: 'user', label: 'User' },
    { key: 'note', label: 'Note' },
  ];

  const handleExportInventoryCsv = () => {
    const rows = stock.map((r) => ({ ...r, status: getStockStatus(r) }));
    const csv = toCsv(rows, ['name', 'unit', 'stock', 'threshold', 'location', 'lot', 'expiry', 'status']);
    downloadTextFile(csv, 'biospec_stock_inventory.csv', 'text/csv;charset=utf-8');
  };

  const handleExportUsageCsv = () => {
    const csv = toCsv(usageLog, ['timestamp', 'name', 'amount', 'unit', 'user', 'note']);
    downloadTextFile(csv, 'biospec_usage_log.csv', 'text/csv;charset=utf-8');
  };

  const handleExportTxt = () => {
    const txt = formatStockReportTxt(stock, usageLog);
    downloadTextFile(txt, 'biospec_stock_report.txt', 'text/plain;charset=utf-8');
  };

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🗃️ Lab Stock Manager</h1>
        <p className="page-subtitle">
          Track reagent inventory, log usage, set reorder thresholds and export stock reports.
        </p>
      </div>

      <div className="metrics-grid metrics-grid--4">
        <MetricCard label="Total Reagents" value={kpis.total} />
        <MetricCard label="OK" value={kpis.ok} delta="Sufficient stock" deltaTone="success" />
        <MetricCard label="Low Stock" value={kpis.low} delta="At threshold" deltaTone="danger" />
        <MetricCard
          label="Critical"
          value={kpis.critical}
          delta="Below 50% threshold"
          deltaTone="danger"
        />
      </div>

      {kpis.critical > 0 ? (
        <AlertBanner type="error">
          🔴 <strong>CRITICAL STOCK:</strong> {kpis.criticalNames.join(', ')} — reorder immediately.
        </AlertBanner>
      ) : kpis.low > 0 ? (
        <AlertBanner type="warning">
          🟡 <strong>LOW STOCK:</strong> {kpis.lowNames.join(', ')} — approaching reorder threshold.
        </AlertBanner>
      ) : (
        <AlertBanner type="success">
          🟢 All reagents are within acceptable stock levels.
        </AlertBanner>
      )}

      {statusMessage && <AlertBanner type={statusMessage.type}>{statusMessage.text}</AlertBanner>}

      <div className="tabs-bar">
        {[
          ['inventory', '📋 Inventory'],
          ['add', '➕ Add / Edit Reagent'],
          ['usage', '🧪 Log Usage'],
          ['log', '📜 Usage Log'],
          ['export', '⬇️ Export'],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={`tab-btn ${activeTab === id ? 'is-active' : ''}`}
            onClick={() => setActiveTab(id)}
          >
            {label}
          </button>
        ))}
      </div>

      {activeTab === 'inventory' && (
        <div className="page-stack">
          <div className="card">
            <h3 className="card-title">Current Stock Levels</h3>
            <DataTable columns={invColumns} rows={inventoryDisplay} maxHeight={380} />
          </div>
          <div className="card">
            <h3 className="card-title">Stock Level Visualisation</h3>
            <StockLevelChart stock={stock} />
          </div>
        </div>
      )}

      {activeTab === 'add' && (
        <div className="page-stack">
          <form className="card page-stack" onSubmit={handleAddReagent}>
            <h3 className="card-title">Add a New Reagent to Stock</h3>
            <div className="form-field">
              <label className="field-label" htmlFor="sm-db-pick">
                Pick from ingredient library (optional)
              </label>
              <select
                id="sm-db-pick"
                className="select-input"
                value={dbPick}
                onChange={(e) => handleDbPickChange(e.target.value)}
              >
                <option value={OTHER_OPTION}>{OTHER_OPTION}</option>
                {ingredients.map((r) => (
                  <option key={r.name} value={r.name}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="form-grid-2">
              <div className="form-field">
                <label className="field-label" htmlFor="sm-rname">Reagent name *</label>
                <input
                  id="sm-rname"
                  type="text"
                  className="text-input"
                  value={rName}
                  onChange={(e) => setRName(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-runit">Unit</label>
                <select
                  id="sm-runit"
                  className="select-input"
                  value={rUnit}
                  onChange={(e) => setRUnit(e.target.value)}
                >
                  {UNITS.map((u) => (
                    <option key={u} value={u}>{u}</option>
                  ))}
                </select>
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-rstock">Current quantity *</label>
                <input
                  id="sm-rstock"
                  type="number"
                  min="0"
                  step="1"
                  className="text-input"
                  value={rStock}
                  onChange={(e) => setRStock(Math.max(0, Number(e.target.value)))}
                />
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-rthresh">Reorder threshold *</label>
                <input
                  id="sm-rthresh"
                  type="number"
                  min="0"
                  step="1"
                  className="text-input"
                  value={rThreshold}
                  onChange={(e) => setRThreshold(Math.max(0, Number(e.target.value)))}
                />
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-rloc">Storage location</label>
                <input
                  id="sm-rloc"
                  type="text"
                  className="text-input"
                  placeholder="e.g. Fridge 2, Shelf C3"
                  value={rLocation}
                  onChange={(e) => setRLocation(e.target.value)}
                />
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-rlot">Lot number</label>
                <input
                  id="sm-rlot"
                  type="text"
                  className="text-input"
                  placeholder="e.g. LOT-2024-008"
                  value={rLot}
                  onChange={(e) => setRLot(e.target.value)}
                />
              </div>
            </div>

            <div className="form-field">
              <label className="field-label" htmlFor="sm-rexp">Expiry date</label>
              <input
                id="sm-rexp"
                type="text"
                className="text-input"
                placeholder="YYYY-MM-DD"
                value={rExpiry}
                onChange={(e) => setRExpiry(e.target.value)}
              />
            </div>

            <div>
              <button type="submit" className="btn btn-primary">
                ➕ Add to inventory
              </button>
            </div>
          </form>

          {stock.length > 0 && (
            <div className="card page-stack">
              <h3 className="card-title">Remove a Reagent</h3>
              <div className="form-grid-2">
                <select
                  id="sm-remove-sel"
                  aria-label="Reagent to remove"
                  className="select-input"
                  value={removeName}
                  onChange={(e) => setRemoveName(e.target.value)}
                >
                  {stock.map((s) => (
                    <option key={s.name} value={s.name}>
                      {s.name}
                    </option>
                  ))}
                </select>
                <div>
                  <button
                    type="button"
                    className="btn btn-danger-outline"
                    onClick={handleRemoveReagent}
                  >
                    🗑️ Remove from inventory
                  </button>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {activeTab === 'usage' && (
        <div className="card page-stack">
          <h3 className="card-title">Record Reagent Usage</h3>
          <p className="caption-muted">Deduct a used quantity from the current stock.</p>
          {stock.length === 0 ? (
            <AlertBanner type="info">
              No reagents in inventory yet. Add some in the <strong>Add / Edit Reagent</strong> tab.
            </AlertBanner>
          ) : (
            <form className="page-stack" onSubmit={handleLogUsage}>
              <div className="form-grid-2">
                <div className="form-field">
                  <label className="field-label" htmlFor="sm-use-sel">Reagent used</label>
                  <select
                    id="sm-use-sel"
                    className="select-input"
                    value={uName}
                    onChange={(e) => setUName(e.target.value)}
                  >
                    {stock.map((s) => (
                      <option key={s.name} value={s.name}>
                        {s.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div className="form-field">
                  <label className="field-label" htmlFor="sm-use-unit">Unit (auto)</label>
                  <input
                    id="sm-use-unit"
                    type="text"
                    className="text-input"
                    value={selectedUnitForUsage}
                    disabled
                  />
                </div>
                <div className="form-field">
                  <label className="field-label" htmlFor="sm-use-amt">
                    Amount used ({selectedUnitForUsage})
                  </label>
                  <input
                    id="sm-use-amt"
                    type="number"
                    min="0.01"
                    step="0.01"
                    className="text-input"
                    value={uAmount}
                    onChange={(e) => setUAmount(Math.max(0.01, Number(e.target.value) || 0.01))}
                  />
                </div>
                <div className="form-field">
                  <label className="field-label" htmlFor="sm-use-user">Operator / User</label>
                  <input
                    id="sm-use-user"
                    type="text"
                    className="text-input"
                    placeholder="Your name or initials"
                    value={uUser}
                    onChange={(e) => setUUser(e.target.value)}
                  />
                </div>
              </div>
              <div className="form-field">
                <label className="field-label" htmlFor="sm-use-note">Notes / Experiment reference</label>
                <textarea
                  id="sm-use-note"
                  rows={3}
                  className="text-input"
                  placeholder="e.g. PCR run #42, Batch 007…"
                  value={uNote}
                  onChange={(e) => setUNote(e.target.value)}
                />
              </div>
              <div>
                <button type="submit" className="btn btn-primary">
                  📥 Log usage
                </button>
              </div>
            </form>
          )}
        </div>
      )}

      {activeTab === 'log' && (
        <div className="page-stack">
          <div className="card">
            <h3 className="card-title">Usage History</h3>
            {usageLog.length === 0 ? (
              <AlertBanner type="info">
                No usage recorded yet. Log usage in the <strong>Log Usage</strong> tab.
              </AlertBanner>
            ) : (
              <>
                <DataTable columns={logColumns} rows={[...usageLog].reverse()} maxHeight={350} />
                <div className="divider" />
                <h4 className="card-title">Consumption by Reagent</h4>
                <SimpleBarChart
                  data={usageSummary}
                  xKey="name"
                  yKey="totalUsed"
                  defaultColor="#2c4a8c"
                  angleLabels
                  yTitle="Total Consumed"
                  height={280}
                />
                <div className="divider" />
                <button type="button" className="btn btn-danger-outline" onClick={handleClearLog}>
                  🗑️ Clear usage log
                </button>
              </>
            )}
          </div>
        </div>
      )}

      {activeTab === 'export' && (
        <div className="card page-stack">
          <h3 className="card-title">Export Stock Data</h3>
          <div className="button-row">
            {stock.length > 0 && (
              <button type="button" className="btn btn-primary" onClick={handleExportInventoryCsv}>
                ⬇️ Download inventory as CSV
              </button>
            )}
            {usageLog.length > 0 && (
              <button type="button" className="btn btn-secondary" onClick={handleExportUsageCsv}>
                ⬇️ Download usage log as CSV
              </button>
            )}
          </div>
          <div className="divider" />
          <h3 className="card-title">Full Stock Report (TXT)</h3>
          {stock.length > 0 ? (
            <div>
              <button type="button" className="btn btn-secondary" onClick={handleExportTxt}>
                ⬇️ Download full report as TXT
              </button>
            </div>
          ) : (
            <AlertBanner type="info">Add reagents to inventory to enable report export.</AlertBanner>
          )}
        </div>
      )}
    </div>
  );
}
