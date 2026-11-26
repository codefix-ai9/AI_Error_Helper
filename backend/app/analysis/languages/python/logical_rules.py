"""
Deterministic AST-based logical error detection for Python.
Provides heuristic rules for common domain-specific calculation errors.
Never executes user code.
"""

import ast
from typing import Optional, Tuple, List, Dict, Union, Set

from backend.app.models.stages import Finding, Location
from backend.app.models.enums import ErrorType, EvidenceLevel, Severity


DISALLOWED_KEYWORDS: Set[str] = {
    "tax", "vat", "fee", "tip", "shipping", "surcharge", "interest",
    "markup", "penalty", "delivery", "handling", "bonus", "increase"
}

ALLOWED_BASE_KEYWORDS: Tuple[str, ...] = (
    "price", "cost", "amount", "subtotal", "sub_total", "total"
)

ALLOWED_DISCOUNT_KEYWORDS: Tuple[str, ...] = (
    "discount", "rebate", "percentage"
)


def _is_base_price_name(name: Optional[str]) -> bool:
    if not name:
        return False
    n = name.lower()
    if any(dis in n for dis in DISALLOWED_KEYWORDS):
        return False
    return any(base in n for base in ALLOWED_BASE_KEYWORDS)


def _is_discount_name(name: Optional[str]) -> bool:
    if not name:
        return False
    n = name.lower()
    if any(dis in n for dis in DISALLOWED_KEYWORDS):
        return False
    if any(disc in n for disc in ALLOWED_DISCOUNT_KEYWORDS):
        return True
    tokens = n.split('_')
    for t in tokens:
        if t in ("disc", "pct", "percent", "discounts", "rebates"):
            return True
        if t.startswith("pct") or t.endswith("pct"):
            return True
        if t.startswith("disc") and len(t) <= 6:
            return True
    if "percent" in n:
        return True
    return False


def _extract_var_name(node: ast.AST) -> Optional[str]:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _is_hundred(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant):
        return node.value in (100, 100.0) and not isinstance(node.value, bool)
    return False


def _extract_mult_operands(mult_node: ast.BinOp) -> Tuple[ast.AST, ast.AST]:
    return mult_node.left, mult_node.right


def _check_base_and_factor(
    base_node: ast.AST, factor_node: ast.AST, base_name: str, target_name: Optional[str]
) -> Optional[Tuple[Optional[str], Optional[float]]]:
    b_name = _extract_var_name(base_node)
    if not b_name or b_name.lower() != base_name.lower():
        return None

    # Factor is a variable name
    f_name = _extract_var_name(factor_node)
    if f_name:
        if _is_discount_name(f_name):
            return (f_name, None)
        # If target explicitly indicates discount and factor is not disallowed
        if target_name and _is_discount_name(target_name) and not any(d in f_name.lower() for d in DISALLOWED_KEYWORDS):
            return (f_name, None)

    # Factor is a literal constant number
    if isinstance(factor_node, ast.Constant) and isinstance(factor_node.value, (int, float)) and not isinstance(factor_node.value, bool):
        val = float(factor_node.value)
        # For a constant multiplier, require the target variable to clearly indicate a discount
        if target_name and _is_discount_name(target_name) and 0 < val <= 100:
            return (None, val)

    return None


def _check_mult_pair(
    op1: ast.AST, op2: ast.AST, base_name: str, target_name: Optional[str]
) -> Optional[Tuple[Optional[str], Optional[float]]]:
    # op1 is base, op2 is discount factor
    match = _check_base_and_factor(op1, op2, base_name, target_name)
    if match:
        return match

    # op2 is base, op1 is discount factor
    match = _check_base_and_factor(op2, op1, base_name, target_name)
    if match:
        return match

    return None


def _match_discount_term(
    expr: ast.AST, base_name: str, target_name: Optional[str]
) -> Optional[Tuple[Optional[str], Optional[float]]]:
    """
    Checks if `expr` computes (base_name * discount / 100) or equivalent.
    Returns (discount_var_name, discount_constant_val) if matched, else None.
    """
    # Shape 1: (A * B) / 100 or 100.0
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Div):
        if _is_hundred(expr.right):
            if isinstance(expr.left, ast.BinOp) and isinstance(expr.left.op, ast.Mult):
                m_left, m_right = _extract_mult_operands(expr.left)
                match = _check_mult_pair(m_left, m_right, base_name, target_name)
                if match:
                    return match

    # Shape 2: A * (B / 100) or (A / 100) * B
    if isinstance(expr, ast.BinOp) and isinstance(expr.op, ast.Mult):
        # Case 2a: left is Div
        if isinstance(expr.left, ast.BinOp) and isinstance(expr.left.op, ast.Div) and _is_hundred(expr.left.right):
            div_inner = expr.left.left
            other = expr.right
            match = _check_mult_pair(div_inner, other, base_name, target_name)
            if match:
                return match

        # Case 2b: right is Div
        if isinstance(expr.right, ast.BinOp) and isinstance(expr.right.op, ast.Div) and _is_hundred(expr.right.right):
            div_inner = expr.right.left
            other = expr.left
            match = _check_mult_pair(div_inner, other, base_name, target_name)
            if match:
                return match

    return None


def _format_num(val: Union[int, float]) -> str:
    if isinstance(val, int) or (isinstance(val, float) and val.is_integer()):
        return str(int(val))
    return f"{val:g}"


