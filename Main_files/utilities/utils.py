"""
utils.py — Argentum Utility Layer

Changes vs. original:
• ExpressionEvaluator now delegates complex symbolic expressions
  (integrate, diff, solve, limit, series …) to SymPy before falling
  back to simpleeval, so Quick Calc handles ∫ sin(x)dx, etc.
• DatabaseManager.clear_history() now resets the SQLite autoincrement
  counter so new entries start from ID 1 after a clear-all.
• QuantLib removed — no ql.* usage anywhere.
• Minor import cleanup.
"""

import re
import math
import sqlcipher3 as sqlite3
import datetime
from decimal import Decimal, InvalidOperation
from simpleeval import simple_eval
import sympy as sp
import os
from contextlib import redirect_stdout
from functools import wraps

# --- PyQt6 Imports for UI utilities ---
from PyQt6.QtGui import QSyntaxHighlighter, QTextCharFormat, QColor
from PyQt6.QtCore import QRegularExpression

from Aesthetics.Aesthetic import colour_pallet


# ─────────────────────────────────────────────────────────────────────────────
# 1.  UNIFIED SYMBOL CONVERSION, BRACKET VALIDATION & EXPRESSION EVALUATION
# ─────────────────────────────────────────────────────────────────────────────
from sympy.parsing.sympy_parser import (
    parse_expr, standard_transformations, rationalize
)

_RATIONAL_TRANSFORMS = standard_transformations + (rationalize,)

# Protected identifiers that must NEVER receive an implicit '*' before '('
_SYMPY_FUNCS = {
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
    "arcsin", "arccos", "arctan",
    "sinh", "cosh", "tanh", "asinh", "acosh", "atanh",
    "exp", "log", "ln", "log10", "log2", "sqrt", "cbrt",
    "abs", "Abs", "ceil", "ceiling", "floor", "sign", "factorial",
    "integrate", "diff", "solve", "limit", "series",
    "Sum", "Product", "Integral",
    "pi", "E", "oo", "zoo", "nan",
    "Rational", "Integer", "Float", "Decimal",
    # SheetEngine statistical & aggregate operators
    "cdf", "sf", "quantile", "invcdf", "var", "tvar", "stoploss",
    "mean", "std", "fit", "fitgmm", "bestfit", "bayesupdate",
    "sum", "avg", "average", "min", "max", "count",
}
_LOWER_PROTECTED_FUNCS = {f.lower() for f in _SYMPY_FUNCS}

_BRACKET_MAP = str.maketrans({"[": "(", "]": ")", "{": "(", "}": ")"})

_UNICODE_MAP = {
    "∫": "integrate",
    "π": "pi",
    "∞": "oo",
    "×": "*",
    "÷": "/",
    "−": "-",   # Unicode minus U+2212
    "–": "-",   # En-dash
    "·": "*",   # Middle dot
    "²": "**2",
    "³": "**3",
}

# Single-letter financial variables that otherwise collide with SymPy built-ins
# (sp.I = sqrt(-1), sp.N = evalf, sp.S = sympify, sp.O = Big-O, sp.Q = query)
# Note: 'e' and 'E' remain Euler's constant unless shadowed explicitly.
_VAR_COLLISION_OVERRIDES = {
    k: sp.Symbol(k, real=True) for k in ("I", "N", "S", "O", "Q")
}

_CELL_TOKEN_RE = re.compile(r"\b([A-Za-z]+[1-9]\d*)\b(?!\s*\()")


def validate_brackets(text: str) -> tuple[bool, str, int | None]:
    """
    Stack-verifies (), [], and {} matching before parsing.
    Returns (is_valid, message, offending_index_or_None).
    """
    pairs = {")": "(", "]": "[", "}": "{"}
    expected_close = {"(": ")", "[": "]", "{": "}"}
    stack: list[tuple[str, int]] = []

    for idx, ch in enumerate(text):
        if ch in "([{":
            stack.append((ch, idx))
        elif ch in ")]}":
            if not stack:
                return False, f"Unexpected closing '{ch}' at position {idx + 1}", idx
            opener, open_idx = stack.pop()
            if opener != pairs[ch]:
                return (
                    False,
                    f"Mismatched '{opener}' (pos {open_idx + 1}) closed by '{ch}' (pos {idx + 1})",
                    idx,
                )

    if stack:
        opener, open_idx = stack[-1]
        return (
            False,
            f"Unclosed '{opener}' at position {open_idx + 1} (expected '{expected_close[opener]}')",
            open_idx,
        )
    return True, "Brackets balanced", None


