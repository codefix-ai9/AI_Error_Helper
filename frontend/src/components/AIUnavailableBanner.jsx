import React from 'react';

/**
 * Banner shown when AI status is disabled, unavailable, timeout, or invalid_response.
 * Displays §7.7 banner text, clear quota exhaustion messaging, and configured provider status.
 * @param {{ aiStatus: string, provider?: string, configuredProvider?: string, warnings?: string[] }} props
 */
export function AIUnavailableBanner({ aiStatus, provider, configuredProvider, warnings = [] }) {
  const isFallback = ['disabled', 'unavailable', 'timeout', 'invalid_response'].includes(aiStatus);

  if (!isFallback) return null;

  const detailMessage = Array.isArray(warnings) && warnings.length > 0 ? warnings[0] : null;
  const isQuotaExhausted = Boolean(
    detailMessage && /quota|credit|balance|billing|exhausted|429/i.test(detailMessage)
  );
  const activeProvider = configuredProvider || provider;

  return (
    <div className="ai-unavailable-banner" role="status" aria-live="polite">
      <span className="banner-icon" aria-hidden="true">⚠️</span>
      <div className="banner-content">
        <strong className="banner-title">
          {isQuotaExhausted
            ? 'AI assistance is unavailable due to exhausted provider quota/credits. Local static analysis is being used.'
            : 'AI explanation is unavailable. Showing deterministic static analysis findings only.'}
        </strong>
        <span className="banner-subtitle">
          (Configured provider: <code>{activeProvider || 'AI Provider'}</code> &bull; Status: <code>{aiStatus}</code>. Core static analysis and compiler findings remain 100% active.)
        </span>
        {detailMessage && (
          <div className="banner-detail" style={{ marginTop: '0.4rem', fontSize: '0.85rem', color: '#ffb3ba', wordBreak: 'break-word' }}>
            Provider note: {detailMessage}
          </div>
        )}
      </div>
    </div>
  );
}
