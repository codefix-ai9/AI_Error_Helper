import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { ResultPanel } from '../components/ResultPanel';

// Mock clipboard and export utilities
vi.mock('../utils/clipboard', () => ({
  copyToClipboard: vi.fn().mockResolvedValue(true)
}));
vi.mock('../utils/export', () => ({
  exportAsJSON: vi.fn(),
  exportAsPlainText: vi.fn()
}));

import { copyToClipboard } from '../utils/clipboard';
import { exportAsJSON, exportAsPlainText } from '../utils/export';

const mockResult = {
  analysis_id: 'test-uuid',
  created_at: '2026-09-20T10:00:00Z',
  language: 'python',
  error_type: 'Name / Reference',
  severity: 'HIGH',
  location: { line: 8, column: 12, end_line: null },
  summary: "Name 'total' is used on line 8 but never defined.",
  explanation: 'The variable total is referenced before being assigned.',
  probable_cause: 'Variable used before assignment.',
  affected_code: 'print(total)',
  corrected_code: 'total = 0\nprint(total)',
  correction_diff: {
    changed_lines_before: ['print(total)'],
    changed_lines_after: ['total = 0', 'print(total)'],
    unified: '- print(total)\n+ total = 0\n+ print(total)'
  },
  debugging_steps: [
    'Check where total is first used.',
    'Verify total is defined before usage.',
    'Move definition above usage.'
  ],
  prevention_tip: 'Always define variables before using them.',
  key_concept: 'variable scope',
  confidence: 0.85,
  confidence_basis: ['parser-confirmed', 'error text agrees with source'],
  uncertainty_note: 'High confidence from static analysis.',
  static_findings: [
    {
      rule_id: 'PY-NAME-001',
      category: 'Name / Reference',
      evidence_level: 'PATTERN',
      source: 'rule',
      message: "Name 'total' is used on line 8 but never defined.",
      location: { line: 8, column: 12 },
      snippet: 'print(total)',
      concept: 'variable scope'
    }
  ],
  ai_suggestions: [
    { kind: 'explanation', text: 'The NameError occurs because...', provenance: 'ai' }
  ],
  verification: {
    corrected_code_parses: true,
    original_finding_resolved: true,
    note: 'Passes syntax/static re-check. This is NOT proof of correct behavior.'
  },
  provenance: {
    error_type: 'static',
    severity: 'static',
    location: 'static',
    explanation: 'ai',
    corrected_code: 'ai',
    debugging_steps: 'ai',
    prevention_tip: 'ai'
  },
  ai_status: 'ok',
  analysis_metadata: {
    analysis_mode: 'hybrid',
    pipeline_version: '1.0',
    prompt_version: 'v1',
    provider: 'mock',
    model: 'canned',
    ai_latency_ms: 42,
    analyzers_run: ['python-parser', 'rule-engine'],
    analyzer_errors: [],
    warnings: [],
    history_saved: true
  }
};

