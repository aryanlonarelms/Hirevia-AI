"""Static analysis of one Python file with the `ast` module. The code is parsed, never run or imported.

`analyze_isolated` does the parsing in a throwaway interpreter with a timeout, so hostile or
pathological input cannot hang or crash the Streamlit process. Standard library only.
"""
import ast
import json
import os
import subprocess
import sys
import warnings

if __name__ == "__main__":  # the worker starts with an empty import path for this project
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from careerlens import evidence_rules as rules

MAX_NODES = 60_000
MAX_HITS_PER_TECHNOLOGY = 30
MAX_DEPTH = 25
TIMEOUT_SECONDS = 8
MEMORY_LIMIT = 512 * 1024 * 1024


class AnalysisTimeout(RuntimeError):
    """The parser did not finish. Not a property of the file worth caching."""


class _Scope:
    def __init__(self, parent=None, is_class=False, self_name="", inline=""):
        self.parent, self.is_class, self.self_name = parent, is_class, self_name
        self.inline = inline  # "lambda" or "comprehension": a scope written inside an expression
        self.names = {}       # name -> list of bindings
        self.attributes = {}  # class scope only: self.<name> -> list of bindings

    def bind(self, name, *binding):
        self.names.setdefault(name, []).append(binding or ("opaque",))

    def class_of(self, name):
        """The class, if `name` is the first argument of the method this code is written in."""
        scope = self
        while scope.inline and name not in scope.names:
            scope = scope.parent
        return scope.parent if name == scope.self_name and scope.parent and scope.parent.is_class else None

    @property
    def module(self):
        scope = self
        while scope.parent:
            scope = scope.parent
        return scope


class _Resolver:
    """Follows names back to imports. Anything bound in two different ways is treated as unknown."""

    def __init__(self):
        self.active = set()
        self.known = {}  # without this, chains of reassignments take exponential time

    def qualify(self, node, scope, depth=0):
        if depth > MAX_DEPTH:
            return None
        if isinstance(node, ast.Name):
            return self.lookup(node.id, scope, depth)
        if isinstance(node, ast.Attribute):
            owner = node.value
            cls = scope.class_of(owner.id) if isinstance(owner, ast.Name) else None
            if cls:
                return self.agree(cls.attributes.get(node.attr), depth)
            base = self.qualify(owner, scope, depth + 1)
            return f"{base}.{node.attr}" if base else None
        if isinstance(node, ast.Call):
            called = self.qualify(node.func, scope, depth + 1)
            return self.result_of(called) if called else None
        if isinstance(node, ast.Await):
            return self.qualify(node.value, scope, depth + 1)
        return None

    @staticmethod
    def result_of(called):
        if called in rules.RETURN_TYPES:
            return rules.RETURN_TYPES[called]
        if called.rsplit(".", 1)[-1][:1].isupper() and rules.used_technologies(called):
            return called  # constructing a library class yields an instance of it
        return None

    def lookup(self, name, scope, depth):
        current = scope
        while current:
            if name in current.names and (current is scope or not current.is_class):
                return self.agree(current.names[name], depth)
            current = current.parent
        return None

    def agree(self, bindings, depth):
        key = id(bindings)
        if key not in self.known:
            self.known[key] = self.resolve_all(bindings, depth)
        return self.known[key]

    def resolve_all(self, bindings, depth):
        found = set()
        for binding in bindings or ():
            kind = binding[0]
            if kind == "import":
                found.add(binding[1])
                continue
            if kind == "opaque":
                return None
            key = id(binding[1])
            if key in self.active:
                return None
            self.active.add(key)
            try:
                value = self.qualify(binding[1], binding[2], depth + 1)
            finally:
                self.active.discard(key)
            if not value:
                return None
            found.add(value)
        return found.pop() if len(found) == 1 else None


