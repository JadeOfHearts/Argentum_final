from __future__ import annotations

import math
from decimal import Decimal, getcontext
from typing import Literal

import numpy as np
from scipy.optimize import brentq

__all__ = ["LoanEngine"]

getcontext().prec = 28          # high-precision Decimal for money totals


def _D(x) -> Decimal:
    """Convert any numeric scalar to Decimal without repr() ambiguity."""
    return Decimal(repr(float(x)))


class LoanEngine:
    """
    Unified discrete-period amortisation engine — arrears and advance modes.

    Parameters
    ----------
    mode : 'arrears' | 'advance'   (default: 'arrears')
    """

    def __init__(self, mode: Literal["arrears", "advance"] = "arrears") -> None:
        match mode.strip().lower():
            case "arrears" | "advance" as m:
                self.mode = m
            case _:
                raise ValueError(
                    f"mode must be 'arrears' or 'advance', got {mode!r}"
                )

    # ── private helpers ───────────────────────────────────────────────────────

    def _adv(self, i: float) -> float:
        """
        Advance multiplier.
        Arrears → 1.0  (no adjustment)
        Advance → (1 + i)
        """
        match self.mode:
            case "arrears":
                return 1.0
            case "advance":
                return 1.0 + i

    def _adv_vec(self, rates: np.ndarray) -> np.ndarray:
        """Vectorised advance multiplier over an array of rates."""
        match self.mode:
            case "arrears":
                return np.ones_like(rates)
            case "advance":
                return 1.0 + rates

    def _annuity_pv_factor(self, i: float, n: float) -> float:
        """
        PV annuity factor (scalar):
          Arrears : [1 - (1+i)^{-n}] / i
          Advance : (1+i) . [1 - (1+i)^{-n}] / i
        """
        return (1.0 - (1.0 + i) ** (-n)) / i * self._adv(i)

    def _balance_kernel(
        self, L: float, X: float, i: float, k: float | np.ndarray
    ) -> float | np.ndarray:
        """
        Outstanding balance at the end of period k (scalar or vectorised).

        Arrears : L(1+i)^k - X . [(1+i)^k - 1] / i
        Advance : L(1+i)^k - X(1+i) . [(1+i)^k - 1] / i

        k = 0 correctly returns L for both modes.
        """
        g = (1.0 + i) ** k
        return L * g - X * self._adv(i) * (g - 1.0) / i

    # ── public scalar / vector solvers ───────────────────────────────────────

    def loan_amount(self, X: float, i: float, n: int) -> float:
        """L given payment X, periodic rate i, and n periods."""
        return X * self._annuity_pv_factor(i, n)

    def payment(self, L: float, i: float, n: int) -> float:
        """Payment X given L, i, n."""
        return L / self._annuity_pv_factor(i, n)

    def nper(self, L: float, X: float, i: float) -> float:
        """
        Exact (possibly fractional) number of periods to fully repay L.

        Raises ValueError when the payment is too small to cover first-period
        interest (loan can never be extinguished).
        """
        inner = 1.0 - L * i / (X * self._adv(i))
        match inner:
            case v if v <= 0.0:
                raise ValueError(
                    "Payment does not exceed interest; the loan cannot be "
                    f"extinguished.  (L={L}, X={X}, i={i})"
                )
            case v:
                return -math.log(v) / math.log(1.0 + i)

    def rate(self, L: float, X: float, n: int) -> float:
        """
        Periodic rate i (decimal) given L, X, n.

        Solved with a vectorised sign-scan over [1e-8, 5.0] to bracket the
        unique root, then refined to full precision via Brent's method.
        """
        probes = np.geomspace(1e-8, 5.0, 300)

        pv_factors = (1.0 - (1.0 + probes) ** (-n)) / probes * self._adv_vec(probes)
        residuals  = X * pv_factors - L

        changes = np.where(np.diff(np.sign(residuals)) != 0)[0]

        match len(changes):
            case 0:
                raise ValueError(
                    "Cannot bracket rate in [1e-8, 5.0]. "
                    "Verify that L, X, n are consistent."
                )
            case _:
                lo, hi = float(probes[changes[0]]), float(probes[changes[0] + 1])

        return brentq(
            lambda r: self.loan_amount(X, r, n) - L,
            lo, hi, xtol=1e-14
        )

    def balance(self, L: float, X: float, i: float, k: int) -> float:
        """Outstanding balance at the end of period k (never negative)."""
        return float(max(0.0, self._balance_kernel(L, X, i, float(k))))

    def interest_payment(self, L: float, X: float, i: float, k: int) -> float:
        """
        Interest component of the k-th payment.
        Uses Decimal to suppress float rounding error on the multiplication.
        """
        B_prev = float(self._balance_kernel(L, X, i, float(k - 1)))
        match self.mode:
            case "arrears":
                return float(_D(B_prev) * _D(i))
            case "advance":
                return float((_D(B_prev) - _D(X)) * _D(i))

    def capital_payment(self, L: float, X: float, i: float, k: int) -> float:
        """Capital (principal) component of the k-th payment = X - Interest_k."""
        return float(_D(X) - _D(self.interest_payment(L, X, i, k)))

    def total_interest(self, L: float, X: float, n: int) -> float:
        """Total interest over n periods: n*X - L. Computed in Decimal."""
        return float(_D(n) * _D(X) - _D(L))

    def total_capital(self, L: float) -> float:
        """Total capital repaid over the full term. Always equals L."""
        return float(L)

    def interest_range(
        self, L: float, X: float, i: float, n: int, a: int, b: int
    ) -> float:
        """Total interest paid during periods a..b inclusive (vectorised)."""
        prev_ks = np.arange(a - 1, b, dtype=np.float64)
        B_prev  = self._balance_kernel(L, X, i, prev_ks)

        match self.mode:
            case "arrears":
                return float((B_prev * i).sum())
            case "advance":
                return float(((B_prev - X) * i).sum())

    def capital_range(
        self, L: float, X: float, i: float, n: int, a: int, b: int
    ) -> float:
        """Total capital repaid during periods a..b inclusive."""
        num_periods = b - a + 1
        return float(
            _D(num_periods) * _D(X) - _D(self.interest_range(L, X, i, n, a, b))
        )

    def last_payment(self, L: float, X: float, i: float) -> float:
        """Final irregular (smaller) payment when the exact term is non-integer."""
        n_floor = math.floor(self.nper(L, X, i))
        B       = _D(self.balance(L, X, i, n_floor))
        return float(B * (_D(1) + _D(i)))

    # ── amortisation table ────────────────────────────────────────────────────

    def amortization_table(
        self,
        L: float,
        X: float,
        i: float,
        n: int,
        period_range: tuple[int, int] | None = None,
    ) -> list[dict]:
        """
        Fully-vectorised amortisation schedule.

        All balance computations are done in a single NumPy broadcast;
        only the row-packing step uses a list comprehension.

        Parameters
        ----------
        period_range : (a, b)  — return only rows a..b (1-based, inclusive).
                       None    — return the complete table.

        Returns
        -------
        list of dicts with keys:
            Period, Date, Opening_Balance, Payment, Interest,
            Capital, Closing_Balance

        The terminal payment may differ from X by a penny due to rounding.
        The closing balance of the last row is forced to exactly 0.00.
        """
        ks      = np.arange(1, n + 1, dtype=np.float64)
        close_v = np.maximum(self._balance_kernel(L, X, i, ks), 0.0)

        open_v     = np.empty(n, dtype=np.float64)
        open_v[0]  = L
        open_v[1:] = close_v[:-1]

        match self.mode:
            case "arrears":
                i_v = open_v * i
            case "advance":
                i_v = (open_v - X) * i

        c_v = X - i_v

        # Last-period correction: remaining opening balance = capital due
        c_v[-1]     = open_v[-1]
        i_v[-1]     = X - c_v[-1]
        close_v[-1] = 0.0

        pmt_v = i_v + c_v

        rows = [
            {
                "Period":          k,
                "Date":            f"Period {k}",
                "Opening_Balance": round(float(open_v[k - 1]),  2),
                "Payment":         round(float(pmt_v[k - 1]),   2),
                "Interest":        round(float(i_v[k - 1]),     2),
                "Capital":         round(float(c_v[k - 1]),     2),
                "Closing_Balance": round(float(close_v[k - 1]), 2),
            }
            for k in range(1, n + 1)
        ]

        match period_range:
            case None:
                return rows
            case (a, b):
                return rows[a - 1 : b]

    # ── universal solver ──────────────────────────────────────────────────────

    def solve(
        self,
        *,
        L:       float | None = None,
        X:       float | None = None,
        i:       float | None = None,
        n:       int   | None = None,
        k:       int   | None = None,
        B_k:     float | None = None,
        I_k:     float | None = None,
        C_k:     float | None = None,
        I_total: float | None = None,
        C_total: float | None = None,
        a:       int   | None = None,
        b:       int   | None = None,
        I_range: float | None = None,
        C_range: float | None = None,
    ) -> dict:
        """
        Universal solver — pass all known values as keyword arguments;
        every missing quantity is inferred and returned.

        Rules
        -----
        * Exactly one core variable (L, X, i, n) may be None.
        * All derivable quantities are returned regardless of which were None.
        * k, a, b are context indices; include them to get period-specific values.

        Returns
        -------
        dict with every computable variable. i is returned at full precision;
        all money values are rounded to 2 d.p.
        """
        # ── phase 1: resolve the missing core variable ────────────────────────
        core_missing = tuple(
            name
            for name, val in (("L", L), ("X", X), ("i", i), ("n", n))
            if val is None
        )

        match core_missing:
            case ("L",):
                L = self.loan_amount(X, i, n)
            case ("X",):
                X = self.payment(L, i, n)
            case ("i",):
                i = self.rate(L, X, n)
            case ("n",):
                n = math.ceil(self.nper(L, X, i))
            case ():
                pass    # all core supplied; computing derived quantities only
            case _:
                raise ValueError(
                    f"Exactly one of L, X, i, n may be None. "
                    f"Found missing: {core_missing}"
                )

        # ── phase 2: build result dict ────────────────────────────────────────
        result: dict = {
            "L":    float(L),
            "X":    float(X),
            "i":    float(i),
            "n":    int(n),
            "mode": self.mode,
        }

        # Lazy resolvers — evaluated only when the variable was not supplied
        resolvers: dict[str, callable] = {
            "B_k":     lambda: self.balance(L, X, i, k)               if k is not None else None,
            "I_k":     lambda: self.interest_payment(L, X, i, k)      if k is not None else None,
            "C_k":     lambda: self.capital_payment(L, X, i, k)       if k is not None else None,
            "I_total": lambda: self.total_interest(L, X, n),
            "C_total": lambda: self.total_capital(L),
            "I_range": lambda: self.interest_range(L, X, i, n, a, b)  if (a is not None and b is not None) else None,
            "C_range": lambda: self.capital_range(L, X, i, n, a, b)   if (a is not None and b is not None) else None,
        }

        for var, supplied in (
            ("B_k", B_k), ("I_k", I_k), ("C_k", C_k),
            ("I_total", I_total), ("C_total", C_total),
            ("I_range", I_range), ("C_range", C_range),
        ):
            match supplied:
                case None:
                    computed = resolvers[var]()
                    match computed:
                        case None:
                            pass            # required context index absent — skip
                        case _:
                            result[var] = float(computed)
                case _:
                    result[var] = float(supplied)

        # Pass-through context indices (integers, not rounded)
        for var, val in (("k", k), ("a", a), ("b", b)):
            match val:
                case None:
                    pass
                case _:
                    result[var] = val

        return result


# ─────────────────────────────────────────────────────────────────────────────
# Quick smoke-test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    engine = LoanEngine(mode="arrears")

    # Solve for payment
    res = engine.solve(L=400_000, i=0.0075, n=39)
    print(f"Payment (X):      R {res['X']:>12,.2f}")
    print(f"Total Interest:   R {res['I_total']:>12,.2f}")
    print(f"Total Paid:       R {res['X'] * res['n']:>12,.2f}")
    print()

    # First 5 rows of schedule
    schedule = engine.amortization_table(
        res["L"], res["X"], res["i"], res["n"], period_range=(1, 5)
    )
    for row in schedule:
        print(
            f"  Period {row['Period']:>3}  |"
            f"  Open: {row['Opening_Balance']:>12,.2f}  |"
            f"  Pmt: {row['Payment']:>10,.2f}  |"
            f"  Int: {row['Interest']:>10,.2f}  |"
            f"  Cap: {row['Capital']:>10,.2f}  |"
            f"  Close: {row['Closing_Balance']:>12,.2f}"
        )