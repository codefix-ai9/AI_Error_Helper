import difflib
import ast
from typing import Optional
from backend.app.models.stages import CorrectionDiff, Finding
from backend.app.models.enums import ErrorType

def verify_correction(corrected_code: str) -> bool:
    """Verifies that the corrected code is syntactically valid by attempting to parse it."""
    try:
        ast.parse(corrected_code)
        return True
    except SyntaxError:
        return False

def classify_correction_scope(source_code: str, corrected: str, affected_code: Optional[str] = None) -> str:
    """
    Determines whether `corrected` represents a 'full_program' or a 'fragment'.
    Defaults to 'fragment' when uncertain.
    """
    if not corrected or not source_code:
        return "fragment"

    clean_source = source_code.strip()
    clean_corrected = corrected.strip()

    if clean_source == clean_corrected:
        return "full_program"

    src_lines = source_code.splitlines()
    corr_lines = corrected.splitlines()

    # If the correction is a single line but source has multiple lines, it's a fragment
    if len(corr_lines) <= 1 and len(src_lines) > 1:
        return "fragment"

    # If affected_code is provided and corrected matches it closely while source is larger
    if affected_code:
        clean_affected = affected_code.strip()
        if clean_corrected == clean_affected or clean_corrected in clean_affected:
            return "fragment"

    # Check structural preservation for multi-line source code
    if len(src_lines) > 1:
        sm = difflib.SequenceMatcher(None, [l.strip() for l in src_lines], [l.strip() for l in corr_lines])
        matching_blocks = sm.get_matching_blocks()
        total_matched_lines = sum(b.size for b in matching_blocks)

        if len(src_lines) >= 3:
            ratio = total_matched_lines / len(src_lines)
            len_ratio = len(corr_lines) / len(src_lines)
            # Reliable evidence: retains surrounding non-affected context and parses
            if ratio >= 0.5 and len_ratio >= 0.5 and verify_correction(corrected):
                return "full_program"
            return "fragment"
        elif len(src_lines) == 2:
            if total_matched_lines >= 1 and len(corr_lines) >= 2 and verify_correction(corrected):
                return "full_program"
            return "fragment"

    # If source is a single line, only mark full_program if it parses cleanly as a complete statement
    if len(src_lines) == 1 and len(corr_lines) == 1:
        if verify_correction(corrected):
            return "full_program"

    return "fragment"


def generate_correction_diff(
    original: str,
    corrected: str,
    scope: Optional[str] = None,
    base_line: Optional[int] = None
) -> CorrectionDiff:
    """Generates a correction diff using difflib with support for fragment base_line offsets."""
    original_lines = original.splitlines() if original else []
    corrected_lines = corrected.splitlines() if corrected else []

    unified_diff = list(difflib.unified_diff(
        original_lines, corrected_lines,
        fromfile='original', tofile='corrected', lineterm=''
    ))

    offset = (base_line - 1) if (base_line and base_line > 1 and scope == "fragment") else 0
    changed_lines_before = []
    changed_lines_after = []
    adjusted_unified = []

    if unified_diff:
        for i, line in enumerate(unified_diff):
            if line.startswith('@@'):
                parts = line.split(' ')
                if len(parts) >= 3:
                    try:
                        before_part = parts[1].replace('-', '')
                        before_start = int(before_part.split(',')[0]) + offset
                        after_part = parts[2].replace('+', '')
                        after_start = int(after_part.split(',')[0]) + offset
                        changed_lines_before.append(before_start)
                        changed_lines_after.append(after_start)

                        if offset > 0:
                            before_len = ("," + before_part.split(',')[1]) if ',' in before_part else ""
                            after_len = ("," + after_part.split(',')[1]) if ',' in after_part else ""
                            adjusted_line = f"@@ -{before_start}{before_len} +{after_start}{after_len} @@"
                            adjusted_unified.append(adjusted_line)
                            continue
                    except (ValueError, IndexError):
                        pass
            adjusted_unified.append(line)

    return CorrectionDiff(
        changed_lines_before=changed_lines_before,
        changed_lines_after=changed_lines_after,
        unified="\n".join(adjusted_unified if offset > 0 else unified_diff),
        scope=scope,
        base_line=base_line
    )

