import React from 'react';

/**
 * Compact, professional blue information banner shown when AI status is
 * disabled, unavailable, timeout, or invalid_response.
 * Displays local static analysis mode without exposing raw technical errors.
 *
 * @param {{ aiStatus: string, provider?: string, configuredProvider?: string, warnings?: string[] }} props
 */
export function AIUnavailableBanner({ aiStatus, provider, configuredProvider, warnings = [] }) {
  const isFallback = ['disabled', 'unavailable', 'timeout', 'invalid_response'].includes(aiStatus);

  if (!isFallback) return null;

  return (
    <div className="ai-unavailable-banner" role="status" aria-live="polite">
      <span className="banner-icon" aria-hidden="true">ℹ️</span>
      <div className="banner-content">
        <strong className="banner-title">Analysis Mode: Local Static Analysis</strong>
        <p className="banner-message">
          The system is currently using its local analysis engine to identify programming errors, explain possible causes, and suggest corrections. AI-powered assistance is temporarily unavailable.
        </p>
      </div>
    </div>
  );
}
