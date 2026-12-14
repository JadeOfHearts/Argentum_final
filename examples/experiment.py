
import math
import warnings
from itertools import accumulate

import numpy as np
import sympy as sp
from scipy.optimize import brentq

__all__ = ["DiscreteArrearsEngine", "DiscreteAdvancedEngine"]


# ═══════════════════════════ shared module-level helpers ════════════════════════


def _balance_expr(B: float, r: float, n_local: sp.Expr, P: float) -> sp.Expr:
    """
    Closed-form outstanding balance for one rate segment (arrears convention):

        B·(1+r)^n  −  P·[(1+r)^n − 1] / r

    Both engines share this expression.  DiscreteAdvancedEngine only differs
    in *how* it propagates B across rate-change boundaries.
    """
    Bs, rs, Ps = sp.Float(B), sp.Float(r), sp.Float(P)
    return Bs * (1 + rs) ** n_local - Ps * ((1 + rs) ** n_local - 1) / rs


def _find_root(fast_fn) -> float:
    """
    Locate the amortisation zero without a sequential guess loop:

    1. Evaluate ``fast_fn`` at 70 log-spaced probes over [1, 1e7]  — one
       vectorised NumPy call.
    2. Detect the first sign-change index with ``np.where``.
    3. Refine to full precision with ``brentq`` (guaranteed convergence).
    """
    probes = np.geomspace(1.0, 1e6, 70)

    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        signs = np.sign(fast_fn(probes))

    sign_changes = np.where(np.diff(signs) != 0)[0]

    match len(sign_changes):
        case 0:
            raise ValueError(
                "Balance never crosses zero in [1, 1e6] periods. "
                "Ensure payment_per_period strictly exceeds first-period interest."
            )
        case _:
            lo = float(probes[sign_changes[0]])
            hi = float(probes[sign_changes[0] + 1])

    return brentq(fast_fn, lo, hi, xtol=1e-6)


def _build_notionals(fast_fn, solution: float) -> tuple[int, np.ndarray]:
    """Vectorised period-array evaluation; pins the terminal balance to zero."""
    maturity  = math.ceil(solution)
    periods   = np.arange(0, maturity + 1, dtype=float)
    notionals = np.round(fast_fn(periods), 2)
    notionals[-1] = 0.0   # enforce exact terminal zero
    return maturity, notionals


# ═══════════════════════════ DiscreteArrearsEngine ══════════════════════════════


class DiscreteArrearsEngine:
    """
    Notional schedule for end-of-period (ordinary-annuity) payments with
    piecewise-constant discrete interest rates.

    ``notionals[n]`` = outstanding balance at the end of period *n*
    (after that period's interest accrual and payment).
    At n = 0 this equals the initial balance — no payment has fallen yet.

    Parameters
    ----------
    payment_per_period : float – fixed payment each period
    initial_balance    : float – loan principal at period 0
    """

    def __init__(self, payment_per_period: float, initial_balance: float):
        self.P  = float(payment_per_period)
        self.B0 = float(initial_balance)
        self._n = sp.Symbol("n", nonnegative=True)

    # ── private ──────────────────────────────────────────────────────────────

    def _propagate_bounds(
        self,
        rates:  np.ndarray,
        starts: np.ndarray,
        ends:   np.ndarray,
    ) -> np.ndarray:
        """
        Carry the outstanding balance across rate-change boundaries.

        For arrears the end-of-segment balance passes *directly* into the
        next segment as its starting balance — no rate-adjustment at the edge.

        ``accumulate`` replaces an explicit loop; returns N+1 values
        [B_seg0_start, B_seg1_start, …, B_fallback_start].
        """
        def _step(B: float, seg: tuple) -> float:
            r, t0, t1 = seg
            k = t1 - t0
            return B * (1 + r) ** k - self.P * ((1 + r) ** k - 1) / r

        return np.array(list(
            accumulate(zip(rates, starts, ends), _step, initial=self.B0)
        ))

    def _make_fast_fn(self, rate_matrix: np.ndarray):
        rates  = rate_matrix[:, 0]
        ends   = rate_matrix[:, 1].astype(int)
        starts = np.concatenate([[0], ends[:-1]])   # local-zero anchor per segment

        B      = self._propagate_bounds(rates, starts, ends)  # length N+1
        n      = self._n

        # One Piecewise clause per defined rate segment
        conditions = [
            (_balance_expr(B[i], r, n - int(t0), self.P), n <= int(t1))
            for i, (t0, t1, r) in enumerate(zip(starts, ends, rates))
        ]
        # Fallback: seamlessly extend the last segment beyond its endpoint
        conditions.append(
            (_balance_expr(B[-1], rates[-1], n - int(ends[-1]), self.P), True)
        )
        return sp.lambdify(n, sp.Piecewise(*conditions), modules="numpy")

    # ── public ───────────────────────────────────────────────────────────────

    def solve_zero_state(self, rate_matrix: np.ndarray) -> tuple[int, np.ndarray]:
        """
        Parameters
        ----------
        rate_matrix : ndarray, shape (N, 2)
            ``[[periodic_rate, last_period_at_this_rate], ...]``

        Returns
        -------
        maturity  : int      – discrete periods until full repayment
        notionals : ndarray  – outstanding balance at each period (length = maturity + 1)
        """
        fn = self._make_fast_fn(rate_matrix)
        return _build_notionals(fn, _find_root(fn))