def attempt_deterministic_correction(source_code: str, finding: Finding) -> Optional[str]:
    """Attempts to generate a corrected version of the source code for simple, deterministic errors."""
    if not source_code:
        return None

    lines = source_code.splitlines()
    line_idx = (finding.location.line - 1) if (finding.location and finding.location.line) else None
    msg = (finding.message or "").lower()
    rule_id = finding.rule_id or ""
    cat = finding.category

    # 1. Missing Colon on block statements
    if cat == ErrorType.SYNTAX.value and line_idx is not None and 0 <= line_idx < len(lines):
        line = lines[line_idx]
        stripped = line.rstrip()
        if stripped and not stripped.endswith(':'):
            keywords = ('def ', 'class ', 'if ', 'elif ', 'else', 'for ', 'while ', 'try', 'except', 'finally', 'with ', 'async def ', 'async with ', 'async for ')
            if any(stripped.lstrip().startswith(kw) for kw in keywords):
                candidate_lines = list(lines)
                candidate_lines[line_idx] = stripped + ':'
                candidate = "\n".join(candidate_lines)
                if verify_correction(candidate):
                    return candidate

    # 2. Unclosed parenthesis / brackets / EOF
    if cat == ErrorType.SYNTAX.value and ("was never closed" in msg or "unexpected eof" in msg or "expected" in msg):
        open_parens = source_code.count('(') - source_code.count(')')
        open_brackets = source_code.count('[') - source_code.count(']')
        open_braces = source_code.count('{') - source_code.count('}')
        if open_parens > 0 or open_brackets > 0 or open_braces > 0:
            closers = (')' * max(0, open_parens)) + (']' * max(0, open_brackets)) + ('}' * max(0, open_braces))
            if line_idx is not None and 0 <= line_idx < len(lines):
                candidate_lines = list(lines)
                candidate_lines[line_idx] = candidate_lines[line_idx].rstrip() + closers
                candidate = "\n".join(candidate_lines)
                if verify_correction(candidate):
                    return candidate
            # Try appending to end of source
            candidate = source_code.rstrip() + closers
            if verify_correction(candidate):
                return candidate

    # 3. Legacy print statement in Python 3 (Missing parentheses)
    if cat == ErrorType.SYNTAX.value and ("print" in msg or "missing parentheses" in msg):
        target_idx = line_idx if (line_idx is not None and 0 <= line_idx < len(lines)) else None
        if target_idx is None:
            for idx, l in enumerate(lines):
                if l.lstrip().startswith("print ") and not l.lstrip().startswith("print("):
                    target_idx = idx
                    break
        if target_idx is not None:
            l = lines[target_idx]
            indent = l[:len(l) - len(l.lstrip())]
            rest = l.strip()
            if rest.startswith("print ") and not rest.startswith("print("):
                arg = rest[6:].strip()
                candidate_lines = list(lines)
                candidate_lines[target_idx] = f"{indent}print({arg})"
                candidate = "\n".join(candidate_lines)
                if verify_correction(candidate):
                    return candidate

    # 4. Logic Rule Fixes
    if rule_id == "PY_LOGIC_EQ_NONE" or "== none" in source_code:
        candidate = re_sub_none(source_code)
        if candidate and candidate != source_code and verify_correction(candidate):
            return candidate

    if rule_id == "PY_LOGIC_BARE_EXCEPT" or "except:" in source_code:
        import re
        candidate = re.sub(r'(?m)^(\s*)except\s*:', r'\1except Exception:', source_code)
        if candidate != source_code and verify_correction(candidate):
            return candidate

    if rule_id == "PY_LOGIC_IS_LITERAL":
        import re
        candidate = re.sub(r'(?m)\bis\s+(["\']\w*["\']|\d+)', r'== \1', source_code)
        if candidate != source_code and verify_correction(candidate):
            return candidate

    if rule_id == "PY_LOGIC_DISCOUNT_ADDITION":
        candidate = correct_discount_addition(source_code, finding)
        if candidate and candidate != source_code and verify_correction(candidate):
            return candidate

    return None


def correct_discount_addition(source_code: str, finding: Finding) -> Optional[str]:
    """
    Deterministically corrects an erroneous addition in a percentage-discount calculation,
    replacing the addition operator with subtraction on the targeted formula.
    Preserves all unrelated source code and formatting.
    """
    if not source_code:
        return None

    try:
        tree = ast.parse(source_code)
    except SyntaxError:
        return None

    from backend.app.analysis.languages.python.logical_rules import _is_base_price_name, _extract_var_name

    target_line = finding.location.line if (finding.location and finding.location.line) else None
    lines = source_code.splitlines()

    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            if target_line is not None and node.lineno != target_line:
                continue

            line_idx = node.lineno - 1
            if not (0 <= line_idx < len(lines)):
                continue

            orig_line = lines[line_idx]

            left_name = _extract_var_name(node.left)
            right_name = _extract_var_name(node.right)
            left_is_base = _is_base_price_name(left_name)
            right_is_base = _is_base_price_name(right_name)

            # Case B: reverse order where right is base and left is discount term: (term) + base -> base - (term)
            if right_is_base and not left_is_base:
                if hasattr(node, "col_offset") and hasattr(node, "end_col_offset"):
                    start = node.col_offset
                    end = node.end_col_offset
                    if start is not None and end is not None and 0 <= start < end <= len(orig_line):
                        term_part = orig_line[node.left.col_offset:node.left.end_col_offset].strip()
                        base_part = orig_line[node.right.col_offset:node.right.end_col_offset].strip()
                        if not (term_part.startswith("(") and term_part.endswith(")")):
                            term_part = f"({term_part})"
                        new_expr = f"{base_part} - {term_part}"
                        new_line = orig_line[:start] + new_expr + orig_line[end:]
                        candidate_lines = list(lines)
                        candidate_lines[line_idx] = new_line
                        candidate = "\n".join(candidate_lines)
                        if source_code.endswith("\n"):
                            candidate += "\n"
                        if verify_correction(candidate):
                            return candidate

            # Case A: normal order: base + (term) -> base - (term)
            if hasattr(node.left, "end_col_offset") and hasattr(node.right, "col_offset"):
                left_end = node.left.end_col_offset
                right_start = node.right.col_offset
                if left_end is not None and right_start is not None and 0 <= left_end < right_start <= len(orig_line):
                    between = orig_line[left_end:right_start]
                    if "+" in between:
                        new_between = between.replace("+", "-", 1)
                        new_line = orig_line[:left_end] + new_between + orig_line[right_start:]
                        candidate_lines = list(lines)
                        candidate_lines[line_idx] = new_line
                        candidate = "\n".join(candidate_lines)
                        if source_code.endswith("\n"):
                            candidate += "\n"
                        if verify_correction(candidate):
                            return candidate

    return None


def re_sub_none(code: str) -> str:
    import re
    res = re.sub(r'==\s*None\b', 'is None', code)
    res = re.sub(r'!=\s*None\b', 'is not None', res)
    return res
