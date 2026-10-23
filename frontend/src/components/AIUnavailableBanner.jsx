import React from 'react';

/**
 * Banner shown when AI status is disabled, unavailable, timeout, or invalid_response.
 * Displays the §7.7 banner text and provider error detail when available.
 * @param {{ aiStatus: string, provider?: string, warnings?: string[] }} props
 */
export function AIUnavailableBanner({ aiStatus, provider, warnings = [] }) {
  const isFallback = ['disabled', 'unavailable', 'timeout', 'invalid_response'].includes(aiStatus);

  if (!isFallback) return null;

  const detailMessage = Array.isArray(warnings) && warnings.length > 0 ? warnings[0] : null;

  return (
    <div className="ai-unavailable-banner" role="status" aria-live="polite">
      <span className="banner-icon" aria-hidden="true">⚠️</span>
      <div className="banner-content">
        <strong className="banner-title">
          AI explanation is unavailable. Showing deterministic static analysis findings only.
        </strong>
        <span className="banner-subtitle">
          (Reason: Provider status is <code>{aiStatus}</code>{provider ? ` [${provider}]` : ''}. Core static analysis and compiler findings remain 100% active.)
        </span>
        {detailMessage && (
          <div className="banner-detail" style={{ marginTop: '0.4rem', fontSize: '0.85rem', color: '#ffb3ba', wordBreak: 'break-word' }}>
            Provider error: {detailMessage}
          </div>
        )}
      </div>
    </div>
  );
}
