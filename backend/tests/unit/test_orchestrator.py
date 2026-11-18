import pytest
from unittest.mock import patch, MagicMock
from backend.app.models.requests import AnalyzeRequest
from backend.app.models.responses import AnalysisResult
from backend.app.models.stages import Location, Finding, AIOutcome, StaticAnalysisResult, NormalizedInput, AIRequestContext
from backend.app.models.enums import ErrorType, EvidenceLevel, Severity, AIStatus
from backend.app.application.services import AnalysisService

@pytest.fixture
def service():
    mock_ai_engine = MagicMock()
    mock_history = MagicMock()
    return AnalysisService(ai_engine=mock_ai_engine, history=mock_history)

def test_pipeline_success(service):
    # Setup mock AI engine to return a successful outcome
    service.ai_engine.explain.return_value = AIOutcome(status=AIStatus.OK, suggestions=[])
    
    req = AnalyzeRequest(source_code="print('Hello'\n", error_input="SyntaxError: unexpected EOF", language="python")
    result = service.analyze(req)
    
    assert isinstance(result, AnalysisResult)
    assert result.error_type == ErrorType.SYNTAX.value
    assert result.severity == Severity.HIGH.value
    assert "static" in result.confidence_basis

def test_dedup_by_category_and_input_source(service):
    # Mock parsers to return multiple findings of same category from same input source (error_text)
    service.ai_engine.explain.return_value = AIOutcome(status=AIStatus.OK)
    
    req = AnalyzeRequest(source_code="x = 1", error_input="NameError: name 'foo' is not defined", language="python")
    with patch('backend.app.application.services.parse_traceback') as mock_tb, \
         patch.object(service.rule_engine, 'evaluate') as mock_re:
        
        mock_tb.return_value = (Finding(rule_id="TB1", category="Name / Reference", evidence_level=EvidenceLevel.PATTERN, source="traceback_parser", message="NameError", location=Location()), [])
        mock_re.return_value = (Finding(rule_id="RE1", category="Name / Reference", evidence_level=EvidenceLevel.PATTERN, source="rule_engine", message="NameError", location=Location()), [])
        
        result = service.analyze(req)
        
        # Should not be corroborated because it's from the same underlying input
        assert result.confidence == 0.70 # PATTERN level without corroboration modifier

def test_primary_finding_selection(service):
    service.ai_engine.explain.return_value = AIOutcome(status=AIStatus.OK)
    req = AnalyzeRequest(source_code="def foo(x=[]): pass", error_input="Traceback...\nTypeError: foo() missing 1 required positional argument", language="python")
    
    with patch('backend.app.application.services.parse_traceback') as mock_tb, \
         patch.object(service.rule_engine, 'evaluate') as mock_re:
        
        # Traceback gives a TYPE (HIGH severity, PATTERN)
        mock_tb.return_value = (Finding(rule_id="TB1", category="Type", evidence_level=EvidenceLevel.PATTERN, source="traceback_parser", message="TypeError", location=Location()), [])
        
        # Rule engine gives LOGIC (MEDIUM severity, PATTERN) - mutable default
        mock_re.return_value = (Finding(rule_id="PY_LOGIC_MUTABLE_DEFAULT", category="Logic", evidence_level=EvidenceLevel.PATTERN, source="rule_engine", message="def foo(x=[]):", location=Location()), [])
        
        result = service.analyze(req)
        
        # Primary should be Type because HIGH > MEDIUM
        assert result.error_type == "Type"
        assert result.severity == "HIGH"

def test_authority_lock(service):
    # AI Engine tries to return a totally different error_type
    service.ai_engine.explain.return_value = AIOutcome(
        status=AIStatus.OK,
        payload={"error_type": "Configuration", "severity": "LOW", "location": {"line": 99}}
    )
    
    req = AnalyzeRequest(source_code="print('Hello'\n", error_input="SyntaxError: unexpected EOF", language="python")
    result = service.analyze(req)
    
    # Assert orchestrator enforced authority lock
    assert result.error_type == ErrorType.SYNTAX.value
    assert result.severity == Severity.HIGH.value
    assert result.location.line == 1

