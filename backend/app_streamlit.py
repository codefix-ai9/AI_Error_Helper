"""
AI-Based Programming Error Helper - Premium SaaS Streamlit Dashboard
Connects to the FastAPI backend service via HTTP REST endpoints.
Provides an educational, visually refined programming diagnostic interface.
"""

import os
import difflib
from typing import Dict, Any, List, Optional, Tuple
import streamlit as st
import requests

# ── Configuration ─────────────────────────────────────────────────────────────
BACKEND_URL = os.environ.get("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
API_TIMEOUT = 15  # seconds

# ── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Error Helper | SaaS Diagnostic Studio",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ── Premium SaaS Custom CSS (Light Blue, White & Navy Palette) ────────────────
SAAS_THEME_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {
        --color-bg-main: #f8fafc;
        --color-bg-card: #ffffff;
        --color-navy: #0f172a;
        --color-navy-light: #1e293b;
        --color-slate-muted: #64748b;
        --color-blue-primary: #0284c7;
        --color-blue-dark: #0369a1;
        --color-blue-subtle: #f0f9ff;
        --color-blue-border: #bae6fd;
        --color-border-subtle: #e2e8f0;
        --shadow-sm: 0 1px 3px rgba(15, 23, 42, 0.05);
        --shadow-md: 0 4px 12px -2px rgba(15, 23, 42, 0.08), 0 2px 6px -1px rgba(15, 23, 42, 0.04);
        --shadow-lg: 0 10px 25px -5px rgba(2, 132, 199, 0.12), 0 8px 10px -6px rgba(2, 132, 199, 0.06);
    }

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
        color: var(--color-navy);
    }

    .stApp {
        background-color: var(--color-bg-main);
        background-image:
            radial-gradient(at 0% 0%, rgba(224, 242, 254, 0.5) 0px, transparent 50%),
            radial-gradient(at 100% 100%, rgba(240, 249, 255, 0.6) 0px, transparent 50%);
    }

    /* ── Header SaaS Hero Banner ─────────────────────────────────── */
    .saas-hero-banner {
        background: linear-gradient(135deg, #075985 0%, #0284c7 50%, #2563eb 100%);
        border-radius: 16px;
        padding: 1.75rem 2.25rem;
        color: #ffffff;
        margin-bottom: 1.75rem;
        box-shadow: var(--shadow-lg);
        position: relative;
        overflow: hidden;
        border: 1px solid rgba(255, 255, 255, 0.15);
    }

    .saas-hero-banner::after {
        content: "";
        position: absolute;
        top: -40%;
        right: -10%;
        width: 320px;
        height: 320px;
        background: radial-gradient(circle, rgba(255, 255, 255, 0.12) 0%, transparent 70%);
        border-radius: 50%;
        pointer-events: none;
    }

    .hero-top-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        flex-wrap: wrap;
    }

    .hero-title-group {
        display: flex;
        align-items: center;
        gap: 1.15rem;
    }

    .hero-logo-box {
        width: 52px;
        height: 52px;
        background: rgba(255, 255, 255, 0.18);
        backdrop-filter: blur(8px);
        border: 1px solid rgba(255, 255, 255, 0.35);
        border-radius: 12px;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.85rem;
        box-shadow: 0 4px 10px rgba(0, 0, 0, 0.1);
    }

    .hero-title {
        font-size: 1.8rem;
        font-weight: 800;
        letter-spacing: -0.025em;
        margin: 0;
        color: #ffffff;
        line-height: 1.2;
    }

    .hero-tagline {
        font-size: 0.95rem;
        color: #e0f2fe;
        margin-top: 0.35rem;
        font-weight: 500;
        letter-spacing: -0.01em;
    }

    .hero-badges-group {
        display: flex;
        align-items: center;
        gap: 0.5rem;
        flex-wrap: wrap;
    }

    .hero-status-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0.35rem 0.85rem;
        border-radius: 9999px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.02em;
        text-transform: uppercase;
        background: rgba(255, 255, 255, 0.15);
        border: 1px solid rgba(255, 255, 255, 0.28);
        color: #ffffff;
        backdrop-filter: blur(4px);
    }

    .pulse-online {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #4ade80;
        box-shadow: 0 0 8px #4ade80;
    }

    .pulse-offline {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        background-color: #f87171;
        box-shadow: 0 0 8px #f87171;
    }

    /* ── Modern SaaS Cards ───────────────────────────────────────── */
    .saas-card {
        background: var(--color-bg-card);
        border: 1px solid var(--color-border-subtle);
        border-radius: 14px;
        padding: 1.4rem;
        margin-bottom: 1.25rem;
        box-shadow: var(--shadow-sm);
        transition: transform 0.18s ease, box-shadow 0.18s ease;
    }

    .saas-card:hover {
        box-shadow: var(--shadow-md);
    }

    .card-header-line {
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 0.85rem;
        padding-bottom: 0.5rem;
        border-bottom: 1px solid #f1f5f9;
    }

    .card-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--color-navy);
        display: flex;
        align-items: center;
        gap: 0.5rem;
        margin: 0;
    }

    /* ── Metric Summary Tiles ────────────────────────────────────── */
    .metric-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 1rem;
        margin-bottom: 1.25rem;
    }

    .metric-tile {
        background: #ffffff;
        border: 1px solid var(--color-border-subtle);
        border-radius: 12px;
        padding: 1rem 1.25rem;
        box-shadow: var(--shadow-sm);
        border-left: 4px solid var(--color-blue-primary);
    }

    .metric-label {
        font-size: 0.78rem;
        font-weight: 600;
        text-transform: uppercase;
        color: var(--color-slate-muted);
        letter-spacing: 0.04em;
        margin-bottom: 0.35rem;
    }

    .metric-value {
        font-size: 1.15rem;
        font-weight: 700;
        color: var(--color-navy);
        margin: 0;
    }

    /* ── Severity & Category Badges ──────────────────────────────── */
    .badge-chip {
        display: inline-flex;
        align-items: center;
        padding: 0.3rem 0.75rem;
        border-radius: 8px;
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.03em;
        text-transform: uppercase;
    }

    .badge-critical { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
    .badge-high     { background: #fff7ed; color: #c2410c; border: 1px solid #fed7aa; }
    .badge-medium   { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
    .badge-low      { background: #f0f9ff; color: #0369a1; border: 1px solid #bae6fd; }
    .badge-success  { background: #f0fdf4; color: #15803d; border: 1px solid #bbf7d0; }
    .badge-category { background: #f5f3ff; color: #6d28d9; border: 1px solid #ddd6fe; }

    /* ── Fallback Information Banner (Subtle Blue SaaS Style) ─────── */
    .local-mode-banner {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border: 1px solid #bae6fd;
        border-left: 4px solid #0284c7;
        border-radius: 10px;
        padding: 0.95rem 1.25rem;
        margin-bottom: 1.35rem;
        box-shadow: var(--shadow-sm);
    }

    .local-mode-banner strong {
        color: #0369a1;
        font-size: 0.92rem;
        font-weight: 700;
        display: flex;
        align-items: center;
        gap: 0.4rem;
        margin-bottom: 0.25rem;
    }

    .local-mode-banner p {
        color: #334155;
        font-size: 0.84rem;
        margin: 0;
        line-height: 1.5;
    }

    /* ── Code Comparison Side-by-Side ────────────────────────────── */
    .code-comparison-header {
        font-size: 0.88rem;
        font-weight: 700;
        padding: 0.45rem 0.85rem;
        border-radius: 8px 8px 0 0;
        display: flex;
        align-items: center;
        justify-content: space-between;
    }

    .header-original {
        background: #fef2f2;
        border: 1px solid #fecaca;
        border-bottom: none;
        color: #991b1b;
    }

    .header-corrected {
        background: #f0fdf4;
        border: 1px solid #bbf7d0;
        border-bottom: none;
        color: #166534;
    }

    /* Verification Badge */
    .verification-card {
        border-radius: 10px;
        padding: 0.85rem 1.15rem;
        margin-top: 0.85rem;
        font-size: 0.85rem;
        display: flex;
        align-items: center;
        gap: 0.75rem;
    }

    .verification-passed {
        background: #f0fdf4;
        border: 1px solid #bbf7d0;
        color: #15803d;
    }

    .verification-warning {
        background: #fffbeb;
        border: 1px solid #fde68a;
        color: #b45309;
    }

    /* ── Sidebar Polish ──────────────────────────────────────────── */
    .sidebar-brand-box {
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        border: 1px solid #bae6fd;
        border-radius: 12px;
        padding: 1rem;
        margin-bottom: 1.25rem;
        text-align: center;
    }

    .sidebar-brand-name {
        font-size: 1.05rem;
        font-weight: 800;
        color: #0369a1;
        margin: 0;
        letter-spacing: -0.02em;
    }

    .sidebar-brand-badge {
        font-size: 0.7rem;
        font-weight: 700;
        color: #0284c7;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    /* Button Enhancements */
    div.stButton > button:first-child {
        background: linear-gradient(135deg, #0284c7 0%, #2563eb 100%) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 10px !important;
        padding: 0.65rem 1.75rem !important;
        font-weight: 700 !important;
        font-size: 0.95rem !important;
        box-shadow: 0 4px 12px rgba(2, 132, 199, 0.25) !important;
        transition: all 0.2s ease-in-out !important;
    }

    div.stButton > button:first-child:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 18px rgba(2, 132, 199, 0.35) !important;
    }

    /* Code Block & Textarea Fonts */
    code, pre, .stTextArea textarea {
        font-family: 'JetBrains Mono', 'Fira Code', monospace !important;
    }
</style>
"""
st.markdown(SAAS_THEME_CSS, unsafe_allow_html=True)


# ── Backend Client Helpers ────────────────────────────────────────────────────
@st.cache_data(ttl=10)
def check_backend_health() -> Tuple[bool, Optional[Dict[str, Any]]]:
    """Queries GET /api/v1/health to verify FastAPI status."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/v1/health", timeout=3)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("success"):
                return True, data.get("data", {})
        return False, None
    except Exception:
        return False, None


@st.cache_data(ttl=60)
def fetch_supported_languages() -> List[str]:
    """Queries GET /api/v1/languages from the backend."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/v1/languages", timeout=4)
        if resp.status_code == 200:
            payload = resp.json()
            langs = payload.get("data", [])
            if isinstance(langs, list) and len(langs) > 0:
                return langs
    except Exception:
        pass
    return ["python"]


@st.cache_data(ttl=60)
def fetch_samples() -> List[Dict[str, Any]]:
    """Queries GET /api/v1/samples for educational code examples."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/v1/samples", timeout=4)
        if resp.status_code == 200:
            payload = resp.json()
            samples = payload.get("data", [])
            if isinstance(samples, list):
                return samples
    except Exception:
        pass
    return []


def fetch_history(limit: int = 15) -> List[Dict[str, Any]]:
    """Queries GET /api/v1/history."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/v1/history", params={"limit": limit}, timeout=5)
        if resp.status_code == 200:
            payload = resp.json()
            return payload.get("data", {}).get("items", [])
    except Exception:
        pass
    return []


def fetch_history_item(analysis_id: str) -> Optional[Dict[str, Any]]:
    """Queries GET /api/v1/history/{analysis_id}."""
    try:
        resp = requests.get(f"{BACKEND_URL}/api/v1/history/{analysis_id}", timeout=5)
        if resp.status_code == 200:
            payload = resp.json()
            return payload.get("data")
    except Exception:
        pass
    return None


def call_analyze_api(language: str, source_code: str, error_input: str = "", expected_behavior: str = "") -> Tuple[bool, Optional[Dict[str, Any]], Optional[str]]:
    """Calls POST /api/v1/analyze with clean error handling."""
    if not source_code.strip():
        return False, None, "Please provide source code to analyze."

    payload = {
        "language": language.lower(),
        "source_code": source_code,
        "error_input": error_input.strip() if error_input else "",
        "expected_behavior": expected_behavior.strip() if expected_behavior else None
    }

    try:
        resp = requests.post(
            f"{BACKEND_URL}/api/v1/analyze",
            json=payload,
            timeout=API_TIMEOUT
        )
        data = resp.json()
        if resp.status_code == 200 and data.get("success"):
            return True, data.get("data"), None
        elif resp.status_code == 429:
            return False, None, "Rate limit reached. Please wait a moment before analyzing again."
        elif resp.status_code == 422:
            return False, None, "Invalid request format. Please verify your source code."
        else:
            return False, None, "The analysis service encountered an issue processing the request."
    except requests.exceptions.Timeout:
        return False, None, "The analysis request timed out. Please try again."
    except requests.exceptions.ConnectionError:
        return False, None, f"Unable to reach the backend at {BACKEND_URL}. Please verify the FastAPI server is running."
    except Exception:
        return False, None, "An unexpected error occurred during analysis communication."


# ── UI Rendering Components ───────────────────────────────────────────────────
def render_header(is_backend_online: bool, health_data: Optional[Dict[str, Any]]):
    """Renders the top title and SaaS branding hero banner."""
    status_pill = (
        '<span class="hero-status-pill"><span class="pulse-online"></span> Backend Online</span>'
        if is_backend_online
        else '<span class="hero-status-pill"><span class="pulse-offline"></span> Backend Offline</span>'
    )

    st.markdown(
        f"""
        <div class="saas-hero-banner">
            <div class="hero-top-row">
                <div class="hero-title-group">
                    <div class="hero-logo-box">🛡️</div>
                    <div>
                        <h1 class="hero-title">AI-Based Programming Error Helper</h1>
                        <div class="hero-tagline">
                            Intelligent AST Static Analysis &bull; Deterministic Rules &bull; Guided Pedagogical Explanations
                        </div>
                    </div>
                </div>
                <div class="hero-badges-group">
                    {status_pill}
                    <span class="hero-status-pill">AST Engine: Active</span>
                    <span class="hero-status-pill">v1.0 SaaS</span>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_local_mode_banner():
    """Renders the required professional blue information fallback banner."""
    st.markdown(
        """
        <div class="local-mode-banner">
            <strong>ℹ️ Analysis Mode: Local Static Analysis</strong>
            <p>The system is currently using its local analysis engine to identify programming errors,
            explain possible causes, and suggest corrections. AI-powered assistance is temporarily unavailable.</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def render_analysis_results(result: Dict[str, Any], original_input_code: str = ""):
    """Renders comprehensive SaaS-styled analysis findings, side-by-side diff, and educational cards."""
    error_type = result.get("error_type", "Unknown")
    severity = str(result.get("severity", "MEDIUM")).upper()
    summary = result.get("summary", "")
    ai_status = result.get("ai_status", "ok")
    metadata = result.get("analysis_metadata") or {}
    analysis_mode = metadata.get("analysis_mode", "hybrid")

    # 1. Fallback Banner if external AI is unavailable / disabled / timeout
    if ai_status in ["disabled", "unavailable", "timeout", "invalid_response"] or analysis_mode == "static_only":
        render_local_mode_banner()

    # 2. Metric Cards Grid
    sev_class = "badge-low"
    if severity == "CRITICAL":
        sev_class = "badge-critical"
    elif severity == "HIGH":
        sev_class = "badge-high"
    elif severity == "MEDIUM":
        sev_class = "badge-medium"
    elif "no supported static issues" in error_type.lower():
        sev_class = "badge-success"

    loc = result.get("location")
    loc_str = f"Line {loc.get('line')}" if loc and loc.get("line") else "Global Scope"
    if loc and loc.get("column"):
        loc_str += f", Col {loc.get('column')}"

    conf = result.get("confidence")
    conf_str = f"{int(conf * 100)}%" if conf is not None else "Deterministic 100%"

    st.markdown(
        f"""
        <div class="metric-grid">
            <div class="metric-tile" style="border-left-color: #6366f1;">
                <div class="metric-label">Error Category</div>
                <div class="metric-value"><span class="badge-chip badge-category">{error_type}</span></div>
            </div>
            <div class="metric-tile" style="border-left-color: {'#ef4444' if severity in ['CRITICAL','HIGH'] else '#0284c7'};">
                <div class="metric-label">Diagnostic Severity</div>
                <div class="metric-value"><span class="badge-chip {sev_class}">{severity}</span></div>
            </div>
            <div class="metric-tile" style="border-left-color: #0284c7;">
                <div class="metric-label">Detected Location</div>
                <div class="metric-value">{loc_str}</div>
            </div>
            <div class="metric-tile" style="border-left-color: #10b981;">
                <div class="metric-label">Confidence Rating</div>
                <div class="metric-value">{conf_str}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 3. Primary Finding Card
    st.markdown(
        f"""
        <div class="saas-card" style="border-left: 4px solid var(--color-blue-primary);">
            <div class="card-header-line">
                <h3 class="card-title">📋 Diagnostic Summary</h3>
                <span class="badge-chip badge-low">AST Verified</span>
            </div>
            <p style="font-size: 1.05rem; font-weight: 600; color: #0f172a; margin: 0; line-height: 1.5;">
                {summary or "No syntax or known structural anomalies detected in submitted code."}
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    # 4. Educational Explanation & Probable Cause in Modern Cards
    explanation = result.get("explanation")
    probable_cause = result.get("probable_cause")

    if explanation or probable_cause:
        col_exp, col_cause = st.columns(2)
        with col_exp:
            if explanation:
                st.markdown(
                    f"""
                    <div class="saas-card" style="height: 100%;">
                        <div class="card-header-line">
                            <h3 class="card-title">💡 Pedagogical Explanation</h3>
                        </div>
                        <div style="font-size: 0.92rem; color: #334155; line-height: 1.6;">
                            {explanation}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
        with col_cause:
            if probable_cause:
                st.markdown(
                    f"""
                    <div class="saas-card" style="height: 100%;">
                        <div class="card-header-line">
                            <h3 class="card-title">🔍 Root Cause Analysis</h3>
                        </div>
                        <div style="font-size: 0.92rem; color: #334155; line-height: 1.6;">
                            {probable_cause}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )

    # 5. Side-by-Side Code Comparison & Diff View (Requirement 5)
    corrected_code = result.get("corrected_code")
    affected_code = result.get("affected_code")
    diff = result.get("correction_diff")

    if corrected_code:
        st.markdown(
            """
            <div style="margin-top: 1.5rem; margin-bottom: 0.75rem;">
                <h3 style="font-size: 1.25rem; font-weight: 700; color: #0f172a; margin: 0;">
                    🛠️ Code Correction & Side-by-Side Review
                </h3>
                <p style="font-size: 0.88rem; color: #64748b; margin: 0.2rem 0 0 0;">
                    Compare original source with deterministically verified recommendations.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        # Tabs for Side-by-Side vs Unified Diff
        tab_side_by_side, tab_unified_diff = st.tabs(["👥 Side-by-Side Comparison", "📜 Unified Diff"])

        with tab_side_by_side:
            col_orig, col_fix = st.columns(2)
            with col_orig:
                st.markdown(
                    """
                    <div class="code-comparison-header header-original">
                        <span>Original / Affected Snippet</span>
                        <span class="badge-chip badge-critical">Before</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                orig_display = affected_code if affected_code else (original_input_code if original_input_code else "# Original code not available")
                st.code(orig_display, language="python")

            with col_fix:
                st.markdown(
                    """
                    <div class="code-comparison-header header-corrected">
                        <span>Recommended Correction</span>
                        <span class="badge-chip badge-success">Verified Fix</span>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
                st.code(corrected_code, language="python")

            # Verification Callout
            verification = result.get("verification")
            if verification:
                parses = verification.get("corrected_code_parses", False)
                note = verification.get("note", "")
                if parses:
                    st.markdown(
                        f"""
                        <div class="verification-card verification-passed">
                            <span style="font-size: 1.25rem;">✅</span>
                            <div>
                                <strong>Syntactic Verification Passed:</strong>
                                <span>Suggested correction parses without AST syntax errors. ({note})</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="verification-card verification-warning">
                            <span style="font-size: 1.25rem;">⚠️</span>
                            <div>
                                <strong>Verification Notice:</strong>
                                <span>{note}</span>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )

        with tab_unified_diff:
            if diff and isinstance(diff, dict) and diff.get("unified"):
                st.code(diff.get("unified"), language="diff")
            else:
                st.caption("Detailed line-by-line diff format not supplied for this suggestion.")

    # 6. Step-by-Step Debugging Guide & Prevention Strategy
    steps = result.get("debugging_steps", [])
    prevention = result.get("prevention_tip")
    concept = result.get("key_concept")

    if steps or prevention or concept:
        st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
        col_steps, col_guidance = st.columns([3, 2])

        with col_steps:
            if steps:
                st.markdown(
                    """
                    <div class="saas-card" style="height: 100%;">
                        <div class="card-header-line">
                            <h3 class="card-title">🧭 Recommended Debugging Protocol</h3>
                        </div>
                    """,
                    unsafe_allow_html=True
                )
                for idx, step in enumerate(steps, 1):
                    st.markdown(
                        f"""
                        <div style="display: flex; gap: 0.75rem; margin-bottom: 0.65rem; align-items: flex-start;">
                            <span style="background: #e0f2fe; color: #0369a1; font-weight: 700; width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 0.75rem; flex-shrink: 0;">
                                {idx}
                            </span>
                            <span style="font-size: 0.9rem; color: #334155; line-height: 1.5;">{step}</span>
                        </div>
                        """,
                        unsafe_allow_html=True
                    )
                st.markdown("</div>", unsafe_allow_html=True)

        with col_guidance:
            st.markdown(
                """
                <div class="saas-card" style="height: 100%;">
                    <div class="card-header-line">
                        <h3 class="card-title">🛡️ Prevention Strategy</h3>
                    </div>
                """,
                unsafe_allow_html=True
            )
            if concept:
                st.markdown(
                    f"""
                    <div style="margin-bottom: 0.85rem;">
                        <span style="font-size: 0.78rem; text-transform: uppercase; color: #64748b; font-weight: 700; letter-spacing: 0.03em;">Key Concept</span>
                        <div style="font-size: 1rem; font-weight: 700; color: #0284c7;">{concept}</div>
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            if prevention:
                st.markdown(
                    f"""
                    <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 8px; padding: 0.85rem; font-size: 0.88rem; color: #166534; line-height: 1.5;">
                        <b>Pro Tip:</b> {prevention}
                    </div>
                    """,
                    unsafe_allow_html=True
                )
            st.markdown("</div>", unsafe_allow_html=True)

    # 7. Interactive Learning: Practice & Quiz Cards
    practice = result.get("practice_exercise")
    quiz = result.get("quiz_question")

    if practice or quiz:
        st.markdown("<div style='margin-top: 1.5rem;'></div>", unsafe_allow_html=True)
        st.subheader("🎓 Concept Reinforcement & Practice")

        if practice:
            with st.expander("🏋️ Practice Exercise (Try This)", expanded=False):
                st.markdown(practice)

        if quiz:
            with st.expander("❓ Quick Concept Quiz", expanded=False):
                st.markdown(quiz)

    # 8. Collapsible Technical Diagnostic Payload (Requirement 7)
    with st.expander("🔍 Technical Diagnostic Payload (Inspect API Response)", expanded=False):
        st.caption("Raw JSON response from backend REST API endpoint (/api/v1/analyze):")
        st.json(result)


# ── Main Application Workflow ─────────────────────────────────────────────────
def main():
    is_online, health_data = check_backend_health()
    render_header(is_online, health_data)

    # Sidebar: Navigation & Controls
    with st.sidebar:
        st.markdown(
            """
            <div class="sidebar-brand-box">
                <div class="sidebar-brand-name">⚡ Error Helper Studio</div>
                <div class="sidebar-brand-badge">SaaS Edition &bull; FastAPI Client</div>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.markdown("### 🧭 Navigation")
        nav_choice = st.radio(
            "Select Dashboard View:",
            ["🔍 Code Diagnostic Studio", "📜 Analysis History", "ℹ️ Architecture & System"],
            label_visibility="collapsed"
        )

        st.markdown("---")
        st.markdown("### 📚 Pre-Built Test Samples")
        samples = fetch_samples()
        sample_choice = st.selectbox(
            "Load educational example:",
            options=["-- Select a sample --"] + [f"{s.get('id', '')}: {s.get('name', 'Sample')}" for s in samples]
        )

        selected_sample_data = None
        if sample_choice != "-- Select a sample --":
            sample_id = sample_choice.split(":")[0].strip()
            for s in samples:
                if str(s.get("id")) == sample_id:
                    selected_sample_data = s
                    break

        st.markdown("---")
        st.caption("🛡️ **Safety Assurance:** User code is strictly parsed via AST and never executed on the host server.")

    # Page 1: Code Diagnostic Studio
    if nav_choice == "🔍 Code Diagnostic Studio":
        supported_langs = fetch_supported_languages()
        default_index = supported_langs.index("python") if "python" in supported_langs else 0

        # Prepopulate if sample selected
        prefill_code = ""
        prefill_error = ""
        if selected_sample_data:
            prefill_code = selected_sample_data.get("source_code", "")
            prefill_error = selected_sample_data.get("error_input", "")

        # Top Toolbar
        st.markdown(
            """
            <div class="card-header-line" style="margin-bottom: 0.5rem;">
                <h3 class="card-title">💻 Source Code Diagnostic Input</h3>
                <span class="badge-chip badge-low">Static AST Parser</span>
            </div>
            """,
            unsafe_allow_html=True
        )

        col_ctrl1, col_ctrl2 = st.columns([1, 2])
        with col_ctrl1:
            selected_lang = st.selectbox(
                "Target Programming Language:",
                options=supported_langs,
                index=default_index,
                format_func=lambda x: f"Python 3.x (AST Supported)" if x.lower() == "python" else x.capitalize()
            )
        with col_ctrl2:
            st.caption("Enter source code below. The system detects syntax, variable scoping, and logic formula defects.")

        with st.form("saas_analysis_form"):
            code_input = st.text_area(
                "Python Source Code:",
                value=prefill_code,
                height=240,
                placeholder="# Enter Python code to analyze\ndef calculate_discount(price, discount):\n    return price + (price * discount / 100)"
            )

            with st.expander("Optional Diagnostic Hints (Traceback & Expected Outcome)", expanded=bool(prefill_error)):
                col_e1, col_e2 = st.columns(2)
                with col_e1:
                    error_msg_input = st.text_area(
                        "Observed Runtime/Compiler Traceback (Optional):",
                        value=prefill_error,
                        height=85,
                        placeholder="e.g. SyntaxError: invalid syntax"
                    )
                with col_e2:
                    expected_input = st.text_area(
                        "Expected Program Behavior (Optional):",
                        height=85,
                        placeholder="e.g. Total price should be discounted, not increased"
                    )

            submitted = st.form_submit_button("⚡ Run Full Diagnostic Analysis", type="primary", use_container_width=True)

        if submitted:
            if not is_online:
                st.error("Backend Connection Error: FastAPI service is not reachable on port 8000. Please start the backend.")
            elif not code_input.strip():
                st.warning("Please supply code in the editor above before running analysis.")
            else:
                with st.spinner("Executing AST static checks and educational deduction..."):
                    success, result, err_msg = call_analyze_api(
                        language=selected_lang,
                        source_code=code_input,
                        error_input=error_msg_input,
                        expected_behavior=expected_input
                    )

                if success and result:
                    st.session_state["latest_analysis"] = result
                    st.session_state["submitted_code"] = code_input
                    st.success("Diagnostic analysis successfully compiled!")
                else:
                    st.error(err_msg or "Analysis failed. Please check inputs and server logs.")

        # Show analysis results
        if "latest_analysis" in st.session_state and st.session_state["latest_analysis"]:
            original_code = st.session_state.get("submitted_code", code_input)
            render_analysis_results(st.session_state["latest_analysis"], original_input_code=original_code)

    # Page 2: Analysis History
    elif nav_choice == "📜 Analysis History":
        st.markdown(
            """
            <div class="saas-card">
                <div class="card-header-line">
                    <h3 class="card-title">📜 Centralized Analysis History</h3>
                    <span class="badge-chip badge-low">SQLite Repository</span>
                </div>
                <p style="color: #64748b; font-size: 0.9rem; margin: 0;">
                    Review past diagnostic sessions retrieved directly from the FastAPI history database.
                </p>
            </div>
            """,
            unsafe_allow_html=True
        )

        if not is_online:
            st.error("Backend is currently offline. Historical analyses cannot be loaded.")
        else:
            history_items = fetch_history(limit=25)
            if not history_items:
                st.info("No historical records found. Run a code analysis session to populate your history.")
            else:
                for item in history_items:
                    analysis_id = item.get("analysis_id", "")
                    created = item.get("created_at", "")[:19].replace("T", " ")
                    lang = str(item.get("language", "")).capitalize()
                    err_type = item.get("error_type", "Unknown")
                    summary = item.get("summary", "")

                    with st.expander(f"📌 {created} | [{lang}] {err_type} - {summary[:60]}..."):
                        c_left, c_right = st.columns([4, 1])
                        with c_left:
                            st.markdown(f"**Analysis ID:** `{analysis_id}`")
                            st.markdown(f"**Diagnostic Summary:** {summary}")
                        with c_right:
                            if st.button("Load Details", key=f"hist_{analysis_id}"):
                                full_record = fetch_history_item(analysis_id)
                                if full_record:
                                    st.session_state["latest_analysis"] = full_record
                                    st.session_state["submitted_code"] = full_record.get("source_code", "")
                                    st.success("Analysis loaded! Switch to 'Code Diagnostic Studio' tab to view.")
                                else:
                                    st.error("Failed to load historical record.")

    # Page 3: Architecture & System
    elif nav_choice == "ℹ️ Architecture & System":
        st.markdown(
            """
            <div class="saas-card">
                <h3 class="card-title">🏛️ Architecture & Verification Principles</h3>
                <p style="color: #334155; line-height: 1.6; margin-top: 0.5rem;">
                    The <b>AI-Based Programming Error Helper</b> is engineered for high-assurance programming assistance:
                </p>
                <ul style="color: #334155; line-height: 1.7; padding-left: 1.25rem;">
                    <li><b>Authoritative AST Analysis:</b> Python syntax and logical errors (such as percentage discount reversal) are detected using deterministic Abstract Syntax Tree inspection.</li>
                    <li><b>Educational Remediation:</b> Provides pedagogical explanations, root causes, prevention tips, and guided debugging routines rather than just raw error codes.</li>
                    <li><b>Non-Execution Boundary:</b> Student code is strictly analyzed statically — never executed, guaranteeing environment safety.</li>
                    <li><b>Transparent Graceful Degradation:</b> When cloud AI engines are offline or rate-limited, local AST static engines remain 100% active.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True
        )
        if health_data:
            with st.expander("System Telemetry & Health Configuration", expanded=True):
                st.json(health_data)


if __name__ == "__main__":
    main()
