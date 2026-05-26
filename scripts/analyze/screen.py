"""Cross-ticker screening.

Rules are evaluated with a small AST-based expression interpreter — NEVER eval().
Allowed:
- variable names from the row dict (e.g. vol_90d, ytd_return, mdd_90d, year_return,
  ret_1d, last_close)
- numeric literals
- comparisons: <, <=, >, >=, ==, !=
- boolean ops: and, or, not
- arithmetic: + - * /
- unary minus
- parentheses

Anything else (function calls, attribute access, names not in the row) raises.
"""

from __future__ import annotations

import ast
import operator as op
from typing import Any

_CMP_OPS = {
    ast.Lt: op.lt,
    ast.LtE: op.le,
    ast.Gt: op.gt,
    ast.GtE: op.ge,
    ast.Eq: op.eq,
    ast.NotEq: op.ne,
}

_BIN_OPS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
}


PRESETS: dict[str, str] = {
    "high-vol": "vol_90d > 0.30",
    "low-vol": "vol_90d < 0.15",
    "oversold": "ytd_return < -0.10",
    "drawdown": "mdd_90d < -0.15",
    "winners": "year_return > 0.20",
    "losers": "year_return < -0.10",
}


class RuleError(ValueError):
    pass


def _eval(node: ast.AST, row: dict[str, Any]) -> Any:
    if isinstance(node, ast.Expression):
        return _eval(node.body, row)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float, bool)):
            return node.value
        raise RuleError(f"unsupported constant: {node.value!r}")
    if isinstance(node, ast.Name):
        if node.id not in row:
            raise RuleError(f"unknown variable: {node.id!r}")
        return row[node.id]
    if isinstance(node, ast.BoolOp):
        values = [_eval(v, row) for v in node.values]
        if isinstance(node.op, ast.And):
            return all(values)
        if isinstance(node.op, ast.Or):
            return any(values)
        raise RuleError(f"unsupported bool op: {type(node.op).__name__}")
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, row)
        if isinstance(node.op, ast.Not):
            return not v
        if isinstance(node.op, ast.USub):
            return -v
        if isinstance(node.op, ast.UAdd):
            return +v
        raise RuleError(f"unsupported unary op: {type(node.op).__name__}")
    if isinstance(node, ast.BinOp):
        fn = _BIN_OPS.get(type(node.op))
        if fn is None:
            raise RuleError(f"unsupported binary op: {type(node.op).__name__}")
        return fn(_eval(node.left, row), _eval(node.right, row))
    if isinstance(node, ast.Compare):
        left = _eval(node.left, row)
        for opnode, comparator in zip(node.ops, node.comparators):
            right = _eval(comparator, row)
            fn = _CMP_OPS.get(type(opnode))
            if fn is None:
                raise RuleError(f"unsupported compare op: {type(opnode).__name__}")
            try:
                if not fn(left, right):
                    return False
            except TypeError:
                # NaN / None comparisons → exclude
                return False
            left = right
        return True
    raise RuleError(f"unsupported expression node: {type(node).__name__}")


def compile_rule(expr: str) -> ast.AST:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise RuleError(f"invalid rule syntax: {e}") from e
    return tree


def evaluate(expr: str, row: dict[str, Any]) -> bool:
    """Evaluate `expr` against `row`. Returns False on NaN / missing comparand."""
    tree = compile_rule(expr)
    res = _eval(tree, row)
    return bool(res)


def resolve_preset(name: str) -> str:
    if name not in PRESETS:
        raise RuleError(f"unknown preset {name!r}. choices: {sorted(PRESETS)}")
    return PRESETS[name]
