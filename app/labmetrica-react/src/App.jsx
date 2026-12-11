import React, { useState, useEffect, useCallback } from 'react';
import { NAV_PAGES, ADMIN_ONLY_PAGES } from './data/chemistryData';

const PAGE_TO_SLUG = Object.fromEntries(
  NAV_PAGES.map((p) => [p, p.toLowerCase().replace(/\s+/g, '-')])
);
const SLUG_TO_PAGE = Object.fromEntries(
  NAV_PAGES.map((p) => [p.toLowerCase().replace(/\s+/g, '-'), p])
);

function parseHashRoute() {
  const raw = (window.location.hash || '').replace(/^#\/?/, '').trim().toLowerCase();
  if (!raw) return { page: 'Overview', notFound: false };
  const matched = SLUG_TO_PAGE[raw];
  if (matched) return { page: matched, notFound: false };
  return { page: null, notFound: true, slug: raw };
}
import {
  getAuthConfig,
  getSession,
  loginWithEmail,
  logoutSession,
  fetchIngredients,
} from './services/api';
import { AlertBanner } from './components/Common';
import { LoginPage } from './pages/LoginPage';
import { OverviewPage } from './pages/OverviewPage';
import { IngredientsPage } from './pages/IngredientsPage';
import { FormulationPage } from './pages/FormulationPage';
import { AnalysisPage } from './pages/AnalysisPage';
import { DatasetsPage } from './pages/DatasetsPage';
import { QuickProfilerPage } from './pages/QuickProfilerPage';
import { RiskHeatmapPage } from './pages/RiskHeatmapPage';
import { ReactionPredictorPage } from './pages/ReactionPredictorPage';
import { LabWorkflowPage } from './pages/LabWorkflowPage';
import { StockManagerPage } from './pages/StockManagerPage';
import { SolubilityPage } from './pages/SolubilityPage';
import { DilutionPage } from './pages/DilutionPage';
import { BufferPage } from './pages/BufferPage';

export default function App() {
  const [authReady, setAuthReady] = useState(false);
  const [user, setUser] = useState(null);
  const [googleOAuthConfigured, setGoogleOAuthConfigured] = useState(false);
  const [authError, setAuthError] = useState('');

  const [ingredients, setIngredients] = useState([]);
  const [backendOnline, setBackendOnline] = useState(false);
  const initialRoute = parseHashRoute();
  const [activePage, setActivePage] = useState(initialRoute.page || 'Overview');
  const [routeNotFound, setRouteNotFound] = useState(initialRoute.notFound);
  const [formulation, setFormulation] = useState([]);
  const [quickActionInfo, setQuickActionInfo] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navigateToPage = useCallback((page) => {
    const slug = PAGE_TO_SLUG[page] || 'overview';
    const nextHash = `#/${slug}`;
    if (window.location.hash !== nextHash) {
      window.location.hash = nextHash;
    }
    setActivePage(page);
    setRouteNotFound(false);
    setMobileMenuOpen(false);
  }, []);

  useEffect(() => {
    const onHashChange = () => {
      const parsed = parseHashRoute();
      if (parsed.notFound) {
        setRouteNotFound(true);
      } else {
        setActivePage(parsed.page);
        setRouteNotFound(false);
      }
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, []);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get('auth_error') === 'unauthorized') {
      setAuthError("Your account doesn't have access to this app.");
    }

    Promise.all([getAuthConfig(), getSession(), fetchIngredients()])
      .then(([cfg, sess, ingData]) => {
        setGoogleOAuthConfigured(Boolean(cfg.googleOAuthConfigured));
        if (sess.authenticated) setUser(sess.user);
        setIngredients(ingData.ingredients || []);
        setBackendOnline(Boolean(ingData.backendOnline));
        setAuthReady(true);
      })
      .catch((err) => {
        setAuthError(err.message || 'Backend API unavailable.');
        setBackendOnline(false);
        setAuthReady(true);
      });
  }, []);

  const handleLogin = async (email) => {
    const data = await loginWithEmail(email);
    setUser(data.user);
    setAuthError('');
  };

  const handleLogout = async () => {
    await logoutSession();
    setUser(null);
  };

  if (!authReady) {
    return (
      <div className="loading-shell">
        <div className="loading-spinner" />
        <span>Loading Labmetrica…</span>
      </div>
    );
  }

  if (!user) {
    return (
      <LoginPage
        googleOAuthConfigured={googleOAuthConfigured}
        initialError={authError}
        onLogin={handleLogin}
      />
    );
  }

  const renderPage = () => {
    if (routeNotFound) {
      return (
        <div className="page-stack">
          <div className="page-header">
            <h1>Page Not Found</h1>
            <p className="page-subtitle">The requested route does not exist in Labmetrica.</p>
          </div>
          <AlertBanner type="warning">
            Unknown route requested. Select a module from the sidebar or return to Overview.
          </AlertBanner>
          <div>
            <button
              type="button"
              className="btn btn-primary"
              onClick={() => navigateToPage('Overview')}
            >
              Return to Overview
            </button>
          </div>
        </div>
      );
    }
    switch (activePage) {
      case 'Overview':
        return <OverviewPage ingredients={ingredients} />;
      case 'Ingredients':
        return <IngredientsPage ingredients={ingredients} />;
      case 'Formulation Builder':
        return (
          <FormulationPage
            ingredients={ingredients}
            formulation={formulation}
            setFormulation={setFormulation}
          />
        );
      case 'Analysis':
        return <AnalysisPage ingredients={ingredients} />;
      case 'Datasets':
        return (
          <DatasetsPage
            ingredients={ingredients}
            onIngredientsUpdated={(updated) => setIngredients(updated)}
          />
        );
      case 'Quick Profiler':
        return <QuickProfilerPage ingredients={ingredients} />;
      case 'Risk Heatmap':
        return <RiskHeatmapPage ingredients={ingredients} />;
      case 'Reaction Predictor':
        return <ReactionPredictorPage ingredients={ingredients} />;
      case 'Lab Workflow':
        return <LabWorkflowPage ingredients={ingredients} />;
      case 'Stock Manager':
        return <StockManagerPage ingredients={ingredients} />;
      case 'Solubility Calculator':
        return <SolubilityPage ingredients={ingredients} />;
      case 'Dilution Calculator':
        return <DilutionPage />;
      case 'Buffer Calculator':
        return <BufferPage />;
      default:
        return <OverviewPage ingredients={ingredients} />;
    }
  };

  return (
    <div className="app-shell">
      <header className="mobile-topbar">
        <button
          type="button"
          className="hamburger-btn"
          aria-label="Toggle navigation"
          onClick={() => setMobileMenuOpen((v) => !v)}
        >
          ☰
        </button>
        <span className="mobile-brand">🧬 LABMETRICA</span>
        <span className="mobile-page-name">{activePage}</span>
      </header>

      <aside className={`sidebar ${mobileMenuOpen ? 'is-open' : ''}`}>
        <div className="sidebar-brand">
          <div className="sidebar-title">🧬 LABMETRICA</div>
          <div className="sidebar-version">ANALYSER V0.1</div>
        </div>

        <div className="sidebar-divider" />

        <div className="sidebar-section-label">NAVIGATION</div>
        <nav className="sidebar-nav" aria-label="Primary Navigation">
          {NAV_PAGES.map((page) => {
            const isSelected = activePage === page;
            return (
              <button
                key={page}
                type="button"
                data-nav-page={page}
                aria-current={isSelected && !routeNotFound ? 'page' : undefined}
                className={`nav-item ${isSelected && !routeNotFound ? 'is-active' : ''}`}
                onClick={() => navigateToPage(page)}
              >
                <span className="nav-radio">{isSelected ? '●' : '○'}</span>
                <span className="nav-label">{page}</span>
                {ADMIN_ONLY_PAGES.has(page) && user.isAdmin && (
                  <span className="admin-tag">ADMIN</span>
                )}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-divider" />

        <div className="sidebar-section-label">QUICK ACTIONS</div>
        <button
          type="button"
          className="btn btn-secondary btn-full"
          onClick={() => setQuickActionInfo((v) => !v)}
        >
          ＋ Add ingredient
        </button>
        {quickActionInfo && (
          <div className="sidebar-quick-info">
            <AlertBanner type="info">Feature coming soon.</AlertBanner>
          </div>
        )}

        <div className="sidebar-divider" />

        <div className="sidebar-status">
          <div className="status-line">
            <span>STATUS</span>
            <span>{backendOnline ? '🟢 ONLINE' : '🟡 LOCAL MODE'}</span>
          </div>
          <div className="status-line">
            <span>NODE</span>
            <span>BIO-01</span>
          </div>
          <div className="user-box">
            <div className="user-email" title={user.email}>
              {user.email}
            </div>
            <button type="button" className="btn-link" onClick={handleLogout}>
              Log out
            </button>
          </div>
        </div>
      </aside>

      {mobileMenuOpen && (
        <div
          className="sidebar-backdrop"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}

      <main className="main-content">
        <div className="content-container">{renderPage()}</div>
      </main>
    </div>
  );
}