# ═══════════════════════════ DiscreteAdvancedEngine ═════════════════════════════


class DiscreteAdvancedEngine:
    """
    Notional schedule for beginning-of-period (annuity-due) payments with
    piecewise-constant discrete interest rates.

    ``notionals[n]`` = outstanding balance *after* the payment at the start
    of period *n*.
    At n = 0 this equals ``B0 − P`` (initial balance minus first payment).

    Boundary convention
    -------------------
    When the rate changes after period T_i, the closing balance of segment i
    earns interest at the **new** rate before the next payment is deducted.
    This rate-aware transition is the only structural difference vs. arrears.

    Parameters
    ----------
    payment_per_period : float – fixed payment each period
    initial_balance    : float – loan principal at period 0 (before first payment)
    """

    def __init__(self, payment_per_period: float, initial_balance: float):
        self.P  = float(payment_per_period)
        self.B0 = float(initial_balance)
        self._n = sp.Symbol("n", nonnegative=True)

    # ── private ──────────────────────────────────────────────────────────────

    def _propagate_bounds(
        self,
        rates:      np.ndarray,
        seg_starts: np.ndarray,
        ends:       np.ndarray,
    ) -> np.ndarray:
        """
        Carry the post-payment balance across rate segments.

        At each boundary the closing balance earns interest at the *next* rate
        before the following payment — hence the look-ahead on ``r_next``.

        Returns N values: one post-payment starting balance per segment.
        """
        def _step(B: float, seg: tuple) -> float:
            r, t0, t1, r_next = seg
            k     = t1 - t0
            B_end = B * (1 + r) ** k - self.P * ((1 + r) ** k - 1) / r
            return B_end * (1 + r_next) - self.P   # interest at next rate, then payment

        seg_data = zip(rates[:-1], seg_starts[:-1], ends[:-1], rates[1:])
        return np.array(list(
            accumulate(seg_data, _step, initial=self.B0 - self.P)
        ))

    def _make_fast_fn(self, rate_matrix: np.ndarray):
        rates = rate_matrix[:, 0]
        ends  = rate_matrix[:, 1].astype(int)
        N     = len(rates)

        # Segment i begins at period ends[i-1]+1 (payment i-1 closed the previous segment)
        seg_starts      = np.zeros(N, dtype=int)
        seg_starts[1:]  = ends[:-1] + 1

        B_starts = self._propagate_bounds(rates, seg_starts, ends)   # length N

        # Fallback: extend the last segment with the same rate
        r_L, t0_L, t1_L = rates[-1], int(seg_starts[-1]), int(ends[-1])
        k_L     = t1_L - t0_L
        B_end_L = B_starts[-1] * (1 + r_L) ** k_L - self.P * ((1 + r_L) ** k_L - 1) / r_L
        B_fb    = B_end_L * (1 + r_L) - self.P
        t_fb    = t1_L + 1

        n = self._n
        conditions = [
            (_balance_expr(B_starts[i], r, n - int(t0), self.P), n <= int(t1))
            for i, (t0, t1, r) in enumerate(zip(seg_starts, ends, rates))
        ]
        conditions.append(
            (_balance_expr(B_fb, r_L, n - t_fb, self.P), True)
        )
        return sp.lambdify(n, sp.Piecewise(*conditions), modules="numpy")

    # ── public ───────────────────────────────────────────────────────────────

    def solve_zero_state(self, rate_matrix: np.ndarray) -> tuple[int, np.ndarray]:
        """
        Parameters
        ----------
        rate_matrix : ndarray, shape (N, 2)
            ``[[periodic_rate, last_period_at_this_rate], ...]``

        Returns
        -------
        maturity  : int      – discrete periods until full repayment
        notionals : ndarray  – outstanding balance at each period (length = maturity + 1)
        """
        fn = self._make_fast_fn(rate_matrix)
        return _build_notionals(fn, _find_root(fn))


# ═══════════════════════════════ usage example ══════════════════════════════════
if __name__ == "__main__":
    # Mirror the blueprint's test case
    rate_changes = np.array([[3 / 400, 10_000]], dtype=np.float64)  # 0.75 % / period

    for label, Engine in [("Arrears ", DiscreteArrearsEngine),
                          ("Advanced", DiscreteAdvancedEngine)]:
        eng = Engine(payment_per_period=12_000, initial_balance=400_000)
        mat, nots = eng.solve_zero_state(rate_changes)
        print(f"\n{label}  maturity = {mat}")
        print(f"  notionals[:5] = {nots[:5]}")
        print(f"  notionals[-3:] = {nots[-3:]}")