def _insert_mult_before_paren(match: re.Match) -> str:
    prefix = match.group(1)
    if prefix.lower() in _LOWER_PROTECTED_FUNCS:
        return f"{prefix}("
    return f"{prefix}*("


def _wrap_postfix_op(text: str, op_char: str, wrapper_fn) -> str:
    """Safely converts postfix ! or % on parenthesized groups and atoms."""
    target = f"){op_char}"
    while target in text:
        idx = text.find(target)
        if op_char == "!" and idx + 2 < len(text) and text[idx + 2] == "=":
            break
        depth = 0
        start = idx
        while start >= 0:
            if text[start] == ")":
                depth += 1
            elif text[start] == "(":
                depth -= 1
                if depth == 0:
                    break
            start -= 1
        if start < 0:
            break
        inner = text[start:idx + 1]
        text = text[:start] + wrapper_fn(inner) + text[idx + 2:]

    pat = (
        r"(\d+(?:\.\d+)?|[a-zA-Z_]\w*)!(?!=)"
        if op_char == "!"
        else r"(\d+(?:\.\d+)?|[a-zA-Z_]\w*)%"
    )
    return re.sub(pat, lambda m: wrapper_fn(m.group(1)), text)


def symbol_conversion(text: str, use_decimal: bool = True) -> str:
    """
    Unified mathematical text normalizer used by Quick Calc, Variable Calc,
    and SheetEngine.

    Pipeline
    --------
    0. Bracket unification      ([], {} -> ())
    1. Radical normalization    (√9 -> sqrt(9), √(x+1) -> sqrt(x+1))
    2. Unicode aliases          (π -> pi, × -> *, ÷ -> /, − -> -, ² -> **2)
    3. Precedence-safe ops      (^ -> **, 5! -> factorial(5), 50% -> (50*0.01))
    4. Context-aware impl mult  ([3+5][4+7], 2π, 2A1, x(x+1), protecting sin/atan2/log10)
    5. Atomic Decimal wrapping  (1e-5 -> Decimal("1e-5"), skipping A1/log10 digits)
    """
    # 0. Bracket unification
    text = text.translate(_BRACKET_MAP)

    # 1. Radical √ handling (bare atom vs grouped)
    text = re.sub(r"√\s*(\d+(?:\.\d+)?|[a-zA-Z_]\w*)(?!\s*\()", r"sqrt(\1)", text)
    text = text.replace("√", "sqrt")

    # 2. Unicode shortcuts
    for uni, repl in _UNICODE_MAP.items():
        text = text.replace(uni, repl)

    # 3. Power, postfix factorial, precedence-safe percentage
    text = text.replace("^", "**")
    text = _wrap_postfix_op(text, "!", lambda s: f"factorial({s})")
    text = _wrap_postfix_op(text, "%", lambda s: f"({s}*0.01)")

    # 4. Implicit multiplication
    text = re.sub(r"\)\s*\(", ")*(", text)
    text = re.sub(
        r"([a-zA-Z_]\w*|\d+(?:\.\d+)?)\s*\(",
        _insert_mult_before_paren,
        text,
    )
    text = re.sub(r"\)\s*(\d|[a-zA-Z_])", r")*\1", text)
    # Digit before letter/identifier, protecting scientific notation (1e-5) and identifier digits (log10)
    text = re.sub(
        r"(?<![a-zA-Z_\d])(\d+(?:\.\d+)?)(?!(?:[eE][+-]?\d))\s*([a-zA-Z_])",
        r"\1*\2",
        text,
    )

    if use_decimal:
        text = re.sub(
            r'(?<![\w.])(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(?![\w.])',
            lambda m: f'Decimal("{m.group(0)}")',
            text,
        )

    return text


_SYMPY_KEYWORDS = re.compile(
    r'\b(integrate|diff|solve|limit|series|Sum|Product|Integral'
    r'|Rational|oo|zoo|nan)\b|\binfty\b|\binfinity\b|d/dx|∫',
    re.IGNORECASE,
)


def _safe_float_fn(fn):
    """Wraps math.* callables so Decimal inputs never crash and float outputs return Decimal."""
    def _wrapped(*args):
        res = fn(*(float(a) for a in args))
        return Decimal(str(res)) if isinstance(res, (int, float)) else res
    return _wrapped


