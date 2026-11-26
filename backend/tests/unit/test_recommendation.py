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


def test_attempt_deterministic_correction_discount_addition():
    source = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + (price * discount / 100)\n"
        "print(final_price)\n"
    )
    finding = Finding(
        rule_id="PY_LOGIC_DISCOUNT_ADDITION",
        category=ErrorType.LOGIC.value,
        evidence_level=EvidenceLevel.HEURISTIC,
        source="logical_detector",
        message="Discount calculation adds the discount amount instead of subtracting it (actual formula result: 1200, expected: 800).",
        location=Location(line=3)
    )

    corrected = attempt_deterministic_correction(source, finding)
    assert corrected is not None
    assert "final_price = price - (price * discount / 100)" in corrected
    assert "price = 1000" in corrected
    assert "discount = 20" in corrected
    assert "print(final_price)" in corrected
    assert verify_correction(corrected) is True

    # Verify diff generation with existing diff utility
    diff = generate_correction_diff(source, corrected, scope="full_program")
    assert diff is not None
    assert "-final_price = price + (price * discount / 100)" in diff.unified
    assert "+final_price = price - (price * discount / 100)" in diff.unified


def test_attempt_deterministic_correction_discount_addition_reverse_order():
    source = "final_price = (price * discount / 100) + price\n"
    finding = Finding(
        rule_id="PY_LOGIC_DISCOUNT_ADDITION",
        category=ErrorType.LOGIC.value,
        evidence_level=EvidenceLevel.HEURISTIC,
        source="logical_detector",
        message="Discount calculation adds the discount amount instead of subtracting it.",
        location=Location(line=1)
    )

    corrected = attempt_deterministic_correction(source, finding)
    assert corrected is not None
    assert corrected.strip() == "final_price = price - (price * discount / 100)"
    assert verify_correction(corrected) is True


def test_attempt_deterministic_correction_discount_addition_in_function():
    source = (
        "def compute_total(price, discount):\n"
        "    return price + (price * discount / 100)\n"
    )
    finding = Finding(
        rule_id="PY_LOGIC_DISCOUNT_ADDITION",
        category=ErrorType.LOGIC.value,
        evidence_level=EvidenceLevel.HEURISTIC,
        source="logical_detector",
        message="Discount calculation adds the discount amount instead of subtracting it.",
        location=Location(line=2)
    )

    corrected = attempt_deterministic_correction(source, finding)
    assert corrected is not None
    assert corrected == (
        "def compute_total(price, discount):\n"
        "    return price - (price * discount / 100)\n"
    )
    assert verify_correction(corrected) is True


def test_attempt_deterministic_correction_discount_unsafe_not_generated():
    # If the source code cannot be parsed as valid Python, do not correct
    broken_source = "price = 1000\nfinal_price = price + (price * discount / "
    finding = Finding(
        rule_id="PY_LOGIC_DISCOUNT_ADDITION",
        category=ErrorType.LOGIC.value,
        evidence_level=EvidenceLevel.HEURISTIC,
        source="logical_detector",
        message="Broken formula",
        location=Location(line=2)
    )
    assert attempt_deterministic_correction(broken_source, finding) is None


def test_static_explanation_discount_addition():
    from backend.app.analysis.static_explanations import get_static_explanation

    source = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + (price * discount / 100)\n"
    )
    finding = Finding(
        rule_id="PY_LOGIC_DISCOUNT_ADDITION",
        category=ErrorType.LOGIC.value,
        evidence_level=EvidenceLevel.HEURISTIC,
        source="logical_detector",
        message="Discount calculation adds the discount amount instead of subtracting it (actual formula result: 1200, expected: 800).",
        location=Location(line=3)
    )

    expl = get_static_explanation(finding, ErrorType.LOGIC, source_code=source)

    assert "Discount amount added instead of subtracted" in expl["summary"]
    assert "A discount amount is being added to the base price instead of subtracted" in expl["explanation"]
    assert "actual formula result: 1200, expected: 800" in expl["explanation"]
    assert "Used the addition operator '+' instead of subtraction '-'" in expl["probable_cause"]
    assert expl["affected_code"] == "final_price = price + (price * discount / 100)"
    assert len(expl["debugging_steps"]) >= 2
    assert "Always test percentage-based formulas with round numbers" in expl["prevention_tip"]
    assert "Mathematical Invariant Verification" in expl["key_concept"]
    assert "apply_discount" in expl["practice_exercise"]
    assert "If an item costs $1,000 and has a 20% discount" in expl["quiz_question"]
    assert "Answer: B" in expl["quiz_question"]
