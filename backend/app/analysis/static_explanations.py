"""
Static Educational Explanations Knowledge Base (§7.7 / No-Cost College Demo).

Provides deterministic explanations, probable causes, debugging steps,
prevention tips, key concepts, practice exercises, and quiz questions
derived from static AST and rule-based analyzer findings without requiring
any paid AI API calls.
"""
from typing import Optional, List, Dict, Any
from backend.app.models.stages import Finding
from backend.app.models.enums import ErrorType


def get_static_explanation(
    finding: Optional[Finding],
    error_type: ErrorType,
    source_code: str = "",
    error_text: str = ""
) -> Dict[str, Any]:
    """
    Generate authoritative deterministic explanation, probable cause, debugging steps,
    prevention tip, key concept, practice exercise, and quiz question based on static finding.
    """
    # Extract line from source code if location is available
    affected_code: Optional[str] = None
    line_num: Optional[int] = None
    if finding and finding.location and finding.location.line:
        line_num = finding.location.line
        lines = source_code.splitlines()
        if 0 <= line_num - 1 < len(lines):
            affected_code = lines[line_num - 1]
    elif finding and finding.snippet:
        affected_code = finding.snippet

    msg = (finding.message if finding else error_text or "").lower()
    rule_id = finding.rule_id if finding else ""
    cat_str = error_type.value if isinstance(error_type, ErrorType) else str(error_type)

    # 0. NO SUPPORTED STATIC ISSUES DETECTED
    if cat_str == ErrorType.NO_ISSUES_DETECTED.value or error_type == ErrorType.NO_ISSUES_DETECTED:
        return {
            "summary": "No supported static issues detected",
            "explanation": (
                "The Python source code parsed successfully into a valid Abstract Syntax Tree (AST), "
                "and no syntax errors, indentation discrepancies, undefined identifiers, or supported "
                "static antipatterns were detected."
            ),
            "probable_cause": (
                "No static issues detected. Note: Static analysis verifies syntax, scope, and rule patterns, "
                "but cannot guarantee the absence of dynamic runtime exceptions, edge cases, or logical bugs "
                "during execution with arbitrary inputs."
            ),
            "affected_code": None,
            "debugging_steps": [
                "Execute the program with typical and edge-case inputs to verify runtime behavior.",
                "Write automated unit tests (e.g., using pytest or unittest) to validate logical correctness.",
                "Use defensive assertions and type hints (PEP 484) to catch potential contract mismatches early."
            ],
            "prevention_tip": (
                "Complement static analysis with thorough automated unit testing and runtime assertions; "
                "static analysis cannot decide all runtime properties (Rice's Theorem)."
            ),
            "key_concept": "Limits of Static Analysis and Decidability (Rice's Theorem)",
            "practice_exercise": (
                "Write a unit test with assert statements to verify the output of your code against expected results."
            ),
            "quiz_question": (
                "Can static code analysis guarantee that a syntactically valid program contains no runtime or logical errors?\n"
                "A) Yes, if AST parsing succeeds, the program is mathematically guaranteed bug-free\n"
                "B) No, static analysis cannot anticipate all dynamic inputs, external state, or logical correctness\n"
                "C) Yes, static linters replace the need for test suites\n"
                "D) Only in compiled languages\n"
                "Answer: B"
            )
        }

    # 1. SYNTAX ERRORS
    if cat_str == ErrorType.SYNTAX.value or "syntax" in msg:
        if "expected ':'" in msg or (affected_code and any(affected_code.strip().startswith(kw) for kw in ('def ', 'class ', 'if ', 'elif ', 'else', 'for ', 'while ', 'try', 'except', 'finally', 'with ')) and not affected_code.strip().endswith(':')):
            return {
                "summary": "SyntaxError: Missing colon ':' at end of statement header",
                "explanation": "In Python, compound statements (such as function definitions, if/elif/else conditions, for/while loops, and class declarations) must terminate with a colon ':' to introduce the subsequent indented block of code.",
                "probable_cause": f"The statement header on line {line_num or 'flagged'} is missing its closing colon ':'.",
                "affected_code": affected_code,
                "debugging_steps": [
                    f"Check line {line_num or ''} for a missing colon ':' at the end of the statement.",
                    "Ensure the subsequent block statements are indented with consistent 4-space indentation.",
                    "Save and re-run static verification to confirm the syntax parses cleanly."
                ],
                "prevention_tip": "Python Rule: Any compound statement header preceding an indented suite must end with a colon ':'.",
                "key_concept": "Python Compound Statements and Suite Grammar",
                "practice_exercise": "Fix the syntax error in:\ndef is_positive(n)\n    return n > 0",
                "quiz_question": "Which punctuation character must terminate an 'if', 'for', 'def', or 'class' statement header in Python?\nA) ;\nB) :\nC) {\nD) =>\nAnswer: B"
            }

        if "missing parentheses" in msg or "print" in msg:
            return {
                "summary": "SyntaxError: Missing parentheses in call to 'print'",
                "explanation": "In Python 3, 'print' is a built-in function, not a keyword statement as it was in legacy Python 2. Calling any function in Python requires enclosing its arguments in parentheses: print(...).",
                "probable_cause": "Using legacy Python 2 syntax 'print ...' instead of the modern Python 3 function call 'print(...)'.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Wrap the argument list in parentheses: print(...).",
                    "If printing multiple values, separate them with commas inside the parentheses: print(a, b).",
                    "For formatted text, consider using modern f-strings: print(f'Result: {value}')."
                ],
                "prevention_tip": "Always treat print() as a built-in callable function in modern Python.",
                "key_concept": "Python 2 to Python 3 Built-in Function Migration",
                "practice_exercise": "Convert the legacy statement 'print \"Total score: \", score' to valid Python 3 syntax.",
                "quiz_question": "Why does 'print \"Hello\"' raise a SyntaxError in modern Python?\nA) Single quotes are required instead\nB) In Python 3, print is a function requiring parentheses: print(\"Hello\")\nC) Python 3 removed the print capability\nD) It requires a print library import\nAnswer: B"
            }

        if "was never closed" in msg or "unexpected eof" in msg or "unclosed" in msg:
            return {
                "summary": "SyntaxError: Unclosed delimiter or unexpected end of expression",
                "explanation": "The Python parser reached the end of the line or file while an open delimiter (parenthesis '(', square bracket '[', curly brace '{', or string quotation mark) remained unclosed.",
                "probable_cause": "An opened delimiter or string literal was never closed before the end of the expression or file.",
                "affected_code": affected_code,
                "debugging_steps": [
                    f"Inspect line {line_num or 'flagged'} and ensure every opening delimiter has a matching closing delimiter.",
                    "Check string literals to ensure starting and ending quotes match (e.g. '...' or \"...\").",
                    "Verify nested function calls and collection literals are properly closed."
                ],
                "prevention_tip": "Use a code editor with delimiter matching or bracket pair colorization to catch unclosed brackets immediately.",
                "key_concept": "Balanced Delimiters and Abstract Syntax Tree Construction",
                "practice_exercise": "Fix the syntax error in 'numbers = [1, 2, sum([3, 4])'.",
                "quiz_question": "What error does Python raise when a closing parenthesis is omitted before the end of the file?\nA) IndentationError\nB) SyntaxError: unexpected EOF while parsing\nC) NameError\nD) ValueError\nAnswer: B"
            }

        return {
            "summary": "SyntaxError: Invalid syntax in Python source code",
            "explanation": "The Python interpreter encountered tokens that violate Python's formal language grammar rules. The parser could not build a valid Abstract Syntax Tree (AST).",
            "probable_cause": "Typo, misplaced operator, invalid variable assignment in an expression, or malformed syntax.",
            "affected_code": affected_code,
            "debugging_steps": [
                f"Examine line {line_num or 'flagged'} at and immediately preceding the error marker.",
                "Check for misplaced commas, operators, or keywords.",
                "Verify operators and expressions comply with standard Python syntax."
            ],
            "prevention_tip": "Run a linter (like flake8 or ruff) or rely on IDE syntax highlighting to spot syntax issues as you type.",
            "key_concept": "Formal Grammar, Tokens, and Abstract Syntax Trees",
            "practice_exercise": "Correct 'if x = 10:' to use comparison 'if x == 10:'.",
            "quiz_question": "What is the difference between '=' and '==' in Python?\nA) '=' compares values, '==' assigns\nB) '=' assigns a value to a variable, while '==' tests for equality\nC) They are identical in conditionals\nD) '==' is only for numbers\nAnswer: B"
        }

    # 2. INDENTATION ERRORS
    if cat_str == ErrorType.INDENTATION.value or "indent" in msg:
        return {
            "summary": "IndentationError: Inconsistent or missing block indentation",
            "explanation": "Python uses whitespace indentation to delimit blocks of code (suites). An IndentationError occurs when spaces or tabs are mismatched or an expected block is missing.",
            "probable_cause": "Inconsistent mixing of tabs and spaces, or omitting the required indentation following a colon header.",
            "affected_code": affected_code,
            "debugging_steps": [
                f"Inspect line {line_num or 'flagged'} and ensure the line begins with consistent 4-space indentation.",
                "Do not mix tab characters with space characters in the same source file.",
                "Ensure statements following 'def', 'if', 'for', 'while', or 'class' are indented."
            ],
            "prevention_tip": "Configure your editor to 'Insert spaces for tabs' with 4 spaces per tab (PEP 8 standard).",
            "key_concept": "Block Scoping via Significant Whitespace (Off-side Rule)",
            "practice_exercise": "Indent the body of 'for i in range(3):\\nprint(i)' so it executes inside the loop.",
            "quiz_question": "What is the PEP 8 recommended standard for Python indentation?\nA) 2 spaces\nB) 1 tab character\nC) 4 spaces per indentation level\nD) 8 spaces\nAnswer: C"
        }

    # 3. NAME / REFERENCE ERRORS
    if cat_str == ErrorType.NAME_REFERENCE.value or "nameerror" in msg or "unboundlocalerror" in msg:
        import re
        var_match = re.search(r"name '(?P<name>[^']+)'", msg, re.IGNORECASE)
        var_name = var_match.group("name") if var_match else None

        if var_name:
            summary = f"NameError: name '{var_name}' is not defined"
            explanation = f"The identifier '{var_name}' is referenced on line {line_num or 1} before it has been defined, assigned a value, or imported in the current scope."
            probable_cause = f"'{var_name}' may be undefined, misspelled, or declared in a different scope that is not accessible here."
            debugging_steps = [
                f"Define or assign '{var_name}' before this line (e.g. {var_name} = ...).",
                f"Check for typos in '{var_name}' (Python identifiers are case-sensitive).",
                f"If '{var_name}' is defined in another module or function, import it or pass it as an argument."
            ]
            practice_exercise = f"Initialize '{var_name} = 0' or assign a value before accessing '{var_name}'."
        else:
            summary = "NameError: Identifier is not defined or out of scope"
            explanation = "A NameError is raised when attempting to evaluate a variable, function, or identifier that has not been defined or is inaccessible in the current lexical scope."
            probable_cause = "The identifier is misspelled, accessed before assignment, or declared inside a different function scope."
            debugging_steps = [
                "Verify the spelling and capitalization of the variable (Python is strictly case-sensitive).",
                "Ensure the variable is initialized before any line that reads its value.",
                "If the variable is created inside another function, pass it as a parameter or return it."
            ]
            practice_exercise = "Define the required variable before calling functions that reference it."

        return {
            "summary": summary,
            "explanation": explanation,
            "probable_cause": probable_cause,
            "affected_code": affected_code,
            "debugging_steps": debugging_steps,
            "prevention_tip": "Declare and initialize variables before reference, and check spelling carefully.",
            "key_concept": "Namespace Resolution and LEGB Scope Rule (Local, Enclosing, Global, Built-in)",
            "practice_exercise": practice_exercise,
            "quiz_question": "In what order does Python resolve variable names in nested scopes?\nA) Global -> Local -> Built-in\nB) Local -> Enclosing -> Global -> Built-in (LEGB)\nC) Built-in -> Global -> Local\nD) Alphabetical order\nAnswer: B"
        }

    # 4. LOGIC RULES
    if cat_str == ErrorType.LOGIC.value or rule_id.startswith("PY_LOGIC_"):
        if rule_id == "PY_LOGIC_DISCOUNT_ADDITION" or "discount" in msg:
            evidence_detail = ""
            if finding and "actual formula result:" in finding.message:
                try:
                    paren_part = finding.message.split("(")[-1].rstrip(").")
                    evidence_detail = f" Specifically, {paren_part}."
                except Exception:
                    pass

            return {
                "summary": "Logic Warning: Discount amount added instead of subtracted",
                "explanation": (
                    "A discount amount is being added to the base price instead of subtracted. "
                    "In business logic, a discount represents a reduction in cost; adding the percentage calculation "
                    f"causes the final price to increase rather than decrease.{evidence_detail}"
                ),
                "probable_cause": "Used the addition operator '+' instead of subtraction '-' in a percentage discount formula.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Locate the discount calculation line and replace the addition operator '+' with subtraction '-'.",
                    "Verify the formula follows the standard pattern: final_price = price - (price * discount / 100) or final_price = price * (1 - discount / 100).",
                    "Verify edge cases such as 0% discount (final price equals base price) and 100% discount (final price is 0)."
                ],
                "prevention_tip": "Always test percentage-based formulas with round numbers (e.g., $1,000 with a 20% discount should yield $800, not $1,200).",
                "key_concept": "Mathematical Invariant Verification and Business Logic Testing",
                "practice_exercise": (
                    "Write a function 'apply_discount(price, discount_pct)' that validates discount_pct is between 0 and 100 "
                    "and returns 'price - (price * discount_pct / 100)'."
                ),
                "quiz_question": (
                    "If an item costs $1,000 and has a 20% discount, which formula and result are correct?\n"
                    "A) price + (price * discount / 100) -> 1200\n"
                    "B) price - (price * discount / 100) -> 800\n"
                    "C) price * (discount / 100) -> 200\n"
                    "D) price / (1 - discount / 100) -> 1250\n"
                    "Answer: B"
                )
            }

        if rule_id == "PY_LOGIC_MUTABLE_DEFAULT" or "mutable" in msg:
            return {
                "summary": "Logic Warning: Mutable default argument in function signature",
                "explanation": "In Python, default parameter values are evaluated once when the function definition is executed, not each time the function is called. Using a mutable object (like a list [] or dict {}) as a default argument means that single object is mutated and shared across every subsequent call!",
                "probable_cause": "A default argument is initialized with [] or {} instead of None.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Change the function signature to use None as sentinel: def func(item, lst=None):",
                    "Inside the function body, initialize a new collection if None: if lst is None: lst = []",
                    "This ensures each call without an explicit argument receives a brand-new list."
                ],
                "prevention_tip": "Always use immutable sentinels (such as None) as default values for collection parameters.",
                "key_concept": "Object Mutability and Function Definition Time vs Call Time Evaluation",
                "practice_exercise": "Refactor 'def add_item(item, lst=[]):\\n    lst.append(item)\\n    return lst' to use 'lst=None'.",
                "quiz_question": "Why should [] not be used as a default parameter in Python?\nA) It raises a SyntaxError\nB) The same list object is retained and shared across all future function invocations\nC) Python lists cannot hold mixed types\nD) Functions cannot return lists\nAnswer: B"
            }

        if rule_id == "PY_LOGIC_BARE_EXCEPT" or "bare except" in msg:
            return {
                "summary": "Logic Warning: Bare 'except:' catch-all hides critical errors",
                "explanation": "A bare 'except:' clause catches all exceptions including BaseException, intercepting KeyboardInterrupt (Ctrl+C) and SystemExit. This prevents normal process termination and hides typos like NameError.",
                "probable_cause": "Using 'except:' without specifying an exception class.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Replace 'except:' with 'except Exception:' to catch standard application errors while allowing system signals through.",
                    "Even better, catch specific exceptions (e.g. 'except ValueError:') that you explicitly expect."
                ],
                "prevention_tip": "Catch specific expected exceptions rather than blanket catch-alls.",
                "key_concept": "Python Exception Hierarchy (BaseException vs Exception)",
                "practice_exercise": "Replace a bare 'except:' block with 'except (ValueError, KeyError) as e:'.",
                "quiz_question": "Which of the following is intercepted by a bare 'except:' but NOT by 'except Exception:'?\nA) ValueError\nB) KeyboardInterrupt\nC) KeyError\nD) TypeError\nAnswer: B"
            }

        if rule_id == "PY_LOGIC_EQ_NONE" or "== none" in msg:
            return {
                "summary": "Logic Style: Comparison with None using equality '=='",
                "explanation": "In Python, None is a singleton object. Comparisons to singletons should always use identity comparison ('is' or 'is not') rather than equality comparison ('==' or '!=').",
                "probable_cause": "Using 'val == None' instead of 'val is None'.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Replace 'val == None' with 'val is None'.",
                    "Replace 'val != None' with 'val is not None'."
                ],
                "prevention_tip": "Follow PEP 8: Comparisons to singletons like None should always be done with 'is' or 'is not'.",
                "key_concept": "Object Identity ('is') vs Value Equality ('==')",
                "practice_exercise": "Rewrite 'if result == None:' using PEP 8 identity syntax.",
                "quiz_question": "According to PEP 8, which is the correct way to test if a variable is None?\nA) if x == None:\nB) if x is None:\nC) if x.is_none():\nD) if not x == None:\nAnswer: B"
            }

        if rule_id == "PY_LOGIC_FLOAT_EQ" or "float" in msg:
            return {
                "summary": "Logic Warning: Exact equality comparison on floating-point numbers",
                "explanation": "Floating-point numbers are stored in binary (IEEE 754), which cannot represent fractions like 0.1 exactly. Because of rounding discrepancies, expressions like 0.1 + 0.2 == 0.3 evaluate to False.",
                "probable_cause": "Comparing computed floating-point numbers with exact '=='.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Use 'math.isclose(a, b)' with a suitable tolerance.",
                    "For financial calculations requiring exact decimal arithmetic, use the 'decimal.Decimal' module."
                ],
                "prevention_tip": "Never use '==' to compare computed floating-point numbers.",
                "key_concept": "IEEE 754 Binary Floating-Point Representation and Roundoff",
                "practice_exercise": "Compare '0.1 + 0.2' and '0.3' safely using 'math.isclose()'.",
                "quiz_question": "Why does '0.1 + 0.2 == 0.3' evaluate to False in Python?\nA) Python has a bug in its addition operator\nB) Binary floating-point representation cannot represent 0.1 and 0.2 with exact decimal precision\nC) Floats are automatically converted to integers\nD) Python requires parentheses\nAnswer: B"
            }

        if rule_id == "PY_LOGIC_IS_LITERAL" or "is literal" in msg:
            return {
                "summary": "Logic Warning: Using 'is' operator with literal value",
                "explanation": "The 'is' operator checks object identity (same memory address), whereas '==' checks value equality. Using 'is' with literal strings or numbers is unreliable because Python's string interning and small integer caching are implementation-dependent details.",
                "probable_cause": "Using 'is' instead of '==' for value comparison.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Replace 'is' with '==' for value comparisons: if status == 'active':",
                    "Use 'is' only for singletons like None, True, and False."
                ],
                "prevention_tip": "Use '==' for comparing values; reserve 'is' for checking identity with singletons.",
                "key_concept": "Object Identity vs Value Equality and CPython Interning",
                "practice_exercise": "Fix 'if answer is \"yes\":' to use proper equality comparison.",
                "quiz_question": "When should the 'is' operator be used in Python?\nA) Whenever comparing two numbers\nB) Only when checking if two variables reference the exact same object in memory, or checking None\nC) Whenever comparing strings\nD) It is completely interchangeable with '=='\nAnswer: B"
            }

        if rule_id == "PY_LOGIC_BUILTIN_SHADOW" or "shadow" in msg:
            return {
                "summary": "Logic Warning: Variable name shadows a Python built-in",
                "explanation": "Variable or parameter names shadow Python's built-in types or functions (such as list, dict, str, int, id, type). This prevents subsequent code in the scope from calling or constructing those built-in types!",
                "probable_cause": "Naming a variable 'list', 'dict', 'str', or another built-in name.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Rename the variable to a descriptive name (e.g. 'items', 'user_list', 'record_dict').",
                    "Avoid using Python built-in function names as variable identifiers."
                ],
                "prevention_tip": "Use descriptive, domain-specific variable names.",
                "key_concept": "Scope Hierarchy and Built-in Name Shadowing",
                "practice_exercise": "Rename 'list = [1, 2, 3]' to 'numbers = [1, 2, 3]' so the built-in 'list()' remains callable.",
                "quiz_question": "What happens if you define a variable named 'list = [1, 2, 3]'?\nA) A SyntaxError is immediately raised\nB) The built-in list constructor is shadowed in that scope and cannot be called\nC) Python renames it automatically\nD) The variable is ignored\nAnswer: B"
            }

    # 5. TYPE ERRORS
    if cat_str == ErrorType.TYPE.value or "typeerror" in msg:
        return {
            "summary": "TypeError: Incompatible data types in operation or function call",
            "explanation": "A TypeError occurs when an operation or function is applied to an object of an inappropriate type, such as attempting to concatenate a string with an integer.",
            "probable_cause": "Performing unsupported operations between different data types without explicit type conversion.",
            "affected_code": affected_code,
            "debugging_steps": [
                "Inspect the types of the variables involved using type(x) or print debugging.",
                "Convert types explicitly (e.g. str(num) or int(text)) before combining them.",
                "Verify function call arguments match the function parameter expectations."
            ],
            "prevention_tip": "Use explicit type conversion functions or modern f-strings when combining text and numbers.",
            "key_concept": "Strong Dynamic Typing and Type Coercion",
            "practice_exercise": "Fix 'Count: ' + 10 by using an f-string: f'Count: {10}'.",
            "quiz_question": "What is the result of 'Score: ' + 42 in Python?\nA) 'Score: 42'\nB) TypeError: can only concatenate str (not \"int\") to str\nC) 'Score: '\nD) ValueError\nAnswer: B"
        }

    # 6. IMPORT ERRORS
    if cat_str == ErrorType.IMPORT.value or "importerror" in msg or "modulenotfounderror" in msg:
        return {
            "summary": "ImportError: Module or attribute cannot be located",
            "explanation": "Python could not locate the requested module in sys.path, or the specified attribute does not exist within the imported module.",
            "probable_cause": "The package is not installed in the environment, the module name is misspelled, or a circular import occurred.",
            "affected_code": affected_code,
            "debugging_steps": [
                "Install the required package via 'pip install <package_name>'.",
                "Verify the spelling and capitalization of the module and imported identifier.",
                "Ensure your local script file is not named identically to a standard library module."
            ],
            "prevention_tip": "Maintain a requirements.txt file and use virtual environments to track dependencies.",
            "key_concept": "Module Search Path (sys.path) and Package Resolution",
            "practice_exercise": "Write an import with fallback: try:\\n    import ujson as json\\nexcept ImportError:\\n    import json",
            "quiz_question": "Where does Python search for modules when an import statement executes?\nA) Only on the desktop\nB) In the directories specified in sys.path\nC) On the internet automatically\nD) Only in the current working directory\nAnswer: B"
        }

    # 7. RUNTIME ERRORS
    if cat_str == ErrorType.RUNTIME.value or "zerodivision" in msg or "indexerror" in msg or "keyerror" in msg or "attributeerror" in msg:
        if "zerodivision" in msg:
            return {
                "summary": "ZeroDivisionError: Division or modulo by zero",
                "explanation": "A ZeroDivisionError occurs when a division (/) or modulo (%) operation is attempted with a divisor of zero, which is mathematically undefined.",
                "probable_cause": "The denominator expression evaluated to 0.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Check the divisor variable before performing the operation: if divisor != 0:",
                    "Provide a sensible fallback or validation error when denominator is zero."
                ],
                "prevention_tip": "Always validate that divisors are non-zero before dividing.",
                "key_concept": "Defensive Invariants and Arithmetic Validation",
                "practice_exercise": "Write a safe division function 'safe_div(a, b)' that returns None if b == 0.",
                "quiz_question": "How can you prevent a ZeroDivisionError?\nA) Wrap the division in float()\nB) Check that the denominator is not zero before dividing\nC) Add 1 to the numerator\nD) It cannot be prevented\nAnswer: B"
            }

        if "indexerror" in msg:
            return {
                "summary": "IndexError: Sequence index out of range",
                "explanation": "An IndexError is raised when attempting to access an element of a sequence (list, tuple, string) at an index that exceeds the bounds of the collection.",
                "probable_cause": "Accessing an index >= len(sequence) or indexing into an empty collection.",
                "affected_code": affected_code,
                "debugging_steps": [
                    "Check len(collection) before indexing: if index < len(collection):",
                    "Remember that Python sequence indices are 0-indexed (0 to len - 1).",
                    "Use 'for item in collection:' when iterating rather than manual index counters."
                ],
                "prevention_tip": "Prefer direct iteration 'for item in items:' over index-based loops.",
                "key_concept": "Zero-Based Sequence Indexing and Boundary Checks",
                "practice_exercise": "Check 'if len(items) > index:' before accessing 'items[index]'.",
                "quiz_question": "In Python, if nums = [10, 20], what does nums[2] raise?\nA) None\nB) IndexError: list index out of range\nC) ValueError\nD) 0\nAnswer: B"
            }

        return {
            "summary": "Runtime Error: Unhandled exception during program execution",
            "explanation": "The code is syntactically valid, but an exception was raised while executing instructions under current runtime inputs.",
            "probable_cause": "Invalid argument, missing resource, or unexpected data state at runtime.",
            "affected_code": affected_code,
            "debugging_steps": [
                "Inspect the traceback to find the exact line and operation that raised the exception.",
                "Add defensive checks (e.g. input validation, existence checks).",
                "Use try/except blocks to handle anticipated operational edge cases."
            ],
            "prevention_tip": "Validate external data and inputs before processing.",
            "key_concept": "Runtime Exception Handling and Defensive Programming",
            "practice_exercise": "Use 'dict.get(key, default)' to safely query a dictionary without raising KeyError.",
            "quiz_question": "What is the best way to safely read a dictionary key that might not exist?\nA) d['key']\nB) d.get('key', default_value)\nC) d.find('key')\nD) d.search('key')\nAnswer: B"
        }

    # 8. DEFAULT / UNKNOWN
    return {
        "summary": f"{cat_str} detected" if cat_str != ErrorType.UNKNOWN.value else "Static Analysis Complete",
        "explanation": "Deterministic static analysis inspected the source code and error traceback. Review the findings and compiler messages to resolve the reported issue.",
        "probable_cause": "The error may stem from dynamic runtime conditions or syntax/semantic discrepancies identified in the static findings.",
        "affected_code": affected_code,
        "debugging_steps": [
            "Review the detected static analysis findings listed above.",
            "Inspect the flagged code line and verify logic flow.",
            "Test with controlled inputs to isolate the error condition."
        ],
        "prevention_tip": "Write automated unit tests to verify code behavior across representative inputs.",
        "key_concept": "Static Analysis and Test-Driven Verification",
        "practice_exercise": "Write an assertion 'assert my_func(2) == 4' to verify function correctness.",
        "quiz_question": "What is the primary advantage of static code analysis?\nA) It runs code faster\nB) It catches bugs and syntax issues early without requiring program execution\nC) It eliminates the need for any tests\nD) It generates compiled binaries\nAnswer: B"
    }