def _safe_factorial(x):
    val = float(x)
    if val < 0 or val != int(val):
        return Decimal(str(math.gamma(val + 1.0)))
    return Decimal(math.factorial(int(val)))


class ExpressionEvaluator:
    """
    Precision expression evaluator unifying simpleeval (fast Decimal arithmetic)
    and SymPy (exact rationals, calculus, symbolic AST parsing).
    """

    def __init__(self):
        # Coerce math.* callables cleanly to Decimal so 2*sin(0.5) never raises Decimal*float TypeError
        self.safe_math = {
            k: _safe_float_fn(v)
            for k, v in math.__dict__.items()
            if not k.startswith("__") and callable(v)
        }
        self.functions = {
            "Decimal": Decimal,
            **self.safe_math,
            "abs": lambda x: abs(x),
            "ln": _safe_float_fn(math.log),
            "ceil": lambda x: Decimal(math.ceil(x)),
            "ceiling": lambda x: Decimal(math.ceil(x)),
            "floor": lambda x: Decimal(math.floor(x)),
            "factorial": _safe_factorial,
        }
        # High-precision Decimal constants prevent Decimal("2") * float(pi) crashes
        self.names = {
            "pi": Decimal("3.141592653589793238462643383"),
            "e":  Decimal("2.718281828459045235360287471"),
            "E":  Decimal("2.718281828459045235360287471"),
            "inf": Decimal("Infinity"),
            "nan": Decimal("NaN"),
        }

        # Complete SymPy namespace with palette aliases (ceil, abs, log10, log2)
        self._sp_ns = {
            **{name: getattr(sp, name) for name in dir(sp) if not name.startswith("_")},
            "pi": sp.pi, "e": sp.E, "E": sp.E,
            "oo": sp.oo, "inf": sp.oo,
            "ln": sp.log,
            "log10": lambda x: sp.log(x, 10),
            "log2":  lambda x: sp.log(x, 2),
            "ceil":  sp.ceiling,
            "abs":   sp.Abs,
            "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
        }

    def _build_ns(self, clean: str, mode: str, extra_vars: dict | None = None) -> dict:
        ns = dict(self._sp_ns)
        match mode:
            case "variable":
                ns.update(_VAR_COLLISION_OVERRIDES)
            case "sheet":
                # Bind every Excel cell address (including E1!) to a pure sp.Symbol
                for tok in _CELL_TOKEN_RE.findall(clean):
                    ns[tok] = sp.Symbol(tok.upper())
                for fn in (
                    "CDF", "SF", "QUANTILE", "INVCDF", "VAR", "TVAR", "STOPLOSS",
                    "MEAN", "STD", "FIT", "FITGMM", "BESTFIT", "BAYESUPDATE",
                    "SUM", "AVG", "AVERAGE", "MIN", "MAX", "COUNT",
                ):
                    ns[fn] = sp.Function(fn)
                    ns[fn.lower()] = sp.Function(fn)
        if extra_vars:
            for k, v in extra_vars.items():
                try:
                    ns[k] = sp.Rational(str(v))
                except Exception:
                    ns[k] = sp.sympify(str(v))
        return ns

    def parse_equation_parts(
        self,
        expression: str,
        evaluate: bool = True,
        mode: str = "variable",
    ) -> tuple[sp.Expr, sp.Expr | None]:
        """
        Parses either 'LHS = RHS' (returning (lhs, rhs)) or a zero-form expression
        (returning (expr, None)). Validates bracket balance first.
        """
        ok, msg, _ = validate_brackets(expression)
        if not ok:
            raise ValueError(msg)

        clean = symbol_conversion(expression.strip(), use_decimal=False)
        ns = self._build_ns(clean, mode=mode)

        if "=" in clean and not any(op in clean for op in ("==", "!=", "<=", ">=")):
            parts = clean.split("=")
            if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                raise ValueError("Equation must have one expression on each side of '='.")
            lhs = parse_expr(
                parts[0].strip(), local_dict=ns,
                transformations=_RATIONAL_TRANSFORMS, evaluate=evaluate,
            )
            rhs = parse_expr(
                parts[1].strip(), local_dict=ns,
                transformations=_RATIONAL_TRANSFORMS, evaluate=evaluate,
            )
            return lhs, rhs

        expr = parse_expr(
            clean, local_dict=ns,
            transformations=_RATIONAL_TRANSFORMS, evaluate=evaluate,
        )
        return expr, None

    def parse_symbolic(
        self,
        expression: str,
        evaluate: bool = True,
        allow_equation: bool = False,
        mode: str = "calc",
        extra_vars: dict | None = None,
    ) -> sp.Expr:
        """
        Cleans human math syntax via symbol_conversion (no Decimal wrapping)
        and returns an exact SymPy AST with Rational constants.
        """
        ok, msg, _ = validate_brackets(expression)
        if not ok:
            raise ValueError(msg)

        if allow_equation:
            lhs, rhs = self.parse_equation_parts(expression, evaluate=evaluate, mode=mode)
            return sp.Add(lhs, -rhs, evaluate=evaluate) if rhs is not None else lhs

        clean = symbol_conversion(expression.strip(), use_decimal=False)
        ns = self._build_ns(clean, mode=mode, extra_vars=extra_vars)
        try:
            return parse_expr(
                clean, local_dict=ns,
                transformations=_RATIONAL_TRANSFORMS, evaluate=evaluate,
            )
        except Exception as exc:
            raise ValueError(f"Cannot parse expression: {expression!r} -> {exc}")

    def evaluate_symbolic_and_numeric(
        self, expression: str, extra_vars: dict | None = None
    ) -> tuple[sp.Expr | None, float | Decimal | complex]:
        """
        Returns (exact_sympy_expr_or_None, numeric_value) so Quick Calc's LaTeX tape
        can display exact closed forms (e.g. 2*pi, 1/3, 2*sqrt(2)) alongside rounded decimals.
        """
        expr = expression.strip()
        if not expr:
            raise ValueError("Empty expression")

        ok, msg, _ = validate_brackets(expr)
        if not ok:
            raise ValueError(msg)

        try:
            sym_val = self.parse_symbolic(expr, evaluate=True, mode="calc", extra_vars=extra_vars)
            if hasattr(sym_val, "doit"):
                sym_val = sym_val.doit()
            if isinstance(sym_val, (sp.sets.FiniteSet, sp.sets.EmptySet)):
                sols = [complex(s.evalf(30)) for s in sym_val]
                if not sols:
                    raise ValueError("No solution found.")
                num = sols[0].real if abs(sols[0].imag) < 1e-15 else sols[0]
                return sym_val, num
            if isinstance(sym_val, list):
                if not sym_val:
                    raise ValueError("No solution found.")
                sols = [complex(sp.N(r, 30)) for r in sym_val]
                num = sols[0].real if abs(sols[0].imag) < 1e-15 else sols[0]
                return sym_val[0], num
            if sym_val.free_symbols:
                raise ValueError(
                    f"Undefined symbol(s): {', '.join(sorted(str(s) for s in sym_val.free_symbols))}. "
                    "Use Variable Calc to solve for unknowns."
                )
            # Guard infinite / NaN results (e.g. ∞, 1/0) before complex() cast
            if sym_val in (sp.oo, -sp.oo, sp.zoo, sp.nan) or getattr(sym_val, "is_infinite", False):
                if sym_val == sp.oo:
                    return sym_val, Decimal("Infinity")
                if sym_val == -sp.oo:
                    return sym_val, Decimal("-Infinity")
                return sym_val, Decimal("NaN")

            num_c = complex(sym_val.evalf(30))
            if abs(num_c.imag) < 1e-15:
                return sym_val, Decimal(str(sym_val.evalf(28)))
            return sym_val, num_c
        except ValueError:
            raise
        except Exception:
            return None, self._evaluate_simpleeval(expr, extra_vars=extra_vars)

    def evaluate(self, expression: str, extra_vars: dict | None = None):
        """Standard numeric evaluation API (preserves full backward compatibility)."""
        expr = expression.strip()
        if not expr:
            raise ValueError("Empty expression")
        ok, msg, _ = validate_brackets(expr)
        if not ok:
            raise ValueError(msg)

        if not _SYMPY_KEYWORDS.search(expr):
            try:
                return self._evaluate_simpleeval(expr, extra_vars=extra_vars)
            except Exception:
                pass
        _, num = self.evaluate_symbolic_and_numeric(expr, extra_vars=extra_vars)
        return num

    def _evaluate_simpleeval(self, expr: str, extra_vars: dict | None = None):
        clean = symbol_conversion(expr, use_decimal=True)
        names = dict(self.names)
        if extra_vars:
            for k, v in extra_vars.items():
                names[k] = Decimal(str(v))
        return simple_eval(clean, functions=self.functions, names=names)

