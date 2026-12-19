"""Safe AST-based calculator tool."""

from __future__ import annotations

import ast
import math
import operator
from typing import Any, Callable, Dict

_MAX_EXPONENT = 1000
_MAX_FACTORIAL = 200
_MAX_EXPR_LENGTH = 500

_BINARY_OPS: Dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
}

_UNARY_OPS: Dict[type, Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}

_SAFE_CONSTANTS: Dict[str, float] = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}

_SAFE_FUNCTIONS: Dict[str, Callable[..., Any]] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "sum": sum,
    "sqrt": math.sqrt,
    "cbrt": lambda x: math.copysign(abs(x) ** (1.0 / 3.0), x),
    "pow": pow,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "atan2": math.atan2,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "degrees": math.degrees,
    "radians": math.radians,
    "log": math.log,
    "log2": math.log2,
    "log10": math.log10,
    "exp": math.exp,
    "floor": math.floor,
    "ceil": math.ceil,
    "gcd": math.gcd,
    "comb": math.comb,
    "perm": math.perm,
    "hypot": math.hypot,
}


def _safe_factorial(n: Any) -> int:
    if not isinstance(n, int) or isinstance(n, bool):
        raise ValueError("factorial() requires an integer.")
    if n < 0:
        raise ValueError("factorial() is not defined for negative numbers.")
    if n > _MAX_FACTORIAL:
        raise ValueError(f"factorial() argument exceeds limit of {_MAX_FACTORIAL}.")
    return math.factorial(n)


_SAFE_FUNCTIONS["factorial"] = _safe_factorial


def _eval_node(node: ast.AST) -> Any:
    if isinstance(node, ast.Expression):
        return _eval_node(node.body)

    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        raise ValueError(f"Unsupported constant: {node.value!r}")

    if isinstance(node, ast.Name):
        if node.id in _SAFE_CONSTANTS:
            return _SAFE_CONSTANTS[node.id]
        raise ValueError(f"Unknown name: {node.id!r}")

    if isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type in _UNARY_OPS:
            return _UNARY_OPS[op_type](_eval_node(node.operand))
        raise ValueError(f"Unsupported unary operator: {op_type.__name__}")

    if isinstance(node, ast.BinOp):
        op_type = type(node.op)
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        if op_type is ast.Pow:
            if isinstance(right, (int, float)) and abs(right) > _MAX_EXPONENT:
                raise ValueError(f"Exponent exceeds limit of {_MAX_EXPONENT}.")
            return operator.pow(left, right)
        if op_type in _BINARY_OPS:
            return _BINARY_OPS[op_type](left, right)
        raise ValueError(f"Unsupported binary operator: {op_type.__name__}")

    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only direct calls to allowed math functions are supported.")
        func_name = node.func.id
        if func_name not in _SAFE_FUNCTIONS:
            raise ValueError(f"Function {func_name!r} is not allowed.")
        if node.keywords:
            raise ValueError("Keyword arguments are not supported in calculator expressions.")
        args = [_eval_node(arg) for arg in node.args]
        if func_name == "pow" and len(args) == 2 and abs(args[1]) > _MAX_EXPONENT:
            raise ValueError(f"Exponent exceeds limit of {_MAX_EXPONENT}.")
        return _SAFE_FUNCTIONS[func_name](*args)

    if isinstance(node, (ast.Tuple, ast.List)):
        return [_eval_node(elt) for elt in node.elts]

    raise ValueError(f"Unsupported expression syntax: {type(node).__name__}")


def calculate(expression: str) -> str:
    """Safely evaluate a mathematical expression and return the result as text."""
    if not isinstance(expression, str) or not expression.strip():
        return "Error: Please provide a non-empty math expression."

    cleaned = expression.strip()
    if len(cleaned) > _MAX_EXPR_LENGTH:
        return f"Error: Expression too long (max {_MAX_EXPR_LENGTH} characters)."

    # Allow ^ as a common shorthand for exponentiation only if not ambiguous? Keep Python ** standard.
    try:
        tree = ast.parse(cleaned, mode="eval")
        result = _eval_node(tree)
        if isinstance(result, float) and result.is_integer() and abs(result) < 1e15:
            return f"{cleaned} = {int(result)}"
        return f"{cleaned} = {result}"
    except ZeroDivisionError:
        return "Error: Division by zero."
    except (SyntaxError, ValueError, OverflowError, TypeError) as exc:
        return f"Error evaluating expression: {exc}"