class _Collector:
    """Iterative walk (no recursion limit to exhaust) that records scopes and places of interest."""

    def __init__(self):
        self.imports, self.calls, self.references, self.bases, self.constructs = [], [], [], [], []
        self.module = _Scope()

    def construct(self, label, rule, node):
        self.constructs.append((label, rule, node.lineno))

    def run(self, tree):
        stack, count = [(child, self.module) for child in reversed(tree.body)], 0
        while stack:
            node, scope = stack.pop()
            count += 1
            if count > MAX_NODES:
                raise MemoryError("too many syntax nodes")
            children = self.visit(node, scope)
            if children is None:
                children = [(child, scope) for child in ast.iter_child_nodes(node)]
            stack.extend(reversed(children))

    def bind_target(self, target, value, scope):
        if isinstance(target, ast.Name):
            if value is None:
                scope.bind(target.id)
            else:
                scope.bind(target.id, "value", value, scope)
        elif isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) \
                and scope.class_of(target.value.id):
            binding = ("value", value, scope) if value is not None else ("opaque",)
            scope.class_of(target.value.id).attributes.setdefault(target.attr, []).append(binding)
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self.bind_target(element, None, scope)
        elif isinstance(target, ast.Starred):
            self.bind_target(target.value, None, scope)

    def visit(self, node, scope):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            self.visit_import(node, scope)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return self.visit_function(node, scope)
        elif isinstance(node, ast.ClassDef):
            return self.visit_class(node, scope)
        elif isinstance(node, ast.Call):
            self.calls.append((node, scope))
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                self.bind_target(target, node.value, scope)
        elif isinstance(node, ast.AnnAssign):
            self.construct("Type annotations", "PY.TYPES", node)
            # An assigned value is what the name holds; the annotation is only trusted when there is none.
            self.bind_target(node.target, node.annotation if node.value is None else node.value, scope)
        elif isinstance(node, ast.AugAssign):
            self.bind_target(node.target, None, scope)
        elif isinstance(node, ast.NamedExpr):
            owner = scope
            while owner.inline == "comprehension":  # := binds in the scope around the comprehension
                owner = owner.parent
            self.bind_target(node.target, None, owner)
        elif isinstance(node, (ast.For, ast.AsyncFor)):
            self.bind_target(node.target, None, scope)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            self.construct("Context manager", "PY.CONTEXT", node)
            for item in node.items:
                if item.optional_vars is not None:
                    self.bind_target(item.optional_vars, item.context_expr, scope)
        elif isinstance(node, (ast.Try, getattr(ast, "TryStar", ast.Try))):
            if node.handlers:
                self.construct("Exception handling", "PY.EXCEPT", node)
        elif isinstance(node, ast.ExceptHandler) and node.name:
            scope.bind(node.name)
        elif isinstance(node, ast.Assert):
            self.construct("Assert statement", "PY.ASSERT", node)
        elif isinstance(node, ast.Global):
            for name in node.names:
                scope.module.bind(name)
        elif isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            scope.bind(node.name)
        elif isinstance(node, ast.Lambda):
            return self.visit_lambda(node, scope)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            return self.visit_comprehension(node, scope)
        return None

    def visit_lambda(self, node, scope):
        inner, args = _Scope(scope, inline="lambda"), node.args
        for arg in args.posonlyargs + args.args + args.kwonlyargs + [a for a in (args.vararg, args.kwarg) if a]:
            inner.bind(arg.arg)
        defaults = args.defaults + [d for d in args.kw_defaults if d]  # evaluated where the lambda is written
        return [(default, scope) for default in defaults] + [(node.body, inner)]

    def visit_comprehension(self, node, scope):
        inner = _Scope(scope, inline="comprehension")
        inside = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
        for index, generator in enumerate(node.generators):
            self.bind_target(generator.target, None, inner)
            inside += [generator.target, *generator.ifs]
            if index:
                inside.append(generator.iter)
        # Only the first iterable is evaluated outside the comprehension.
        return [(node.generators[0].iter, scope)] + [(child, inner) for child in inside]

    def visit_import(self, node, scope):
        if isinstance(node, ast.ImportFrom) and node.level:
            for alias in node.names:  # relative import: a module of this repository
                scope.bind(alias.asname or alias.name)
            return
        for alias in node.names:
            if isinstance(node, ast.Import):
                module = alias.name
                bound, target = (alias.asname, alias.name) if alias.asname else (alias.name.split(".")[0],) * 2
            else:
                module = node.module if alias.name == "*" else f"{node.module}.{alias.name}"
                bound, target = alias.asname or alias.name, module
            if bound != "*":
                scope.bind(bound, "import", target)
            self.imports.append((module, alias.lineno))

    def visit_function(self, node, scope):
        scope.bind(node.name)
        is_async = isinstance(node, ast.AsyncFunctionDef)
        self.construct("Async function" if is_async else "Function definition", "PY.ASYNC" if is_async else "PY.FUNC", node)
        if node.name.startswith("test_"):
            self.construct("Test function pattern", "PY.TEST", node)
        arguments = node.args.posonlyargs + node.args.args
        self_name = arguments[0].arg if scope.is_class and arguments else ""
        inner = _Scope(scope, self_name=self_name)
        for arg in arguments + node.args.kwonlyargs + [a for a in (node.args.vararg, node.args.kwarg) if a]:
            if arg.annotation is not None and arg is not node.args.vararg and arg is not node.args.kwarg:
                inner.bind(arg.arg, "value", arg.annotation, scope)
            else:
                inner.bind(arg.arg)
        annotations = [a.annotation for a in arguments + node.args.kwonlyargs if a.annotation is not None]
        if annotations or node.returns is not None:
            self.construct("Type annotations", "PY.TYPES", node)
        self.decorators(node, scope)
        outer = node.decorator_list + node.args.defaults + [d for d in node.args.kw_defaults if d] \
            + annotations + ([node.returns] if node.returns else [])
        return [(child, scope) for child in outer] + [(child, inner) for child in node.body]

    def visit_class(self, node, scope):
        scope.bind(node.name)
        self.construct("Class definition", "PY.CLASS", node)
        parents = [b for b in node.bases if not (isinstance(b, ast.Name) and b.id == "object")]
        if parents:
            self.construct("Class inheritance", "PY.INHERIT", node)
            self.bases.extend((base, scope) for base in parents)
        self.decorators(node, scope)
        inner = _Scope(scope, is_class=True)
        outer = node.decorator_list + node.bases + [k.value for k in node.keywords]
        return [(child, scope) for child in outer] + [(child, inner) for child in node.body]

    def decorators(self, node, scope):
        for decorator in node.decorator_list:
            self.construct("Decorator", "PY.DECORATOR", decorator)
            if not isinstance(decorator, ast.Call):  # decorator calls are already counted as calls
                self.references.append((decorator, scope))