# ─────────────────────────────────────────────────────────────────────────────
# 2.  DATABASE MANAGER
# ─────────────────────────────────────────────────────────────────────────────

class DatabaseManager:
    """SQLCipher-backed persistence layer for Argentum."""

    def __init__(self, db_name: str = "argentum_data.db"):
        self.conn   = sqlite3.connect(db_name)
        self.conn.execute("PRAGMA key = 'idk'")
        self.cursor = self.conn.cursor()
        self._init_db()

    def _init_db(self):
        self.cursor.executescript("""
            CREATE TABLE IF NOT EXISTS history (
                id        INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                name      TEXT,
                category  TEXT,
                detail    TEXT,
                result    TEXT
            );
            CREATE TABLE IF NOT EXISTS settings (
                key   TEXT PRIMARY KEY,
                value TEXT
            );
            CREATE TABLE IF NOT EXISTS quotes (
                id   INTEGER PRIMARY KEY AUTOINCREMENT,
                text TEXT UNIQUE
            );
            CREATE TABLE IF NOT EXISTS formulas (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name    TEXT UNIQUE,
                formula TEXT
            );
        """)
        self.conn.commit()

        # Populate default quotes on first run
        self.cursor.execute("SELECT COUNT(*) FROM quotes")
        if self.cursor.fetchone()[0] == 0 and \
                self.get_setting("first_run_quotes", "True") == "True":
            default_quotes = [
                "Argentum: It doesn't forgive, and it never forgets a decimal.",
                "Argentum: Because that red convertible isn't going to fund itself.",
                "Argentum: Because a mind like yours deserves a tool this sharp.",
                "The weight of your future is heavy. Let me carry the decimals.",
                "In the name of the Principal, the Interest, and the Holy Margin.",
                "Bless the precision. Your burden is finally weightless.",
                "Argentum: Time is the fire in which we burn. I measure the ash.",
            ]
            for q in default_quotes:
                self.cursor.execute(
                    "INSERT OR IGNORE INTO quotes (text) VALUES (?)", (q,))
            self.set_setting("first_run_quotes", "False")
            self.conn.commit()

    # ── history ───────────────────────────────────────────────────────────────

    def log_calculation(self, name: str, category: str, detail: str, result):
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.cursor.execute(
            "INSERT INTO history (timestamp, name, category, detail, result) "
            "VALUES (?, ?, ?, ?, ?)",
            (ts, name, category, detail, str(result))
        )
        self.conn.commit()

    def get_history(self) -> list:
        self.cursor.execute("SELECT * FROM history ORDER BY id DESC")
        return self.cursor.fetchall()

    def delete_entry(self, entry_id: int):
        self.cursor.execute("DELETE FROM history WHERE id = ?", (entry_id,))
        self.conn.commit()

    def clear_history(self):
        """
        Wipe all history rows AND reset the autoincrement counter so the
        next inserted row gets id = 1.
        """
        self.cursor.execute("DELETE FROM history")
        # SQLite keeps a running max in sqlite_sequence; reset it.
        self.cursor.execute(
            "DELETE FROM sqlite_sequence WHERE name = 'history'")
        self.conn.commit()

    # ── settings ──────────────────────────────────────────────────────────────

    def set_setting(self, key: str, value):
        self.cursor.execute(
            "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
            (key, str(value))
        )
        self.conn.commit()

    def get_setting(self, key: str, default=None):
        self.cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        res = self.cursor.fetchone()
        return res[0] if res else default

    # ── quotes ────────────────────────────────────────────────────────────────

    def add_quote(self, text: str):
        self.cursor.execute(
            "INSERT OR IGNORE INTO quotes (text) VALUES (?)", (text,))
        self.conn.commit()

    def get_quotes(self) -> list[str]:
        self.cursor.execute("SELECT text FROM quotes")
        return [r[0] for r in self.cursor.fetchall()]

    def delete_quote(self, text: str):
        self.cursor.execute("DELETE FROM quotes WHERE text = ?", (text,))
        self.conn.commit()

    # ── formulas ──────────────────────────────────────────────────────────────

    def save_formula(self, name: str, formula: str):
        self.cursor.execute(
            "INSERT OR REPLACE INTO formulas (name, formula) VALUES (?, ?)",
            (name, formula)
        )
        self.conn.commit()

    def get_formulas(self) -> list[tuple]:
        self.cursor.execute(
            "SELECT name, formula FROM formulas ORDER BY name")
        return self.cursor.fetchall()

    def delete_formula(self, name: str):
        self.cursor.execute("DELETE FROM formulas WHERE name = ?", (name,))
        self.conn.commit()


