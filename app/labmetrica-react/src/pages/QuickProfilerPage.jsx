import React, { useState, useMemo } from 'react';
import { HAZARD_CONFIG, USAGE_MAP, HANDLING_TIPS } from '../data/chemistryData';
import { formatNumber } from '../utils/calculations';
import { AlertBanner, HazardPill } from '../components/Common';

export function QuickProfilerPage({ ingredients }) {
  const [query, setQuery] = useState('');

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return [];
    return ingredients.filter((item) =>
      String(item.name || '').toLowerCase().includes(q)
    );
  }, [ingredients, query]);

  return (
    <div className="page-stack">
      <div className="page-header">
        <h1>🔬 What Am I Working With?</h1>
        <p className="page-subtitle">
          Type any ingredient name and get an instant safety profile.
        </p>
      </div>

      <input
        type="search"
        className="text-input search-input-lg"
        placeholder="e.g. Ethanol, Sodium Azide, Chloroform..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />

      {!query.trim() ? (
        <div className="empty-hero">
          <div className="empty-hero-icon">🔬</div>
          <div className="empty-hero-title">Type an ingredient above</div>
          <div className="empty-hero-sub">
            Get an instant profile — what it is, what it does, hazard level, pH, mol. weight,
            structure image, and a handling tip.
          </div>
        </div>
      ) : matches.length === 0 ? (
        <div className="page-stack">
          <AlertBanner type="error">
            ❌ No ingredient found matching <strong>&lsquo;{query}&rsquo;</strong>. Try a different
            name or check spelling.
          </AlertBanner>
          <p className="caption-muted">
            Tip: Try searching part of the name, e.g. &lsquo;sodium&rsquo; instead of &lsquo;Sodium
            Chloride&rsquo;
          </p>
        </div>
      ) : (
        <div className="page-stack">
          {matches.map((row) => {
            const cfg = HAZARD_CONFIG[row.hazard] || HAZARD_CONFIG.UNKNOWN;
            const usage =
              USAGE_MAP[String(row.name || '').toLowerCase()] ||
              'No usage description available for this compound.';
            const tip = HANDLING_TIPS[row.hazard] || 'No handling tip available.';
            const cas = String(row.cas || '').trim();
            const imageUrl =
              cas && cas !== 'N/A'
                ? `https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/${encodeURIComponent(
                    cas
                  )}/PNG`
                : null;

            return (
              <div
                key={row.name}
                className="profiler-card"
                style={{
                  backgroundColor: cfg.bg,
                  borderLeftColor: cfg.color,
                }}
              >
                <div className="profiler-top">
                  <div className="profiler-title-wrap">
                    <span className="profiler-name">{row.name}</span>
                    <span className="profiler-formula">{row.formula}</span>
                  </div>
                  {imageUrl && (
                    <img
                      src={imageUrl}
                      alt={`${row.name} structure`}
                      className="profiler-img"
                      style={{ borderColor: `${cfg.color}44` }}
                      onError={(e) => {
                        e.currentTarget.style.display = 'none';
                      }}
                    />
                  )}
                  <HazardPill hazard={row.hazard} />
                </div>

                <hr className="profiler-divider" style={{ borderColor: `${cfg.color}33` }} />

                <div className="profiler-grid">
                  <div>
                    <span className="profiler-label">🧪 Mol. Weight</span>
                    <span>{formatNumber(row.mw, 2)} g/mol</span>
                  </div>
                  <div>
                    <span className="profiler-label">⚗️ pH</span>
                    <span>{row.ph}</span>
                  </div>
                  <div>
                    <span className="profiler-label">📦 Purity</span>
                    <span>{row.purity}%</span>
                  </div>
                  <div>
                    <span className="profiler-label">🔖 CAS</span>
                    <span>{row.cas}</span>
                  </div>
                  <div className="profiler-span-2">
                    <span className="profiler-label">🔬 Used for</span>
                    <span>{usage}</span>
                  </div>
                  <div className="profiler-span-2">
                    <span className="profiler-label">🛡️ Handling</span>
                    <span>{tip}</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
