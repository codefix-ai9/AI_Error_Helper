import pytest
from backend.app.models.enums import EvidenceLevel, ErrorType, Severity
from backend.app.analysis.languages.python.logical_rules import detect_logical_errors


def test_exact_incorrect_discount_formula():
    source = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + (price * discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source)

    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"
    assert finding.category == "Logic"
    assert finding.category == ErrorType.LOGIC.value
    assert finding.severity == "MEDIUM"
    assert finding.severity == Severity.MEDIUM.value
    assert finding.evidence_level == EvidenceLevel.HEURISTIC
    assert finding.source == "logical_detector"
    assert finding.location.line == 3
    assert "actual formula result: 1200" in finding.message
    assert "expected: 800" in finding.message
    assert finding.snippet == "final_price = price + (price * discount / 100)"


def test_correct_subtraction_formula():
    source = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price - (price * discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source)

    assert len(errors) == 0
    assert finding is None


def test_normal_price_addition_tax_and_shipping():
    # Direct variable addition
    source_tax = "price = 1000\ntax = 50\ntotal = price + tax\n"
    finding, errors = detect_logical_errors(source_tax)
    assert len(errors) == 0
    assert finding is None

    # Percentage tax calculation
    source_tax_pct = (
        "price = 1000\n"
        "tax_rate = 5\n"
        "total = price + (price * tax_rate / 100)\n"
    )
    finding, errors = detect_logical_errors(source_tax_pct)
    assert len(errors) == 0
    assert finding is None

    # Shipping fee addition
    source_shipping = "price = 500\nshipping_fee = 25\ntotal = price + shipping_fee\n"
    finding, errors = detect_logical_errors(source_shipping)
    assert len(errors) == 0
    assert finding is None


def test_unrelated_arithmetic():
    source = (
        "x = 100\n"
        "y = 5\n"
        "z = x + (x * y / 100)\n"
    )
    finding, errors = detect_logical_errors(source)

    assert len(errors) == 0
    assert finding is None

    source_counter = "count = 10\ncount = count + 1\n"
    finding, errors = detect_logical_errors(source_counter)
    assert len(errors) == 0
    assert finding is None


def test_equivalent_formula_variants():
    # Variant 1: reverse multiplication inside parentheses: (discount * price / 100)
    source_rev_mult = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + (discount * price / 100)\n"
    )
    finding, errors = detect_logical_errors(source_rev_mult)
    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"
    assert "1200" in finding.message and "800" in finding.message

    # Variant 2: divisor is float 100.0
    source_float_100 = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + (price * discount / 100.0)\n"
    )
    finding, errors = detect_logical_errors(source_float_100)
    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"

    # Variant 3: reverse addition: (price * discount / 100) + price
    source_rev_add = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = (price * discount / 100) + price\n"
    )
    finding, errors = detect_logical_errors(source_rev_add)
    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"

    # Variant 4: grouped division: price * (discount / 100)
    source_grouped_div = (
        "price = 1000\n"
        "discount = 20\n"
        "final_price = price + price * (discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source_grouped_div)
    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"

    # Variant 5: compound naming (amount, discount_percent)
    source_compound = (
        "base_amount = 500\n"
        "discount_percent = 10\n"
        "total_amount = base_amount + (base_amount * discount_percent / 100)\n"
    )
    finding, errors = detect_logical_errors(source_compound)
    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"
    assert "550" in finding.message and "450" in finding.message


def test_function_return_formula():
    source = (
        "def calculate_total(price, discount):\n"
        "    return price + (price * discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source)

    assert len(errors) == 0
    assert finding is not None
    assert finding.rule_id == "PY_LOGIC_DISCOUNT_ADDITION"
    assert finding.category == "Logic"
    assert finding.severity == "MEDIUM"
    assert finding.evidence_level == EvidenceLevel.HEURISTIC
    assert finding.source == "logical_detector"
    assert finding.location.line == 2
    # Since price and discount are parameters without constants, values must not be fabricated
    assert "actual formula result" not in finding.message
    assert "expected:" not in finding.message
    assert finding.message == "Discount calculation adds the discount amount instead of subtracting it."


def test_ambiguous_formula_does_not_trigger():
    # 1. Price + percentage without discount keyword anywhere (could be markup or tax)
    source_ambiguous_num = (
        "price = 100\n"
        "total = price + (price * 20 / 100)\n"
    )
    finding, errors = detect_logical_errors(source_ambiguous_num)
    assert len(errors) == 0
    assert finding is None

    # 2. Markup formula
    source_markup = (
        "price = 100\n"
        "markup = 20\n"
        "total = price + (price * markup / 100)\n"
    )
    finding, errors = detect_logical_errors(source_markup)
    assert len(errors) == 0
    assert finding is None

    # 3. Mismatched base variables
    source_mismatched = (
        "discount = 15\n"
        "total = price + (subtotal * discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source_mismatched)
    assert len(errors) == 0
    assert finding is None

    # 4. Target variable explicitly indicates tax
    source_tax_target = (
        "price = 1000\n"
        "discount = 20\n"
        "tax_total = price + (price * discount / 100)\n"
    )
    finding, errors = detect_logical_errors(source_tax_target)
    assert len(errors) == 0
    assert finding is None


def test_syntax_error_handled_gracefully():
    source_broken = "price = 1000\nfinal_price = price + (price * discount /"
    finding, errors = detect_logical_errors(source_broken)
    assert len(errors) == 0
    assert finding is None


def test_empty_input_handled_gracefully():
    finding, errors = detect_logical_errors("")
    assert len(errors) == 0
    assert finding is None

    finding, errors = detect_logical_errors("   \n\t  ")
    assert len(errors) == 0
    assert finding is None
