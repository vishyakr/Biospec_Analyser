import React, { useState } from 'react';
import { ALLOWED_EMAILS } from '../data/chemistryData';
import { getApiUrl } from '../services/api';
import { AlertBanner } from '../components/Common';

export function LoginPage({ googleOAuthConfigured, initialError, onLogin }) {
  const [email, setEmail] = useState('');
  const [error, setError] = useState(initialError || '');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await onLogin(email);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-shell">
      <div className="login-card">
        <div className="login-logo">🧬</div>
        <h1 className="login-title">Labmetrica</h1>
        <p className="login-subtitle">Please sign in to continue.</p>

        {error && <AlertBanner type="error">{error}</AlertBanner>}

        {googleOAuthConfigured && (
          <a href={getApiUrl('/api/auth/google')} className="btn btn-primary btn-full">
            Sign in with Google
          </a>
        )}

        <form className="page-stack" onSubmit={handleSubmit}>
          <div className="form-field">
            <label className="field-label" htmlFor="login-email">
              Authorized Google / Lab Email
            </label>
            <input
              id="login-email"
              type="email"
              required
              className="text-input"
              placeholder="name@example.com"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />
          </div>

          <button type="submit" className="btn btn-primary btn-full" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <div className="quick-login-box">
          <div className="caption-muted">Quick sign-in (allowlisted accounts):</div>
          <div className="quick-login-pills">
            {[...ALLOWED_EMAILS].map((allowed) => (
              <button
                key={allowed}
                type="button"
                className="chip-btn"
                onClick={() => onLogin(allowed).catch((e) => setError(e.message))}
              >
                {allowed}
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