class DiscountFormulaDetector:
    def __init__(self, source_code: str):
        self.source_code = source_code
        self.source_lines = source_code.splitlines()

    def check(self, tree: ast.AST) -> Optional[Finding]:
        return self._scan_block(getattr(tree, "body", []), {})

    def _scan_block(self, stmts: List[ast.AST], scope_constants: Dict[str, Union[int, float]]) -> Optional[Finding]:
        constants = dict(scope_constants)

        for stmt in stmts:
            # 1. Update numeric constants
            if isinstance(stmt, ast.Assign):
                target_names = [_extract_var_name(t) for t in stmt.targets]
                if len(target_names) == 1 and target_names[0]:
                    var_name = target_names[0]
                    if isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, (int, float)) and not isinstance(stmt.value.value, bool):
                        constants[var_name] = stmt.value.value
                    elif isinstance(stmt.value, ast.UnaryOp) and isinstance(stmt.value.op, ast.USub) and isinstance(stmt.value.operand, ast.Constant) and isinstance(stmt.value.operand.value, (int, float)) and not isinstance(stmt.value.operand.value, bool):
                        constants[var_name] = -stmt.value.operand.value
                    else:
                        constants.pop(var_name, None)

            # 2. Check for discount formula in this statement
            finding = self._check_statement(stmt, constants)
            if finding:
                return finding

            # 3. Recursively check child blocks (functions, loops, branches)
            for child_attr in ("body", "orelse", "finalbody"):
                child_block = getattr(stmt, child_attr, None)
                if isinstance(child_block, list) and child_block:
                    child_finding = self._scan_block(child_block, constants)
                    if child_finding:
                        return child_finding

        return None

    def _check_statement(self, stmt: ast.AST, constants: Dict[str, Union[int, float]]) -> Optional[Finding]:
        target_name: Optional[str] = None
        if isinstance(stmt, ast.Assign) and stmt.targets:
            target_name = _extract_var_name(stmt.targets[0])

        # If target name contains disallowed words (e.g. tax, shipping), do not flag
        if target_name and any(d in target_name.lower() for d in DISALLOWED_KEYWORDS):
            return None

        # Inspect all BinOps with Add operator in the statement
        for node in ast.walk(stmt):
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
                finding = self._evaluate_addition_node(node, target_name, constants)
                if finding:
                    return finding

        return None

    def _evaluate_addition_node(
        self, node: ast.BinOp, target_name: Optional[str], constants: Dict[str, Union[int, float]]
    ) -> Optional[Finding]:
        # Try Case A: left is base price, right is discount term
        finding = self._try_match(node, node.left, node.right, target_name, constants)
        if finding:
            return finding

        # Try Case B: right is base price, left is discount term
        finding = self._try_match(node, node.right, node.left, target_name, constants)
        if finding:
            return finding

        return None

    def _try_match(
        self,
        add_node: ast.BinOp,
        base_cand: ast.AST,
        term_cand: ast.AST,
        target_name: Optional[str],
        constants: Dict[str, Union[int, float]]
    ) -> Optional[Finding]:
        base_name = _extract_var_name(base_cand)
        if not base_name or not _is_base_price_name(base_name):
            return None

        matched_term = _match_discount_term(term_cand, base_name, target_name)
        if not matched_term:
            return None

        disc_var_name, disc_const_val = matched_term

        # Resolve constant values safely for base and discount
        base_val = constants.get(base_name)
        disc_val = disc_const_val if disc_const_val is not None else (
            constants.get(disc_var_name) if disc_var_name else None
        )

        has_safe_values = (
            base_val is not None
            and disc_val is not None
            and isinstance(base_val, (int, float))
            and isinstance(disc_val, (int, float))
            and base_val > 0
            and 0 < disc_val <= 100
        )

        if has_safe_values:
            calc_base = float(base_val)
            calc_disc = float(disc_val)
            actual = calc_base + (calc_base * calc_disc / 100.0)
            expected = calc_base - (calc_base * calc_disc / 100.0)
            msg = (
                f"Discount calculation adds the discount amount instead of subtracting it "
                f"(actual formula result: {_format_num(actual)}, expected: {_format_num(expected)})."
            )
        else:
            msg = "Discount calculation adds the discount amount instead of subtracting it."

        line = add_node.lineno
        col = add_node.col_offset
        snippet = self.source_lines[line - 1] if 0 <= line - 1 < len(self.source_lines) else None

        finding = Finding(
            rule_id="PY_LOGIC_DISCOUNT_ADDITION",
            category=ErrorType.LOGIC.value,
            evidence_level=EvidenceLevel.HEURISTIC,
            source="logical_detector",
            message=msg,
            location=Location(line=line, column=col),
            snippet=snippet,
            concept="discount arithmetic"
        )
        object.__setattr__(finding, "severity", Severity.MEDIUM.value)
        return finding


def detect_logical_errors(
    source_code: str, tree: Optional[ast.AST] = None
) -> Tuple[Optional[Finding], List[str]]:
    """
    Statically detects deterministic logical errors in Python source code.
    Never executes user code.
    Returns:
    - (Finding, []) if a logical error rule triggers.
    - (None, []) if no logical issue is detected or code fails syntax parse.
    - (None, [error_message]) if an internal detector failure occurs.
    """
    analyzer_errors: List[str] = []
    if not source_code or not source_code.strip():
        return None, analyzer_errors

    if tree is None:
        try:
            tree = ast.parse(source_code)
        except SyntaxError:
            # Syntax errors are handled by ast_parser, not logical_rules
            return None, analyzer_errors
        except Exception as e:
            analyzer_errors.append(f"logical_detector ast parse error: {type(e).__name__}: {str(e)}")
            return None, analyzer_errors

    try:
        detector = DiscountFormulaDetector(source_code)
        finding = detector.check(tree)
        return finding, analyzer_errors
    except Exception as e:
        analyzer_errors.append(f"logical_detector internal error: {type(e).__name__}: {str(e)}")
        return None, analyzer_errors