describe('ResultPanel', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders provenance badges for static and AI sections', () => {
    render(<ResultPanel result={mockResult} />);
    // Static facts section
    expect(screen.getByText('Detected by Static Analysis (Authoritative Facts)')).toBeDefined();
    // AI explanation section
    expect(screen.getByText('Educational Explanation')).toBeDefined();
  });

  it('renders chips with correct values', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('Name / Reference')).toBeDefined();
    expect(screen.getByText('HIGH')).toBeDefined();
    expect(screen.getAllByText(/Line 8/).length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('85%')).toBeDefined();
  });

  it('renders static findings with rule IDs and evidence level', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('[PY-NAME-001]')).toBeDefined();
    expect(screen.getByText('Evidence: PATTERN')).toBeDefined();
    expect(screen.getAllByText("Name 'total' is used on line 8 but never defined.").length).toBeGreaterThanOrEqual(1);
  });

  it('renders debugging steps as ordered list', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('Check where total is first used.')).toBeDefined();
    expect(screen.getByText('Move definition above usage.')).toBeDefined();
  });

  it('renders verification card with pass status', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText(/Passes static re-check/)).toBeDefined();
    expect(screen.getByText(/NOT proof of correct behavior/)).toBeDefined();
  });

  it('renders prevention tip and key concept', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('Always define variables before using them.')).toBeDefined();
    expect(screen.getByText('variable scope')).toBeDefined();
  });

  it('renders MOCK MODE badge when ai_status is mock', () => {
    const mockModeResult = { ...mockResult, ai_status: 'mock' };
    render(<ResultPanel result={mockModeResult} />);
    expect(screen.getByText(/MOCK MODE/)).toBeDefined();
  });

  it('shows AI-unavailable banner when ai_status is disabled', () => {
    const disabledResult = { ...mockResult, ai_status: 'disabled' };
    render(<ResultPanel result={disabledResult} />);
    const banner = document.querySelector('.ai-unavailable-banner');
    expect(banner).not.toBeNull();
    expect(screen.getByText('Analysis Mode: Local Static Analysis')).toBeDefined();
    expect(
      screen.getByText(
        'The system is currently using its local analysis engine to identify programming errors, explain possible causes, and suggest corrections. AI-powered assistance is temporarily unavailable.'
      )
    ).toBeDefined();
  });

  it('calls copy to clipboard when Copy button clicked', async () => {
    render(<ResultPanel result={mockResult} />);
    const copyBtn = screen.getByText('📋 Copy');
    await fireEvent.click(copyBtn);
    expect(copyToClipboard).toHaveBeenCalled();
  });

  it('calls exportAsJSON when Export JSON clicked', () => {
    render(<ResultPanel result={mockResult} />);
    const jsonBtn = screen.getByText('💾 Export JSON');
    fireEvent.click(jsonBtn);
    expect(exportAsJSON).toHaveBeenCalledWith(mockResult);
  });

  it('calls exportAsPlainText when Export Text clicked', () => {
    render(<ResultPanel result={mockResult} />);
    const textBtn = screen.getByText('📄 Export Text');
    fireEvent.click(textBtn);
    expect(exportAsPlainText).toHaveBeenCalledWith(mockResult);
  });

  it('renders metadata footer with correct pipeline info', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('hybrid')).toBeDefined();
    expect(screen.getByText('42ms')).toBeDefined();
    expect(screen.getByText('v1.0')).toBeDefined();
  });

  it('does not render when result is null', () => {
    const { container } = render(<ResultPanel result={null} />);
    expect(container.innerHTML).toBe('');
  });

  it('renders confidence basis pills', () => {
    render(<ResultPanel result={mockResult} />);
    expect(screen.getByText('parser-confirmed')).toBeDefined();
    expect(screen.getByText('error text agrees with source')).toBeDefined();
  });

  it('renders close button when onClose provided', () => {
    const onClose = vi.fn();
    render(<ResultPanel result={mockResult} onClose={onClose} />);
    const closeBtn = screen.getByLabelText('Close results');
    fireEvent.click(closeBtn);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders STATIC ANALYSIS MODE badge when in static_only mode', () => {
    const staticResult = {
      ...mockResult,
      ai_status: 'unavailable',
      analysis_metadata: {
        ...mockResult.analysis_metadata,
        analysis_mode: 'static_only',
        configured_provider: 'openai',
        actual_provider: 'Static Analysis Engine'
      }
    };
    render(<ResultPanel result={staticResult} />);
    expect(screen.getByTestId('badge-static-mode')).toBeDefined();
    expect(screen.getByText('🔒 STATIC ANALYSIS MODE')).toBeDefined();
    expect(screen.getByText('Configured Provider:')).toBeDefined();
    expect(screen.getAllByText('openai').length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText('Static Analysis Engine')).toBeDefined();
  });

  it('renders clean fallback banner and hides raw technical provider errors when credits or AI are unavailable', () => {
    const quotaResult = {
      ...mockResult,
      ai_status: 'unavailable',
      analysis_metadata: {
        ...mockResult.analysis_metadata,
        analysis_mode: 'static_only',
        configured_provider: 'openai',
        warnings: [
          'RateLimitError: Quota or credit balance exhausted for AI provider. Local static analysis fallback active.',
          'sk-proj-testkey123456789'
        ]
      }
    };
    render(<ResultPanel result={quotaResult} />);
    expect(screen.getByText('Analysis Mode: Local Static Analysis')).toBeDefined();
    expect(
      screen.getByText(
        'The system is currently using its local analysis engine to identify programming errors, explain possible causes, and suggest corrections. AI-powered assistance is temporarily unavailable.'
      )
    ).toBeDefined();

    // Verify technical provider errors and quota text are not shown in banner or dashboard
    expect(screen.queryByText(/RateLimitError/)).toBeNull();
    expect(screen.queryByText(/Quota or credit balance exhausted/)).toBeNull();
    expect(screen.queryByText(/sk-proj-testkey/)).toBeNull();
    expect(screen.queryByText(/Provider note:/)).toBeNull();
  });

  it('renders fragment correction heading and badge for snippet suggestions', () => {
    const fragmentResult = {
      ...mockResult,
      correction_scope: 'fragment',
      affected_code: 'print(total)',
      corrected_code: 'print(total_count)'
    };
    render(<ResultPanel result={fragmentResult} />);
    expect(screen.getByText('Suggested Code Fragment (Single-Line / Snippet)')).toBeDefined();
    expect(screen.getByText('FRAGMENT SUGGESTION')).toBeDefined();
  });

  it('renders full program correction heading and badge for complete programs', () => {
    const fullResult = {
      ...mockResult,
      correction_scope: 'full_program',
      source_code: 'x = 1\ny = 2\n',
      corrected_code: 'x = 1\ny = 3\n'
    };
    render(<ResultPanel result={fullResult} />);
    expect(screen.getByText('Suggested Complete Program')).toBeDefined();
    expect(screen.getByText('FULL PROGRAM')).toBeDefined();
  });

  it('renders syntax unverified status card when verification fails', () => {
    const unverifiedResult = {
      ...mockResult,
      verification: {
        corrected_code_parses: false,
        original_finding_resolved: false,
        note: 'Suggestion requires review: Syntax validation could not be confirmed.'
      }
    };
    render(<ResultPanel result={unverifiedResult} />);
    expect(screen.getByText(/Suggestion Requires Review: Syntax check unverified/)).toBeDefined();
    expect(screen.getByText('Suggestion requires review: Syntax validation could not be confirmed.')).toBeDefined();
  });
});
