import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { AIUnavailableBanner } from '../components/AIUnavailableBanner';

describe('AIUnavailableBanner', () => {
  const fallbackStatuses = ['disabled', 'unavailable', 'timeout', 'invalid_response'];

  it.each(fallbackStatuses)(
    'renders blue info banner with required heading and message for status "%s"',
    (status) => {
      render(
        <AIUnavailableBanner
          aiStatus={status}
          provider="openai"
          configuredProvider="openai"
          warnings={['Some internal warning']}
        />
      );

      // Verify container and accessibility attributes
      const banner = document.querySelector('.ai-unavailable-banner');
      expect(banner).not.toBeNull();
      expect(banner.getAttribute('role')).toBe('status');
      expect(banner.getAttribute('aria-live')).toBe('polite');

      // Verify exact heading (Requirement 2)
      expect(screen.getByText('Analysis Mode: Local Static Analysis')).toBeDefined();

      // Verify exact message (Requirement 3)
      expect(
        screen.getByText(
          'The system is currently using its local analysis engine to identify programming errors, explain possible causes, and suggest corrections. AI-powered assistance is temporarily unavailable.'
        )
      ).toBeDefined();

      // Verify info icon
      expect(screen.getByText('ℹ️')).toBeDefined();
    }
  );

  it('does not render when aiStatus is "ok"', () => {
    const { container } = render(
      <AIUnavailableBanner aiStatus="ok" provider="openai" configuredProvider="openai" />
    );
    expect(container.firstChild).toBeNull();
  });

  it('does not render when aiStatus is "mock"', () => {
    const { container } = render(
      <AIUnavailableBanner aiStatus="mock" provider="mock" configuredProvider="mock" />
    );
    expect(container.firstChild).toBeNull();
  });

  it('does not display raw provider errors, quota messages, API keys, or technical details', () => {
    const sensitiveWarnings = [
      'RateLimitError: 429 You exceeded your current quota, please check your plan and billing details.',
      'API key: sk-proj-1234567890abcdef',
      'Traceback (most recent call last): ConnectionError: Failed to establish a new connection'
    ];

    render(
      <AIUnavailableBanner
        aiStatus="unavailable"
        provider="google_gemini"
        configuredProvider="google_gemini"
        warnings={sensitiveWarnings}
      />
    );

    // Verify heading and text are present
    expect(screen.getByText('Analysis Mode: Local Static Analysis')).toBeDefined();

    // Verify technical details, quota messages, and keys are NOT present
    expect(screen.queryByText(/RateLimitError/)).toBeNull();
    expect(screen.queryByText(/429/)).toBeNull();
    expect(screen.queryByText(/quota/i)).toBeNull();
    expect(screen.queryByText(/billing/i)).toBeNull();
    expect(screen.queryByText(/sk-proj/)).toBeNull();
    expect(screen.queryByText(/ConnectionError/)).toBeNull();
    expect(screen.queryByText(/Provider note:/)).toBeNull();
    expect(screen.queryByText(/google_gemini/)).toBeNull();
  });
});