# ─────────────────────────────────────────────────────────────────────────────
# 3.  QUOTE MANAGER
# ─────────────────────────────────────────────────────────────────────────────

class QuoteManager:
    def __init__(self, db_manager: DatabaseManager):
        self.db = db_manager

    def get_all_available_quotes(self, level: str = "Default") -> list[str]:
        return self.db.get_quotes()

    def get_random_quote(self, level: str = "Default") -> str:
        import random
        quotes = self.get_all_available_quotes(level)
        return random.choice(quotes) if quotes else "Argentum: Ready for precision."


# ─────────────────────────────────────────────────────────────────────────────
# 4.  UI UTILITIES
# ─────────────────────────────────────────────────────────────────────────────

class ArgentumHighlighter(QSyntaxHighlighter):
    """Syntax colouring with rainbow bracket depth tracking across (), [], {}."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rules = []

        op_fmt = QTextCharFormat()
        op_fmt.setForeground(QColor(colour_pallet["C_YELLOW"]))
        for op in [r"\+", r"-", r"−", r"\*", r"×", r"/", r"÷", r"\^", r"%", r"=", r"!", r"√", r"∫"]:
            self.rules.append((QRegularExpression(op), op_fmt))

        func_fmt = QTextCharFormat()
        func_fmt.setForeground(QColor(colour_pallet["C_CYAN"]))
        func_pat = r"\b(" + "|".join(sorted(_SYMPY_FUNCS, key=len, reverse=True)) + r")\b"
        self.rules.append((QRegularExpression(func_pat), func_fmt))

        num_fmt = QTextCharFormat()
        num_fmt.setForeground(QColor(colour_pallet["C_WHITE"]))
        self.rules.append((QRegularExpression(r"\b\d+(?:\.\d*)?(?:[eE][+-]?\d+)?\b"), num_fmt))

        self.depth_formats = []
        for key in ("C_CYAN", "C_ORCHID", "C_EMERALD", "C_YELLOW"):
            fmt = QTextCharFormat()
            fmt.setForeground(QColor(colour_pallet[key]))
            fmt.setFontWeight(700)
            self.depth_formats.append(fmt)

        self.err_fmt = QTextCharFormat()
        self.err_fmt.setForeground(QColor(colour_pallet["C_CRIMSON"]))
        self.err_fmt.setFontWeight(700)
        self.err_fmt.setUnderlineStyle(QTextCharFormat.UnderlineStyle.WaveUnderline)

    def highlightBlock(self, text: str):
        for pattern, fmt in self.rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                m = it.next()
                self.setFormat(m.capturedStart(), m.capturedLength(), fmt)

        pairs = {")": "(", "]": "[", "}": "{"}
        stack: list[tuple[str, int, int]] = []
        for idx, ch in enumerate(text):
            if ch in "([{":
                depth = len(stack) % len(self.depth_formats)
                stack.append((ch, idx, depth))
                self.setFormat(idx, 1, self.depth_formats[depth])
            elif ch in ")]}":
                if stack and stack[-1][0] == pairs[ch]:
                    _, _, depth = stack.pop()
                    self.setFormat(idx, 1, self.depth_formats[depth])
                else:
                    self.setFormat(idx, 1, self.err_fmt)
        for _, open_idx, _ in stack:
            self.setFormat(open_idx, 1, self.err_fmt)


# ─────────────────────────────────────────────────────────────────────────────
# 5.  STANDALONE HELPERS
# ─────────────────────────────────────────────────────────────────────────────

def validate_numeric(value: str) -> Decimal:
    try:
        return Decimal(value.strip().replace("%", ""))
    except (InvalidOperation, ValueError):
        raise ValueError(f"Invalid numeric input: {value!r}")


def shush(base_function):
    """Decorator that suppresses stdout from a function."""
    @wraps(base_function)
    def enhanced(*args, **kwargs):
        with open(os.devnull, 'w') as devnull, redirect_stdout(devnull):
            return base_function(*args, **kwargs)
    return enhanced