def test_pipeline_exception_handling(service):
    # Force a failure in validation or anywhere else
    with patch('backend.app.application.services.validate_analyze_request', side_effect=Exception("Critical system failure")):
        req = AnalyzeRequest(source_code="valid", error_input="valid", language="python")
        result = service.analyze(req)
        
        # Must not crash, must return valid AnalysisResult
        assert result.error_type == ErrorType.UNKNOWN.value
        assert "Critical system failure" in result.analysis_metadata.analyzer_errors[0]


def test_valid_python_code_no_issues_detected(service):
    # When Python code parses successfully and no static findings exist
    service.ai_engine.explain.return_value = AIOutcome(status=AIStatus.OK, payload={})
    req = AnalyzeRequest(
        source_code="total = 10\nprint(total)",
        language="python"
    )
    result = service.analyze(req)
    assert result.error_type == ErrorType.NO_ISSUES_DETECTED.value
    assert result.severity == Severity.LOW.value
    assert result.location is None
    assert result.summary == "No supported static issues detected"
    assert "cannot guarantee" in result.probable_cause.lower() or "dynamic runtime" in result.probable_cause.lower()
    assert result.corrected_code is None


def test_ai_unavailable_static_fallback_provenance(service):
    service.configured_provider = "openai"
    service.ai_engine.explain.return_value = AIOutcome(
        status=AIStatus.UNAVAILABLE,
        provider="openai",
        warnings=["RateLimitError: Quota or credit balance exhausted for AI provider. Local static analysis fallback active."]
    )
    req = AnalyzeRequest(source_code="print('Hello'\n", error_input="SyntaxError: unexpected EOF", language="python")
    result = service.analyze(req)

    assert result.analysis_metadata.analysis_mode == "static_only"
    assert result.analysis_metadata.configured_provider == "openai"
    assert result.analysis_metadata.actual_provider == "Static Analysis Engine"
    assert result.ai_status == AIStatus.UNAVAILABLE
    assert len(result.static_findings) >= 1
    assert result.static_findings[0].category == "Syntax"
    assert "Quota or credit balance exhausted" in result.analysis_metadata.warnings[0]


def test_correction_scope_and_verification_truthfulness(service):
    # AI returns only a 1-line fragment
    service.ai_engine.explain.return_value = AIOutcome(
        status=AIStatus.OK,
        payload={
            "explanation": "Add colon to if statement",
            "probable_cause": "Missing colon",
            "affected_code": "if x > 10",
            "corrected_code": "if x > 10:",
            "debugging_steps": ["Step 1", "Step 2", "Step 3"],
            "prevention_tip": "Check colons",
            "key_concept": "Syntax",
            "uncertainty_note": "Syntax check only"
        }
    )
    req = AnalyzeRequest(
        source_code="x = 15\nif x > 10\n    print('greater')\n",
        error_input="SyntaxError: expected ':'",
        language="python"
    )
    result = service.analyze(req)
    assert result.correction_scope == "fragment"
    assert result.verification is not None
    assert result.verification.corrected_code_parses is True
    assert "does not guarantee runtime or logical correctness" in result.verification.note


def test_correction_syntax_failure_marked_as_requiring_review(service):
    # AI returns invalid syntax in corrected_code
    service.ai_engine.explain.return_value = AIOutcome(
        status=AIStatus.OK,
        payload={
            "explanation": "Attempted fix",
            "probable_cause": "Typo",
            "affected_code": "if x > 10",
            "corrected_code": "if x > > 10:",
            "debugging_steps": ["Step 1", "Step 2", "Step 3"],
            "prevention_tip": "Check syntax",
            "key_concept": "Syntax",
            "uncertainty_note": "Unverified"
        }
    )
    req = AnalyzeRequest(
        source_code="x = 15\nif x > 10\n    print('greater')\n",
        error_input="SyntaxError: expected ':'",
        language="python"
    )
    result = service.analyze(req)
    assert result.verification is not None
    assert result.verification.corrected_code_parses is False
    assert result.verification.original_finding_resolved is False
    assert "Suggestion requires review" in result.verification.note

