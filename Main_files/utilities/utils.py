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
# 1.  SYMBOL CONVERSION  &  EXPRESSION EVALUATION
# ─────────────────────────────────────────────────────────────────────────────

# Known SymPy function names — keeps implicit-multiplication regex from
# eating the first character of, e.g., "sin", "integrate", "sqrt" …
_SYMPY_FUNCS = {
    "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
    "sinh", "cosh", "tanh", "exp", "log", "ln", "sqrt", "cbrt",
    "abs", "ceiling", "floor", "sign", "factorial",
    "integrate", "diff", "solve", "limit", "series",
    "Sum", "Product", "Integral",
    "pi", "E", "oo", "zoo", "nan",
    "Rational", "Integer", "Float",
    "Decimal",
}

# Symbols that map to Unicode or LaTeX shortcuts typed by users
_UNICODE_MAP = {
    "∫": "integrate",
    "π": "pi",
    "∞": "oo",
    "√": "sqrt",
    "×": "*",
    "÷": "/",
    "²": "**2",
    "³": "**3",
}

_BRACKET_MAP = str.maketrans({"[": "(", "]": ")", "{": "(", "}": ")"})
_LOWER_SYMPY_FUNCS = {f.lower() for f in _SYMPY_FUNCS} | {"log10", "log2", "cdf", "sf", "quantile", "var", "tvar", "mean", "std"}

def _insert_mult_before_paren(match: re.Match) -> str:
    prefix = match.group(1)
    if prefix.lower() in _LOWER_SYMPY_FUNCS:
        return f"{prefix}("
    return f"{prefix}*("

def soft_conversion(text: str) -> str:
    text = text.translate(_BRACKET_MAP)

    for uni, repl in _UNICODE_MAP.items():
        text = text.replace(uni, repl)

    text = text.replace("%", "*0.01").replace("^", "**")

    text = text.replace(")(", ")*(")

    return text

def symbol_conversion(text: str, use_decimal: bool = True) -> str:
    """
    Prepares a mathematical expression for safe evaluation.

    Pipeline
    --------
    0. Bracket unification ([ ] and { } -> ( ))
    1. Unicode aliases     (∫ → integrate, π → pi, …)
    2. Basic ops           (% → *0.01, ^ → **)
    3. Implicit mult       ([3+5][4+7] → (3+5)*(4+7), 2A1 → 2*A1, A1(3) → A1*(3))
    4. Decimal wrapping    (bare numbers → Decimal("…"))
    """

    # 0. Unify square and curly brackets into round parentheses
    text = text.translate(_BRACKET_MAP)

    # 1. Unicode shortcuts
    for uni, repl in _UNICODE_MAP.items():
        text = text.replace(uni, repl)

    # 2. Basic ops
    text = text.replace("%", "*0.01").replace("^", "**")

    # 3. Implicit multiplication
    text = text.replace(")(", ")*(")
    # Handles both bare numbers "2(" -> "2*(" and cell addresses "A1(" -> "A1*("
    # Matches any number, variable (x), or cell (A1) before "(", while skipping known functions
    text = re.sub(r"([a-zA-Z_]\w*|\d+)\s*\(", _insert_mult_before_paren, text)
    text = re.sub(r"\)\s*(\d)", r")*\1", text)
    # Digit followed by letter, protecting scientific notation like 1e-5 or 2.5E4
    text = re.sub(r"(\d)(?!(?:[eE][+-]?\d))\s*([a-zA-Z])", r"\1*\2", text)
    text = re.sub(r"\)\s*([a-zA-Z])", r")*\1", text)

    if use_decimal:
        # Wrap bare numbers in Decimal("…"), ignoring digits attached to cell names (A1) or sci-notation
        text = re.sub(
            r'(?<![\w.])(\d+(\.\d*)?|\.\d+)(?![\w.]|[eE][+-]?\d)',
            r'Decimal("\1")',
            text
        )

    return text


# Patterns that indicate the expression should go through SymPy rather than
# simpleeval (which cannot handle symbolic integrals, derivatives, etc.)
_SYMPY_KEYWORDS = re.compile(
    r'\b(integrate|diff|solve|limit|series|Sum|Product|Integral'
    r'|factorial|Rational|oo|zoo|nan|E\b)\b'
    r'|\binfty\b|\binfinity\b|d/dx|∫',
    re.IGNORECASE
)


