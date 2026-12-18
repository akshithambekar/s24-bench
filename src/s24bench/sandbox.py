"""Bounded arithmetic expressions; statements and Python execution are unavailable."""
import ast
import operator


_BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
           ast.Div: operator.truediv, ast.FloorDiv: operator.floordiv,
           ast.Mod: operator.mod, ast.Pow: operator.pow}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_MAX_VALUE = 1e100


def run_python(source, *, timeout_seconds=5, memory_bytes=128_000_000):
    """Evaluate one arithmetic expression under strict syntax and size bounds."""
    if not isinstance(source, str):
        raise TypeError("source must be text")
    if timeout_seconds <= 0 or memory_bytes <= 0:
        raise ValueError("resource limits must be positive")
    if len(source) > 4096:
        raise ValueError("expression is too large")
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise ValueError("invalid arithmetic expression") from exc
    if sum(1 for _ in ast.walk(tree)) > 100:
        raise ValueError("expression has too many operations")

    def visit(node, depth=0):
        if depth > 12:
            raise ValueError("expression is too deeply nested")
        if isinstance(node, ast.Expression):
            return visit(node.body, depth + 1)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            value = node.value
        elif isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
            left, right = visit(node.left, depth + 1), visit(node.right, depth + 1)
            if isinstance(node.op, ast.Pow) and abs(right) > 12:
                raise ValueError("exponent is too large")
            try:
                value = _BINARY[type(node.op)](left, right)
            except (ArithmeticError, OverflowError) as exc:
                raise ValueError("arithmetic operation failed") from exc
        elif isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            value = _UNARY[type(node.op)](visit(node.operand, depth + 1))
        else:
            raise ValueError("only arithmetic expressions are allowed")
        if type(value) not in (int, float) or abs(value) > _MAX_VALUE:
            raise ValueError("numeric result exceeds bounds")
        return value

    return visit(tree)