def analyze_source(source: bytes) -> dict:
    """Return {"status": ..., "hits": [...]}. A hit is one operation with its first line and a count."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(source)
        collector = _Collector()
        collector.run(tree)
        hits = {}

        def add(tech, kind, operation, line, rule):
            hit = hits.setdefault((tech, kind, operation), dict(tech=tech, kind=kind, operation=operation[:120],
                                                                 line=line, rule=rule, count=0))
            hit["count"] += 1
            hit["line"] = min(hit["line"], line)

        for module, line in collector.imports:
            add("python", "import", "import statement", line, "PY.IMPORT")
            for tech in rules.imported_technologies(module):
                add(tech.id, "import", f"import {module}", line, f"{tech.id.upper()}.IMPORT")
        for label, rule, line in collector.constructs:
            add("python", "use", label, line, rule)

        resolver = _Resolver()
        for node, scope in collector.calls:
            line = node.func.end_lineno or node.lineno
            add("python", "use", "Method call" if isinstance(node.func, ast.Attribute) else "Function call",
                line, "PY.CALL")
            qualified = resolver.qualify(node.func, scope)
            for tech in rules.used_technologies(qualified) if qualified else ():
                add(tech.id, "use", f"{qualified}()", line, f"{tech.id.upper()}.CALL")
        for group, rule, label in ((collector.references, "DECORATOR", "decorator @{}"),
                                   (collector.bases, "SUBCLASS", "subclass of {}")):
            for node, scope in group:
                qualified = resolver.qualify(node, scope)
                for tech in rules.used_technologies(qualified) if qualified else ():
                    add(tech.id, "use", label.format(qualified), node.lineno, f"{tech.id.upper()}.{rule}")

        # The cap is per technology, so a busy file can never hide a whole technology. Uses come first.
        kept, per_technology = [], {}
        for hit in sorted(hits.values(), key=lambda h: (h["tech"], h["kind"] != "use", h["line"])):
            per_technology[hit["tech"]] = per_technology.get(hit["tech"], 0) + 1
            if per_technology[hit["tech"]] <= MAX_HITS_PER_TECHNOLOGY:
                kept.append(hit)
        return {"status": "ok", "hits": kept}
    except (SyntaxError, ValueError):  # ValueError: null bytes
        return {"status": "syntax_error", "hits": []}
    except (RecursionError, MemoryError, SystemError):
        return {"status": "too_complex", "hits": []}


def analyze_isolated(source: bytes, timeout: float = TIMEOUT_SECONDS) -> dict:
    """Run analyze_source in a separate interpreter that receives no environment secrets."""
    interpreter = getattr(sys, "_base_executable", "") or sys.executable
    environment = {key: os.environ[key] for key in ("SYSTEMROOT",) if key in os.environ}
    try:
        done = subprocess.run([interpreter, "-I", "-S", os.path.abspath(__file__)], input=source,
                              capture_output=True, timeout=timeout, env=environment, check=False)
    except subprocess.TimeoutExpired as error:
        raise AnalysisTimeout("Analysis took too long.") from error
    except OSError as error:
        raise AnalysisTimeout("The isolated parser could not be started.") from error
    if done.returncode != 0:  # crashed or killed by a resource limit
        return {"status": "too_complex", "hits": []}
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"status": "too_complex", "hits": []}


def _limit_resources():
    try:
        import resource  # not available on Windows
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY_LIMIT, MEMORY_LIMIT))
        resource.setrlimit(resource.RLIMIT_CPU, (TIMEOUT_SECONDS, TIMEOUT_SECONDS))
    except (ImportError, OSError, ValueError):
        pass


if __name__ == "__main__":
    _limit_resources()
    sys.stdout.write(json.dumps(analyze_source(sys.stdin.buffer.read())))