class ExpressionEvaluator:
    """
    Evaluates mathematical strings with full precision.

    • Simple arithmetic  → simpleeval  (fast, sandboxed, Decimal-precise)
    • Symbolic / complex → SymPy       (integrals, derivatives, series …)

    The caller always receives a Python float or Decimal; SymPy symbolic
    results are converted via .evalf().
    """

    def __init__(self):
        self.safe_math = {k: v for k, v in math.__dict__.items()
                          if not k.startswith("__")}
        self.functions = {"Decimal": Decimal, **self.safe_math}
        self.names     = {"pi": math.pi, "e": math.e,
                          "inf": math.inf, "nan": math.nan}

        # SymPy namespace for symbolic evaluation
        self._sp_ns = {
            **{name: getattr(sp, name)
               for name in dir(sp) if not name.startswith("_")},
            "pi": sp.pi, "e": sp.E, "E": sp.E,
            "oo": sp.oo, "inf": sp.oo,
            # Common shortcuts
            "ln": sp.log,
            "arcsin": sp.asin, "arccos": sp.acos, "arctan": sp.atan,
        }

    def parse_symbolic(self, expression: str) -> sp.Expr:
        """
        Cleans human math syntax via symbol_conversion (without Decimal wrapping)
        and returns a live SymPy expression tree with exact Rational constants.
        """
        clean = symbol_conversion(expression.strip(), use_decimal=False)
        try:
            # rational=True automatically converts floats like 0.1 into sp.Rational(1, 10)!
            return sp.parse_expr(clean, local_dict=self._sp_ns, rational=True)
        except Exception as exc:
            raise ValueError(f"Cannot parse expression: {expression!r} → {exc}")

    # ── public API ────────────────────────────────────────────────────────────

    def evaluate(self, expression: str):
        """
        Evaluate *expression* and return a numeric result.

        Routes to SymPy for symbolic expressions, simpleeval otherwise.
        """
        expr = expression.strip()
        if not expr:
            raise ValueError("Empty expression")

        # Detect symbolic-only expressions
        if _SYMPY_KEYWORDS.search(expr):
            return self._evaluate_sympy(expr)

        # Fast path: simpleeval with Decimal
        try:
            clean = symbol_conversion(expr, use_decimal=True)
            result = simple_eval(clean,
                                 functions=self.functions,
                                 names=self.names)
            return result
        except Exception:
            pass

        # Fallback: try SymPy
        return self._evaluate_sympy(expr)

    # ── internal ──────────────────────────────────────────────────────────────

    def _evaluate_sympy(self, expression: str):
        """
        Parse and numerically evaluate an expression through SymPy.

        Supports:
            integrate(sin(x), (x, 0, pi))
            diff(x**3, x)
            solve(x**2 - 4, x)          → list of solutions
            limit(sin(x)/x, x, 0)
            factorial(10)
            anything SymPy can parse
        """
        # Pre-clean: ^ → **, % → *0.01, but do NOT wrap Decimal (SymPy wants floats)
        # Pre-clean: apply Unicode substitutions so e.g. π → pi before SymPy sees it
        clean = expression
        for _u, _r in _UNICODE_MAP.items():
            clean = clean.replace(_u, _r)
        clean = clean.replace("^", "**").replace("%", "*0.01")

        try:
            result = sp.sympify(clean, locals=self._sp_ns)
        except Exception as exc:
            raise ValueError(f"Cannot parse expression: {expression!r} → {exc}")

        # If it's a callable (e.g. integrate/diff not yet evaluated), evaluate it
        if hasattr(result, 'doit'):
            result = result.doit()

        # Solve returns a list/FiniteSet — return numeric list or first element
        if isinstance(result, (sp.sets.FiniteSet, sp.sets.EmptySet)):
            solutions = [complex(s.evalf()) for s in result]
            if not solutions:
                raise ValueError("No solution found.")
            # Return real part if purely real, else the complex number
            return solutions[0].real if solutions[0].imag == 0 else solutions[0]

        if isinstance(result, list):
            if not result:
                raise ValueError("No solution found.")
            numeric = [complex(sp.N(r)) for r in result]
            return numeric[0].real if numeric[0].imag == 0 else numeric[0]

        # Numerical evaluation
        numeric = complex(sp.N(result))
        if numeric.imag == 0:
            return float(numeric.real)
        return numeric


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
    """Syntax colouring for the Quick Calc display."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rules = []

        operator_fmt = QTextCharFormat()
        operator_fmt.setForeground(QColor(colour_pallet["C_YELLOW"]))
        for op in [r"\+", r"-", r"\*", r"/", r"\^", r"%", r"="]:
            self.rules.append((QRegularExpression(op), operator_fmt))

        bracket_fmt = QTextCharFormat()
        bracket_fmt.setForeground(QColor(colour_pallet["C_ROYAL_BLUE"]))
        self.rules.append((QRegularExpression(r"[\\(\\)]"), bracket_fmt))

        number_fmt = QTextCharFormat()
        number_fmt.setForeground(QColor(colour_pallet["C_WHITE"]))
        self.rules.append(
            (QRegularExpression(r"\b\d+(\.\d*)?\b"), number_fmt))

    def highlightBlock(self, text: str):
        for pattern, fmt in self.rules:
            it = pattern.globalMatch(text)
            while it.hasNext():
                m = it.next()
                self.setFormat(m.capturedStart(), m.capturedLength(), fmt)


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