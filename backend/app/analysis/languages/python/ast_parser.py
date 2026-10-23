import ast
import builtins
from typing import Optional, Tuple, List, Set

from backend.app.models.stages import Finding, Location
from backend.app.models.enums import ErrorType, EvidenceLevel

# Standard Python built-ins and dunder names
STANDARD_BUILTINS: Set[str] = set(dir(builtins)) | {
    "__name__", "__doc__", "__file__", "__builtins__",
    "__package__", "__loader__", "__spec__", "__annotations__",
    "__debug__"
}


def _extract_targets(node: ast.AST) -> Set[str]:
    names = set()
    if isinstance(node, ast.Name):
        names.add(node.id)
    elif isinstance(node, (ast.Tuple, ast.List)):
        for elt in node.elts:
            names.update(_extract_targets(elt))
    elif isinstance(node, ast.Starred):
        names.update(_extract_targets(node.value))
    return names


class UndefinedNameDetector(ast.NodeVisitor):
    """
    Traverses Python AST to identify the first reliably undefined / unbound identifier.
    Respects assignments, parameters, imports, class/function scopes, comprehensions,
    and built-ins.
    Guards against false positives by bailing out on star imports and dynamic execution.
    """
    def __init__(self, tree: ast.AST):
        self.tree = tree
        self.found_undefined: Optional[Tuple[str, int, int]] = None
        self.all_module_bindings: Set[str] = set()
        self.scope_stack: List[Set[str]] = []

    def check(self) -> Optional[Tuple[str, int, int]]:
        # 1. Pre-check: bail out if wildcard imports or dynamic globals exist
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom):
                if any(alias.name == '*' for alias in node.names):
                    return None
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in ('eval', 'exec', 'globals', 'locals', 'vars', '__import__'):
                    return None

        # 2. Pre-collect all top-level module bindings (functions, classes, imports, globals)
        for stmt in getattr(self.tree, "body", []):
            self._collect_stmt_bindings(stmt, self.all_module_bindings)

        # 3. Sequential traversal of module statements
        module_bound_so_far: Set[str] = set()
        self.scope_stack.append(module_bound_so_far)

        for stmt in getattr(self.tree, "body", []):
            self._visit_module_stmt(stmt, module_bound_so_far)
            if self.found_undefined:
                return self.found_undefined

        return None

    def _collect_stmt_bindings(self, stmt: ast.AST, target_set: Set[str]):
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            target_set.add(stmt.name)
        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                target_set.add(alias.asname or alias.name.split('.')[0])
        elif isinstance(stmt, ast.ImportFrom):
            for alias in stmt.names:
                target_set.add(alias.asname or alias.name)
        elif isinstance(stmt, ast.Assign):
            for target in stmt.targets:
                target_set.update(_extract_targets(target))
        elif isinstance(stmt, (ast.AugAssign, ast.AnnAssign)):
            target_set.update(_extract_targets(stmt.target))
        elif isinstance(stmt, (ast.For, ast.AsyncFor)):
            target_set.update(_extract_targets(stmt.target))
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                if item.optional_vars:
                    target_set.update(_extract_targets(item.optional_vars))

    def _visit_module_stmt(self, stmt: ast.AST, module_bound_so_far: Set[str]):
        if self.found_undefined:
            return

        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            module_bound_so_far.add(stmt.name)
            for d in stmt.decorator_list:
                self._check_expr(d)
            for default in stmt.args.defaults:
                self._check_expr(default)
            for default in stmt.args.kw_defaults:
                if default:
                    self._check_expr(default)
            self._visit_function_scope(stmt)

        elif isinstance(stmt, ast.ClassDef):
            module_bound_so_far.add(stmt.name)
            for d in stmt.decorator_list:
                self._check_expr(d)
            for b in stmt.bases:
                self._check_expr(b)
            self._visit_class_scope(stmt)

        elif isinstance(stmt, ast.Import):
            for alias in stmt.names:
                module_bound_so_far.add(alias.asname or alias.name.split('.')[0])

        elif isinstance(stmt, ast.ImportFrom):
            for alias in stmt.names:
                module_bound_so_far.add(alias.asname or alias.name)

        elif isinstance(stmt, ast.Assign):
            self._check_expr(stmt.value)
            for t in stmt.targets:
                module_bound_so_far.update(_extract_targets(t))

        elif isinstance(stmt, ast.AugAssign):
            self._check_expr(stmt.target)
            self._check_expr(stmt.value)
            module_bound_so_far.update(_extract_targets(stmt.target))

        elif isinstance(stmt, ast.AnnAssign):
            if stmt.value:
                self._check_expr(stmt.value)
            module_bound_so_far.update(_extract_targets(stmt.target))

        elif isinstance(stmt, (ast.For, ast.AsyncFor)):
            self._check_expr(stmt.iter)
            module_bound_so_far.update(_extract_targets(stmt.target))
            for s in stmt.body:
                self._visit_module_stmt(s, module_bound_so_far)
            for s in stmt.orelse:
                self._visit_module_stmt(s, module_bound_so_far)

        elif isinstance(stmt, (ast.While, ast.If)):
            self._check_expr(stmt.test)
            for s in stmt.body:
                self._visit_module_stmt(s, module_bound_so_far)
            for s in stmt.orelse:
                self._visit_module_stmt(s, module_bound_so_far)

        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                self._check_expr(item.context_expr)
                if item.optional_vars:
                    module_bound_so_far.update(_extract_targets(item.optional_vars))
            for s in stmt.body:
                self._visit_module_stmt(s, module_bound_so_far)

        elif isinstance(stmt, ast.Try):
            for s in stmt.body:
                self._visit_module_stmt(s, module_bound_so_far)
            for h in stmt.handlers:
                if h.type:
                    self._check_expr(h.type)
                if h.name:
                    module_bound_so_far.add(h.name)
                for s in h.body:
                    self._visit_module_stmt(s, module_bound_so_far)
            for s in stmt.orelse:
                self._visit_module_stmt(s, module_bound_so_far)
            for s in stmt.finalbody:
                self._visit_module_stmt(s, module_bound_so_far)

        elif isinstance(stmt, ast.Expr):
            self._check_expr(stmt.value)

        elif isinstance(stmt, (ast.Return, ast.Yield, ast.YieldFrom)):
            if getattr(stmt, 'value', None):
                self._check_expr(stmt.value)

    def _visit_function_scope(self, fn_node: ast.AST):
        fn_scope: Set[str] = set()
        args = fn_node.args
        for arg in args.args:
            fn_scope.add(arg.arg)
        if args.vararg:
            fn_scope.add(args.vararg.arg)
        for arg in args.kwonlyargs:
            fn_scope.add(arg.arg)
        if args.kwarg:
            fn_scope.add(args.kwarg.arg)
        for arg in getattr(args, 'posonlyargs', []):
            fn_scope.add(arg.arg)

        # Pre-collect local function assignments and nested functions
        for node in ast.walk(fn_node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node is not fn_node:
                fn_scope.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    fn_scope.update(_extract_targets(target))
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
                fn_scope.update(_extract_targets(node.target))
            elif isinstance(node, (ast.For, ast.AsyncFor)):
                fn_scope.update(_extract_targets(node.target))
            elif isinstance(node, (ast.With, ast.AsyncWith)):
                for item in node.items:
                    if item.optional_vars:
                        fn_scope.update(_extract_targets(item.optional_vars))
            elif isinstance(node, ast.ExceptHandler) and node.name:
                fn_scope.add(node.name)

        self.scope_stack.append(fn_scope)
        for stmt in fn_node.body:
            self._visit_inner_stmt(stmt)
            if self.found_undefined:
                break
        self.scope_stack.pop()

    def _visit_class_scope(self, class_node: ast.ClassDef):
        class_scope: Set[str] = set()
        for stmt in class_node.body:
            self._collect_stmt_bindings(stmt, class_scope)

        self.scope_stack.append(class_scope)
        for stmt in class_node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self._visit_function_scope(stmt)
            else:
                self._visit_inner_stmt(stmt)
            if self.found_undefined:
                break
        self.scope_stack.pop()

    def _visit_inner_stmt(self, stmt: ast.AST):
        if self.found_undefined:
            return

        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._visit_function_scope(stmt)
        elif isinstance(stmt, ast.ClassDef):
            self._visit_class_scope(stmt)
        elif isinstance(stmt, ast.Assign):
            self._check_expr(stmt.value)
        elif isinstance(stmt, ast.AugAssign):
            self._check_expr(stmt.value)
        elif isinstance(stmt, ast.AnnAssign):
            if stmt.value:
                self._check_expr(stmt.value)
        elif isinstance(stmt, (ast.For, ast.AsyncFor)):
            self._check_expr(stmt.iter)
            for s in stmt.body:
                self._visit_inner_stmt(s)
            for s in stmt.orelse:
                self._visit_inner_stmt(s)
        elif isinstance(stmt, (ast.While, ast.If)):
            self._check_expr(stmt.test)
            for s in stmt.body:
                self._visit_inner_stmt(s)
            for s in stmt.orelse:
                self._visit_inner_stmt(s)
        elif isinstance(stmt, (ast.With, ast.AsyncWith)):
            for item in stmt.items:
                self._check_expr(item.context_expr)
            for s in stmt.body:
                self._visit_inner_stmt(s)
        elif isinstance(stmt, ast.Try):
            for s in stmt.body:
                self._visit_inner_stmt(s)
            for h in stmt.handlers:
                if h.type:
                    self._check_expr(h.type)
                for s in h.body:
                    self._visit_inner_stmt(s)
            for s in stmt.orelse:
                self._visit_inner_stmt(s)
            for s in stmt.finalbody:
                self._visit_inner_stmt(s)
        elif isinstance(stmt, ast.Expr):
            self._check_expr(stmt.value)
        elif isinstance(stmt, (ast.Return, ast.Yield, ast.YieldFrom)):
            if getattr(stmt, 'value', None):
                self._check_expr(stmt.value)

    def _check_expr(self, expr: Optional[ast.AST]):
        if not expr or self.found_undefined:
            return

        if isinstance(expr, ast.Name):
            if isinstance(expr.ctx, ast.Load):
                self._verify_name(expr)
        elif isinstance(expr, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            comp_scope: Set[str] = set()
            for gen in expr.generators:
                self._check_expr(gen.iter)
                comp_scope.update(_extract_targets(gen.target))
                for if_expr in gen.ifs:
                    self._check_expr(if_expr)
            self.scope_stack.append(comp_scope)
            if isinstance(expr, ast.DictComp):
                self._check_expr(expr.key)
                self._check_expr(expr.value)
            else:
                self._check_expr(expr.elt)
            self.scope_stack.pop()
        elif isinstance(expr, ast.NamedExpr):
            self._check_expr(expr.value)
            target_name = expr.target.id if isinstance(expr.target, ast.Name) else None
            if target_name and self.scope_stack:
                self.scope_stack[-1].add(target_name)
        elif isinstance(expr, ast.Attribute):
            self._check_expr(expr.value)
        else:
            for child in ast.iter_child_nodes(expr):
                self._check_expr(child)

    def _verify_name(self, node: ast.Name):
        if self.found_undefined:
            return
        name = node.id
        if name in STANDARD_BUILTINS:
            return
        for scope in reversed(self.scope_stack):
            if name in scope:
                return
        if name in self.all_module_bindings:
            return

        self.found_undefined = (name, node.lineno, node.col_offset)


def parse_ast_for_errors(source_code: str) -> Tuple[Optional[Finding], List[str]]:
    """
    Parses source code into an AST.
    Returns:
    - Syntax / Indentation finding if syntax error is encountered.
    - Name / Reference finding if an undefined identifier is detected.
    - None if code parses cleanly with no unbound identifiers.
    """
    analyzer_errors = []
    try:
        tree = ast.parse(source_code)
    except SyntaxError as e:
        category = ErrorType.SYNTAX.value
        if "indent" in str(e).lower():
            category = ErrorType.INDENTATION.value

        return Finding(
            rule_id="PY_SYNTAX_001",
            category=category,
            evidence_level=EvidenceLevel.CONFIRMED,
            source="ast_parser",
            message=str(e),
            location=Location(line=e.lineno, column=e.offset)
        ), analyzer_errors
    except Exception as e:
        analyzer_errors.append(f"ast_parser internal error: {type(e).__name__}: {str(e)}")
        return None, analyzer_errors

    # Syntax parsed cleanly; check for reliably undefined names
    try:
        detector = UndefinedNameDetector(tree)
        result = detector.check()
        if result:
            name, line, col = result
            source_lines = source_code.splitlines()
            snippet = source_lines[line - 1] if 0 <= line - 1 < len(source_lines) else None
            return Finding(
                rule_id="PY_STATIC_NAME_UNDEFINED",
                category=ErrorType.NAME_REFERENCE.value,
                evidence_level=EvidenceLevel.PATTERN,
                source="ast_parser",
                message=f"NameError: name '{name}' is not defined",
                location=Location(line=line, column=col),
                snippet=snippet
            ), analyzer_errors
    except Exception as e:
        analyzer_errors.append(f"ast_name_detector internal error: {type(e).__name__}: {str(e)}")

    return None, analyzer_errors
