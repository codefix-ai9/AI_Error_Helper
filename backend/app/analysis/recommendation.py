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

def generate_correction_diff(original: str, corrected: str) -> CorrectionDiff:
    """Generates a correction diff using difflib."""
    original_lines = original.splitlines()
    corrected_lines = corrected.splitlines()

    unified_diff = list(difflib.unified_diff(
        original_lines, corrected_lines, 
        fromfile='original', tofile='corrected', lineterm=''
    ))
    
    changed_lines_before = []
    changed_lines_after = []
    
    if unified_diff:
        for i, line in enumerate(unified_diff):
            if line.startswith('@@'):
                parts = line.split(' ')
                if len(parts) >= 3:
                    try:
                        before_start = int(parts[1].split(',')[0].replace('-', ''))
                        after_start = int(parts[2].split(',')[0].replace('+', ''))
                        changed_lines_before.append(before_start)
                        changed_lines_after.append(after_start)
                    except ValueError:
                        pass
                        
    return CorrectionDiff(
        changed_lines_before=changed_lines_before,
        changed_lines_after=changed_lines_after,
        unified="\n".join(unified_diff)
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

    return None


def re_sub_none(code: str) -> str:
    import re
    res = re.sub(r'==\s*None\b', 'is None', code)
    res = re.sub(r'!=\s*None\b', 'is not None', res)
    return res
