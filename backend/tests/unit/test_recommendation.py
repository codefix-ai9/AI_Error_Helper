import pytest
from backend.app.models.stages import CorrectionDiff, Finding, Location
from backend.app.models.enums import ErrorType, EvidenceLevel
from backend.app.analysis.recommendation import (
    generate_correction_diff,
    verify_correction,
    attempt_deterministic_correction,
    classify_correction_scope,
)


def test_generate_correction_diff():
    original = "def foo()\n    pass"
    corrected = "def foo():\n    pass"
    
    diff = generate_correction_diff(original, corrected)
    assert diff is not None
    assert diff.changed_lines_before == [1]
    assert diff.changed_lines_after == [1]
    assert "def foo():" in diff.unified


def test_generate_correction_diff_with_fragment_offset():
    affected = "print(total)"
    corrected = "total = 0\nprint(total)"
    diff = generate_correction_diff(affected, corrected, scope="fragment", base_line=8)
    assert diff.scope == "fragment"
    assert diff.base_line == 8
    assert diff.changed_lines_before == [8]
    assert diff.changed_lines_after == [8]
    assert "@@ -8" in diff.unified


def test_classify_correction_scope_full_program():
    source = "def calculate():\n    x = 10\n    if x > 5\n        return True\n    return False\n"
    corrected = "def calculate():\n    x = 10\n    if x > 5:\n        return True\n    return False\n"
    scope = classify_correction_scope(source, corrected, affected_code="if x > 5")
    assert scope == "full_program"


def test_classify_correction_scope_single_line_fragment():
    source = "def calculate():\n    x = 10\n    if x > 5\n        return True\n    return False\n"
    corrected = "if x > 5:"
    scope = classify_correction_scope(source, corrected, affected_code="if x > 5")
    assert scope == "fragment"


def test_classify_correction_scope_multi_line_fragment_missing_context():
    source = "import os\n\ndef run():\n    total = 0\n    for i in range(10):\n        print(total)\n"
    corrected = "total = 0\nprint(total)"
    scope = classify_correction_scope(source, corrected, affected_code="print(total)")
    assert scope == "fragment"


def test_verify_correction_valid():
    corrected = "def foo():\n    pass"
    assert verify_correction(corrected) is True

def test_verify_correction_invalid():
    corrected = "def foo()  # still invalid\n    pass"
    assert verify_correction(corrected) is False

def test_attempt_deterministic_correction():
    source_code = "def foo()\n    pass"
    finding = Finding(
        rule_id="PY_SYNTAX_001",
        category=ErrorType.SYNTAX.value,
        evidence_level=EvidenceLevel.CONFIRMED,
        source="ast_parser",
        message="SyntaxError: expected ':'",
        location=Location(line=1, column=9)
    )
    
    corrected = attempt_deterministic_correction(source_code, finding)
    assert corrected is not None
    assert corrected == "def foo():\n    pass"

def test_attempt_deterministic_correction_no_match():
    source_code = "def foo():\n    pasx"
    finding = Finding(
        rule_id="PY_SYNTAX_001",
        category=ErrorType.SYNTAX.value,
        evidence_level=EvidenceLevel.CONFIRMED,
        source="ast_parser",
        message="SyntaxError: unexpected EOF",
        location=Location(line=2, column=4)
    )
    
    corrected = attempt_deterministic_correction(source_code, finding)
    assert corrected is None

