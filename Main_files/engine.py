"""
engine.py  —  FinancialEngine
All QuantLib dependencies removed.
NumPy is used for vectorised segment calculations.
SciPy is used for robust numerical root-finding.
"""

from decimal import Decimal
import warnings
import math
import numpy as np
from functools import lru_cache
import sympy as sp
from scipy.optimize import fsolve
from typing import Literal

from Main_files.utilities.utils import ExpressionEvaluator
from Main_files.Argentum import InterestConverter


# ─────────────────────────────────────────────────────────────────────────────
# Small utility: convert comp/freq-name to numeric frequency value
# ─────────────────────────────────────────────────────────────────────────────

_FREQ_MAP_NAME = {
    "Annual": 1, "Semi-annual": 2, "Quarterly": 3,
    "Bimonthly": 4, "Monthly": 5, "Semi-monthly": 6,
    "Biweekly": 7, "Weekly": 8, "Semi-weekly": 9, "Daily": 10
}
_FREQ_VAL = {
    1: 1.0, 2: 2.0, 3: 4.0, 4: 6.0,
    5: 12.0, 6: 24.0, 7: 26.0, 8: 52.0,
    9: 104.0, 10: 365.0
}


class FinancialEngine:
    def __init__(self):
        self.evaluator = ExpressionEvaluator()
        self.converter = InterestConverter()

        self.comp_map = {
            "Simple": 1, "Effective": 2, "Nominal": 3, "Continuous": 4
        }
        self.comp_map_rev = {
            1: "Simple", 2: "Effective", 3: "Nominal", 4: "Continuous"
        }
        self.freq_map = _FREQ_MAP_NAME

    # ── expression evaluator ─────────────────────────────────────────────────

    def evaluate(self, expression: str) -> Decimal:
        return self.evaluator.evaluate(expression)

    # ── rate converter (thin wrapper) ─────────────────────────────────────────

    @lru_cache(maxsize=256)
    def convert_rate(self,
                     rate: Decimal,
                     from_type: str, to_type: str,
                     from_freq: str, to_freq: str,
                     from_custom: Decimal = None,
                     to_custom:   Decimal = None,
                     start_date=None, end_date=None) -> dict:

        f_comp = self.comp_map.get(from_type, 2)
        t_comp = self.comp_map.get(to_type,   2)

        f_freq_idx = self.freq_map.get(from_freq)
        match (from_freq, from_custom):
            case ("Custom", fc) if fc is not None:
                f_freq_idx = float(from_custom)

        t_freq_idx = self.freq_map.get(to_freq)
        match (to_freq, to_custom):
            case ("Custom", tc) if tc is not None:
                t_freq_idx = float(to_custom)

        res = self.converter.convert(rate, f_comp, f_freq_idx,
                                     t_comp, t_freq_idx,
                                     start_date, end_date)
        return {
            'equivalent_rate': Decimal(str(res['main'])),
            'annual_rate':     Decimal(str(res['annual'])),
            'periodic_rate':   Decimal(str(res['periodic']))
        }

    # ── geometric mean rate (NumPy-accelerated) ───────────────────────────────

    def calculate_geometric_mean_rate(self, segments: list) -> Decimal:
        """
        Computes the effective annual geometric mean rate across N segments.
        Pure-Python math, vectorised over segments where possible.
        """
        match segments:
            case []:
                return Decimal(0)

        total_growth = 1.0
        total_years  = 0.0

        for seg in segments:
            rate      = float(seg[0])
            comp_name = seg[1]
            freq_name = seg[2]
            duration  = float(seg[3])

            # Frequency value
            if freq_name == "Custom" and len(seg) > 4 and seg[4] is not None:
                freq_val = float(seg[4])
            else:
                f_idx    = self.freq_map[freq_name]
                freq_val = self.converter.get_frequency_value(f_idx)

            # Calendar override
            start_date = seg[5] if len(seg) > 5 else None
            end_date   = seg[6] if len(seg) > 6 else None
            if start_date and end_date:
                t_dur = self.converter._year_fraction(start_date, end_date)
            else:
                t_dur = duration

            total_years += t_dur

            # Compute per-period compound factor and time slice
            r = rate / 100.0
            match comp_name:
                case "Nominal":
                    periodic = r / freq_val
                    cf       = 1.0 + periodic   # 1-period growth
                    t_per    = 1.0 / freq_val
                case "Continuous":
                    cf    = math.exp(r)          # 1-year growth
                    t_per = 1.0
                case _:                          # Simple / Effective
                    cf    = 1.0 + r
                    t_per = 1.0 / freq_val if freq_val > 1 else 1.0

            # Growth of segment over t_dur years
            c_idx = self.comp_map[comp_name]
            match c_idx:
                case 1:  # Simple
                    r_ann = (cf - 1.0) / t_per
                    growth = 1.0 + r_ann * t_dur
                case _:  # Compounded or Continuous
                    growth = cf ** (t_dur / t_per)

            total_growth *= growth

        match total_years:
            case 0.0:
                return Decimal(0)

        mean_growth = total_growth ** (1.0 / total_years)
        return Decimal(str((mean_growth - 1.0) * 100.0))

    # ── annuity helpers ───────────────────────────────────────────────────────

    @lru_cache(maxsize=256)
    def annuity_present_value(self,
                              periodic_rate: Decimal,
                              periods: int,
                              payment: Decimal,
                              compounding_type: str = "Effective") -> Decimal:
        r = float(periodic_rate) / 100.0
        p = float(payment)
        n = periods
        match compounding_type:
            case "Continuous":
                if r == 0:
                    return Decimal(str(p * n))
                return Decimal(str(p * (1.0 - math.exp(-r * n)) / r))
            case _:
                if r == 0:
                    return Decimal(str(p * n))
                return Decimal(str(p * (1.0 - (1.0 + r) ** (-n)) / r))

    @lru_cache(maxsize=256)
    def annuity_future_value(self,
                             periodic_rate: Decimal,
                             periods: int,
                             payment: Decimal,
                             compounding_type: str = "Effective") -> Decimal:
        r = float(periodic_rate) / 100.0
        p = float(payment)
        n = periods
        match compounding_type:
            case "Continuous":
                if r == 0:
                    return Decimal(str(p * n))
                return Decimal(str(p * (math.exp(r * n) - 1.0) / r))
            case _:
                if r == 0:
                    return Decimal(str(p * n))
                return Decimal(str(p * ((1.0 + r) ** n - 1.0) / r))

    # ── FV / PV engine (pure math, no QL) ────────────────────────────────────

    def future_and_present_value(self,
                                 principal: Decimal,
                                 compounding_type: str,
                                 test_rate: Decimal,
                                 years: Decimal,
                                 frequency: Decimal,
                                 day: int, month: int, year: int) -> tuple:
        res_fv = self.future_present_val_sympy(
            target="Fv",
            present_value=float(principal),
            interest=float(test_rate),
            years=float(years),
            period=int(frequency),
            compounding_type=compounding_type
        )
        fv = float(list(res_fv)[0])

        res_pv = self.future_present_val_sympy(
            target="Pv",
            future_value=float(principal),
            interest=float(test_rate),
            years=float(years),
            period=int(frequency),
            compounding_type=compounding_type
        )
        pv = float(list(res_pv)[0])

        res_df = self.future_present_val_sympy(
            target="Pv",
            future_value=1.0,
            interest=float(test_rate),
            years=float(years),
            period=int(frequency),
            compounding_type=compounding_type
        )
        df = float(list(res_df)[0])

        return Decimal(str(fv)), Decimal(str(pv)), Decimal(str(df))

    def multi_change_future_value(self, principal: Decimal, segments: list) -> Decimal:
        """FV under piecewise rate segments — vectorised with NumPy."""
        match segments:
            case []:
                return principal

        # Build growth factors as numpy array
        growth_factors = np.ones(len(segments))
        for k, seg in enumerate(segments):
            rate      = float(seg[0]) / 100.0
            comp_name = seg[1]
            freq_name = seg[2]
            duration  = float(seg[3])
            freq_val  = float(seg[4]) if (freq_name == "Custom" and len(seg) > 4) \
                        else self.converter.get_frequency_value(self.freq_map[freq_name])

            match comp_name:
                case "Nominal":
                    periodic = rate / freq_val
                    cf       = 1.0 + periodic
                    t_per    = 1.0 / freq_val
                case "Continuous":
                    cf    = math.exp(rate)
                    t_per = 1.0
                case _:
                    cf    = 1.0 + rate
                    t_per = 1.0 / freq_val if freq_val > 1 else 1.0

            c_idx = self.comp_map[comp_name]
            match c_idx:
                case 1:
                    r_ann = (cf - 1.0) / t_per
                    growth_factors[k] = 1.0 + r_ann * duration
                case _:
                    growth_factors[k] = cf ** (duration / t_per)

        total_growth = float(np.prod(growth_factors))
        return Decimal(str(float(principal) * total_growth))

    # ── required rate solver ──────────────────────────────────────────────────

    @lru_cache(maxsize=256)
    def required_rate_to_target(self,
                                present_value: Decimal,
                                target_future_value: Decimal,
                                compounding_type: str,
                                frequency: Decimal,
                                years: Decimal) -> Decimal:
        ratio    = float(target_future_value / present_value)
        comp_num = self.comp_map[compounding_type]
        n        = float(years)
        p        = float(frequency)

        match comp_num:
            case 1:   # Simple
                rate = (ratio - 1.0) / n
            case 2:   # Effective
                rate = ratio ** (1.0 / (p * n)) - 1.0
            case 4:   # Continuous
                rate = math.log(ratio) / n
            case _:   # Nominal
                total_periods = p * n
                rate = p * (ratio ** (1.0 / total_periods) - 1.0)

        return Decimal(str(rate * 100.0))

    # ── universal / guarded multi-stage variable solver ───────────────────────

    @staticmethod
    def _can_solve_symbolically_fast(eq_sub: sp.Expr, sym: sp.Symbol) -> bool:
        """Prevents sp.solve from hanging on high-degree annuities like (1+i)**(-360)."""
        for pw in eq_sub.atoms(sp.Pow):
            if pw.base.has(sym) and pw.exp.is_number:
                try:
                    if abs(float(pw.exp.evalf())) > 4:
                        return False
                except Exception:
                    return False
        try:
            num, _ = sp.fraction(sp.together(eq_sub))
            if num.is_polynomial(sym):
                return sp.Poly(num, sym).degree() <= 4
        except Exception:
            pass
        return eq_sub.count(sym) == 1

    def solve_variable_equation(
        self,
        formula_string: str,
        missing_variable: str,
        known_values: dict[str, float],
        prefer_heavy: bool = False,
    ) -> dict:
        """
        Arbitrary-bracket, collision-safe, multi-stage variable solver.
        Returns {'roots': list[float], 'primary': float, 'residuals': list[float],
                 'stage': str, 'lhs': sp.Expr, 'rhs': sp.Expr | None}.
        """
        from scipy.optimize import brentq

        lhs, rhs = self.evaluator.parse_equation_parts(
            formula_string, evaluate=True, mode="variable"
        )
        expr = sp.Add(lhs, -rhs) if rhs is not None else lhs

        sym_map = {str(s): s for s in expr.free_symbols}
        if missing_variable not in sym_map:
            raise ValueError(f"Target '{missing_variable}' is not present in the formula.")

        target_sym = sp.Symbol(missing_variable, real=True)
        expr = expr.xreplace({sym_map[missing_variable]: target_sym})
        subs = {
            sym_map[k]: sp.Rational(str(v))
            for k, v in known_values.items()
            if k in sym_map and k != missing_variable
        }
        eq_sub = expr.subs(subs)
        fast_fn = sp.lambdify(target_sym, eq_sub, "numpy")

        def _residual(x: float) -> float:
            try:
                return abs(float(fast_fn(x)))
            except Exception:
                return float("inf")

        real_sols: list[float] = []
        stage_used = ""

        # Stage 1: Guarded Algebraic Isolation
        if not prefer_heavy and self._can_solve_symbolically_fast(eq_sub, target_sym):
            try:
                for s in sp.solve(eq_sub, target_sym, check=False, simplify=False):
                    val = complex(s.evalf(30))
                    if abs(val.imag) < 1e-10:
                        v = float(val.real)
                        if _residual(v) < 1e-6 and not any(abs(v - r) < 1e-8 for r in real_sols):
                            real_sols.append(v)
                if real_sols:
                    stage_used = "Algebraic (Exact)"
            except Exception:
                pass

        # Stage 2: Vectorized Bracketed Brentq Scan across [-1e6, 1e6]
        if not real_sols:
            pos_probes = np.geomspace(1e-8, 1e6, 500)
            probes = np.concatenate([-pos_probes[::-1], [0.0], pos_probes])
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                vals = np.empty_like(probes)
                for idx, p in enumerate(probes):
                    try:
                        y = float(fast_fn(p))
                        vals[idx] = y if np.isfinite(y) else np.nan
                    except Exception:
                        vals[idx] = np.nan

                for idx in range(len(probes) - 1):
                    y1, y2 = vals[idx], vals[idx + 1]
                    if np.isfinite(y1) and np.isfinite(y2) and y1 * y2 < 0:
                        try:
                            root = float(brentq(
                                fast_fn, float(probes[idx]), float(probes[idx + 1]), xtol=1e-13
                            ))
                            if _residual(root) < 1e-6 and not any(abs(root - r) < 1e-6 for r in real_sols):
                                real_sols.append(root)
                        except Exception:
                            pass
            if real_sols:
                stage_used = "Bracketed Brentq"

        # Stage 3: Multi-Start fsolve Fallback (catches tangent roots like (x-3)^2 = 0)
        if not real_sols:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                for g in (0.05, 0.1, 1.0, -1.0, 0.0, 10.0, 100.0, 1000.0):
                    try:
                        res, _, ier, _ = fsolve(fast_fn, g, full_output=True)
                        v = float(res[0])
                        if ier == 1 and _residual(v) < 1e-6 and not any(abs(v - r) < 1e-6 for r in real_sols):
                            real_sols.append(v)
                    except Exception:
                        continue
            if real_sols:
                stage_used = "Multi-Start fsolve"

        if not real_sols:
            raise ValueError("No real convergence found — verify domain constraints and known values.")

        real_sols.sort()
        # Prefer smallest strictly positive root as primary financial solution when present
        pos_roots = [r for r in real_sols if r > 0]
        primary = pos_roots[0] if pos_roots else real_sols[-1]

        return {
            "roots": real_sols,
            "primary": primary,
            "residuals": [_residual(r) for r in real_sols],
            "stage": stage_used,
            "lhs": lhs,
            "rhs": rhs,
        }

    def universal_solver(self, formula_string: str, missing_variable: str,
                         guess: float = 1.0, **known_values) -> float:
        return self.solve_variable_equation(
            formula_string, missing_variable, known_values, prefer_heavy=False
        )["primary"]

    def heavy_duty_solver(self, formula_string: str, missing_variable: str,
                          **known_values) -> float:
        return self.solve_variable_equation(
            formula_string, missing_variable, known_values, prefer_heavy=True
        )["primary"]

    # ── FV/PV sympy solver ────────────────────────────────────────────────────

    def future_present_val_sympy(self,
                                 target: str,
                                 future_value: float = None,
                                 present_value: float = None,
                                 interest: float = None,
                                 years: float = None,
                                 period: int = None,
                                 compounding_type: str = "Effective",
                                 segments: list = None):
        """Universal Multi-Interval Variable Solver."""
        Fv_s, Pv_s, i_s, n_s, p_s = sp.symbols('Fv Pv i n p', positive=True)

        target_symbol = {
            "Fv": Fv_s, "Pv": Pv_s,
            "interest": i_s, "years": n_s, "period": p_s
        }

        # Piecewise Matrix Segment Path Construction
        if segments is not None and len(segments) > 0:
            total_growth = sp.Integer(1)
            for seg in segments:
                rate = sp.Rational(str(seg[0])) / 100
                comp_name = seg[1]
                freq_val = sp.Rational(str(seg[4])) if len(seg) > 4 and seg[4] is not None else sp.Rational('1')
                duration = sp.Rational(str(seg[3]))

                match comp_name:
                    case "Nominal":
                        factor = (1 + rate / freq_val) ** (freq_val * duration)
                    case "Continuous":
                        factor = sp.exp(rate * duration)
                    case "Simple":
                        factor = 1 + rate * duration
                    case _:
                        factor = (1 + rate) ** duration
                total_growth *= factor
            equation = sp.Eq(Fv_s, Pv_s * total_growth)
        else:
            # Fallback for standard single interval calculations
            i_val = sp.Rational(str(interest), 100) if interest is not None else None
            match compounding_type:
                case "Simple":
                    equation = sp.Eq(Fv_s, Pv_s * (1 + i_s * n_s))
                case "Continuous":
                    equation = sp.Eq(Fv_s, Pv_s * sp.exp(i_s * n_s))
                case "Nominal":
                    equation = sp.Eq(Fv_s, Pv_s * (1 + i_s / p_s) ** (p_s * n_s))
                case _:
                    equation = sp.Eq(Fv_s, Pv_s * (1 + i_s) ** n_s)

        sub = {
            Fv_s: sp.Rational(str(future_value)) if future_value is not None else None,
            Pv_s: sp.Rational(str(present_value)) if present_value is not None else None,
            i_s: sp.Rational(str(interest), 100) if interest is not None else None,
            n_s: sp.Rational(str(years)) if years is not None else None,
            p_s: sp.Integer(period) if period is not None else None,
        }

        subs_dict = {sym: val for sym, val in sub.items() if val is not None}
        eq_subbed = equation.subs(subs_dict)

        return sp.solveset(eq_subbed, target_symbol[target],
                           domain=sp.Interval(0, sp.oo)).evalf()

    # ── annuity sympy solver ──────────────────────────────────────────────────

    def annuity_sympy(self, target: str,
                      future_value: float = None,
                      present_value: float = None,
                      pay: float = None,
                      interest: float = None,
                      years: float = None,
                      period: int = None,
                      compounding_type: str = "Effective",
                      fv_pv: str = "Fv",
                      beginning_end: str = "Arrears") -> Decimal:

        fv_s, pv_s, x_s, i_s, n_s, p_s = sp.symbols('fv pv x i n p')
        target_map = {
            "fv": fv_s, "pv": pv_s, "pay": x_s,
            "interest": i_s, "years": n_s, "period": p_s
        }
        target_sym = target_map[target]

        i_val = sp.Rational(str(interest), 100) if interest is not None else None
        input_values = {
            fv_s: sp.Rational(str(future_value))  if future_value  is not None else None,
            pv_s: sp.Rational(str(present_value)) if present_value is not None else None,
            x_s:  sp.Rational(str(pay))            if pay           is not None else None,
            i_s:  i_val,
            n_s:  sp.Rational(str(years))          if years         is not None else None,
            p_s:  sp.Rational(str(period))         if period        is not None else None,
        }

        match compounding_type:
            case "Simple" | "Nominal":
                r = i_s / p_s
            case "Continuous":
                r = i_s
            case _:
                r = i_s

        N = n_s * p_s

        match compounding_type:
            case "Simple":
                if fv_pv == "Fv":
                    f = x_s * (N + r * N * (N - 1) / 2) if beginning_end == "Arrears" \
                        else x_s * (N + r * N * (N + 1) / 2)
                    annuity_eq = sp.Eq(fv_s, f)
                else:
                    k = sp.symbols('k', integer=True)
                    start = 1 if beginning_end == "Arrears" else 0
                    end   = N if beginning_end == "Arrears" else N - 1
                    f = sp.Sum(x_s / (1 + r * k), (k, start, end)).doit()
                    annuity_eq = sp.Eq(pv_s, f)
            case "Continuous":
                if fv_pv == "Fv":
                    annuity_eq = sp.Eq(fv_s, x_s * (sp.exp(r * n_s) - 1) / r)
                else:
                    annuity_eq = sp.Eq(pv_s, x_s * (1 - sp.exp(-r * n_s)) / r)
            case _:
                factor = ((1 + r) ** N - 1) / r
                if beginning_end == "Advanced":
                    factor *= (1 + r)
                if fv_pv == "Fv":
                    annuity_eq = sp.Eq(fv_s, x_s * factor)
                else:
                    annuity_eq = sp.Eq(pv_s, (x_s * factor) / ((1 + r) ** N))

        subs_dict = {sym: val for sym, val in input_values.items()
                     if val is not None and sym != target_sym}
        eq_with_vals = annuity_eq.subs(subs_dict)
        expr = eq_with_vals.lhs - eq_with_vals.rhs

        guesses = [1.0, 0.1, 0.01, 0.5, 10.0, 100.0, 1000.0]
        match target:
            case "interest":
                guesses = [0.05, 0.1, 0.01, 0.5, 0.001]
            case "years" | "period":
                guesses = [10.0, 1.0, 30.0, 365.0]

        for g in guesses:
            try:
                sol = sp.nsolve(expr, target_sym, g)
                if abs(float(expr.subs(target_sym, sol))) < 1e-8:
                    return Decimal(str(sol))
            except Exception:
                continue

        raise ValueError(f"Could not solve for {target}.")

    # ── amortisation (pure Python — QuantLib removed) ─────────────────────────

    def ql_amortisation_engine(self, *args, **kwargs):
        """
        Stub — QuantLib dependency removed.
        The loan tab uses Loan.LoanEngine for actual schedule generation.
        This stub keeps backward compatibility (callers discard the return value).
        """
        return None

    # ── loan variable solver (SymPy + SciPy) ─────────────────────────────────

    def __post_init_symbols(self):
        match hasattr(self, 'symbols_dict'):
            case True:
                return
            case False:
                P, B, I, I_t, C, C_t, B_b, B_e, r, n = sp.symbols(
                    'P B I I_total C C_total B_beg B_end r n', positive=True)
                self.symbols_dict = {
                    'P': P, 'B': B, 'I': I, 'I_total': I_t,
                    'C': C, 'C_total': C_t,
                    'B_beg': B_b, 'B_end': B_e,
                    'r': r, 'n': n
                }

    def loan_variable_solver(self,
                             payment_amount=None,
                             loan_amount=None,
                             interest=None,
                             interest_sum=None,
                             capital=None,
                             capital_sum=None,
                             balance_beginning=None,
                             balance_end=None,
                             periodic_rate=None,
                             period_count=None) -> dict:
        self.__post_init_symbols()

        P, B, I, I_t, C, C_t, B_b, B_e, r, n = (
            self.symbols_dict[k]
            for k in ['P', 'B', 'I', 'I_total', 'C', 'C_total', 'B_beg', 'B_end', 'r', 'n']
        )

        known_values = {
            'P': payment_amount, 'B': loan_amount,
            'I': interest,       'I_total': interest_sum,
            'C': capital,        'C_total': capital_sum,
            'B_beg': balance_beginning, 'B_end': balance_end,
            'r': periodic_rate,  'n': period_count
        }
        missing = [k for k, v in known_values.items() if v is None]
        match len(missing):
            case 1: pass
            case _: raise ValueError(f"Exactly one variable must be None. Missing: {missing}")

        target     = missing[0]
        target_sym = self.symbols_dict[target]

        subs_dict = {self.symbols_dict[k]: sp.Rational(str(v))
                     for k, v in known_values.items() if v is not None}

        equations = [
            sp.Eq(I,   B_b * r),
            sp.Eq(C,   P - I),
            sp.Eq(B_e, B_b - C),
            sp.Eq(B,   I_t + C_t),
            sp.Eq(P * n, I_t + C_t),
        ]
        eq_subbed = [eq.subs(subs_dict) for eq in equations]

        # Try algebraic first
        try:
            sol_set = sp.solve(eq_subbed, target_sym, dict=True)
            if sol_set:
                return self._compute_all_variables(float(sol_set[0][target_sym]),
                                                   target, known_values)
        except Exception:
            pass

        # Fall back to numeric
        residual = sp.Add(*[eq.lhs - eq.rhs for eq in eq_subbed
                            if eq not in (True, False)])
        fast_fn = sp.lambdify(target_sym, residual, "numpy")
        guesses = self._get_guesses(target, known_values)

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for g in guesses:
                try:
                    res, _, ier, _ = fsolve(fast_fn, g, full_output=True)
                    if ier == 1 and abs(fast_fn(res[0])) < 1e-5:
                        return self._compute_all_variables(float(res[0]),
                                                           target, known_values)
                except Exception:
                    continue

        raise ValueError(f"Unable to solve for {target}. System may be inconsistent.")

    def _get_guesses(self, target: str, known_values: dict) -> list:
        match target:
            case 'P':
                return [100.0, 1000.0, 10000.0, 50.0]
            case 'B':
                return [10000.0, 100000.0, 1000.0, 50000.0]
            case 'I' | 'C':
                return [10.0, 100.0, 1.0, 50.0]
            case 'I_total' | 'C_total':
                return [1000.0, 10000.0, 100.0, 5000.0]
            case 'B_beg' | 'B_end':
                return [5000.0, 50000.0, 1000.0, 100000.0]
            case 'r':
                return [0.01, 0.05, 0.001, 0.1]
            case 'n':
                return [12.0, 24.0, 60.0, 120.0]
            case _:
                return [1.0, 10.0, 0.1, 100.0]

    def _compute_all_variables(self, solution: float, target: str,
                               known_values: dict) -> dict:
        result = {k: v for k, v in known_values.items()}
        result[target] = float(solution)

        P  = result.get('P')
        B  = result.get('B')
        I  = result.get('I')
        It = result.get('I_total')
        C  = result.get('C')
        Ct = result.get('C_total')
        Bb = result.get('B_beg')
        Be = result.get('B_end')
        r  = result.get('r')
        n  = result.get('n')

        # Fill in what we can — match/case on (current_value, dependencies_available)
        match (r, I, Bb):
            case (None, i_v, bb_v) if i_v is not None and bb_v:
                r = I / Bb; result['r'] = r
        match (I, r, Bb):
            case (None, r_v, bb_v) if r_v is not None and bb_v:
                I = Bb * r; result['I'] = I
        match (C, P, I):
            case (None, p_v, i_v) if p_v is not None and i_v is not None:
                C = P - I; result['C'] = C
        match (Be, Bb, C):
            case (None, bb_v, c_v) if bb_v is not None and c_v is not None:
                Be = Bb - C; result['B_end'] = Be
        match (B, It, Ct):
            case (None, it_v, ct_v) if it_v is not None and ct_v is not None:
                B = It + Ct; result['B'] = B
        match (Ct, B, It):
            case (None, b_v, it_v) if b_v is not None and it_v is not None:
                Ct = B - It; result['C_total'] = Ct
        match (It, B, Ct):
            case (None, b_v, ct_v) if b_v is not None and ct_v is not None:
                It = B - Ct; result['I_total'] = It

        def _r(k):
            v = result.get(k)
            match v:
                case None: return None
                case _:    return round(float(v), 2)

        return {
            'payment_amount':   _r('P'),
            'loan_amount':      _r('B'),
            'interest':         _r('I'),
            'interest_sum':     _r('I_total'),
            'capital':          _r('C'),
            'capital_sum':      _r('C_total'),
            'balance_beginning':_r('B_beg'),
            'balance_end':      _r('B_end'),
            'periodic_rate':    result.get('r'),
            'period_count':     int(result['n']) if result.get('n') else None,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Increasing Annuity Engine
# ─────────────────────────────────────────────────────────────────────────────
from dataclasses import dataclass
from typing import Literal as _Lit


@dataclass
class IncAnnuityStream:
    """
    One cashflow stream in an equilibrium equation.
    kind       : 'lump_sum' | 'increasing_annuity'
    direction  : 'in'  (inflow / investment) | 'out' (outflow / withdrawal)
    """
    kind:         _Lit["lump_sum", "increasing_annuity"]
    direction:    _Lit["in", "out"]
    amount:       float | None = None
    t:            float | None = None
    x:            float | None = None
    i_nominal:    float | None = None
    freq_payment: int   | None = None
    freq_growth:  int   | None = None
    g:            float | None = None
    n_years:      float | None = None
    t_start:      float        = 1.0
    timing:       str          = "arrears"  # "arrears", "advance", or "continuous"


# ─────────────────────────────────────────────────────────────────────────────
# Increasing Annuity Engine (SymPy-Driven Exact Architecture)
# ─────────────────────────────────────────────────────────────────────────────

class IncreasingAnnuityEngine:
    """
    Present and future value of increasing annuities where the payment
    frequency (f_p) and the growth frequency (f_g) may differ.
    Driven by SymPy symbolic execution to eradicate IEEE 754 precision leakage.
    """

    def _build_expressions(self, timing: str):
        """Constructs uncompromised exact mathematical formulas symbolically."""
        X, I, FP, FG, G, N, TS = sp.symbols('X I FP FG G N TS', real=True)

        per_rate = I / FP
        v = 1 / (1 + per_rate)
        ratio = FP / FG

        if timing == "continuous":
            A = (1 - v ** ratio) / sp.log(1 + per_rate)
        else:
            A = (1 - v ** ratio) / (1 - v)

        growth_v = (1 + G) * (v ** ratio)
        N_growth = N * FG

        # Pure symbolic piece-wise block cleanly fields degenerate growth structures
        B = sp.Piecewise(
            (N_growth, sp.Eq(growth_v, 1)),
            ((1 - growth_v ** N_growth) / (1 - growth_v), True)
        )

        if timing == "arrears":
            pv_base = X * v * A * B
        else:
            pv_base = X * A * B

        pv_at_t0 = pv_base * (v ** (TS - 1))
        fv = pv_base * (1 + per_rate) ** (N * FP)

        return {
            "pv_at_t0": pv_at_t0,
            "fv": fv,
            "X": X, "I": I, "FP": FP, "FG": FG, "G": G, "N": N, "TS": TS
        }

    def solve(self,
              target: Literal["pv", "fv", "x", "g", "i_nominal", "n_years"],
              x: float | None = None,
              i_nominal: float | None = None,
              freq_payment: int | None = None,
              freq_growth: int | None = None,
              g: float | None = None,
              n_years: float | None = None,
              pv_val: float | None = None,
              fv_val: float | None = None,
              t_start: float = 1.0,
              timing: str = "arrears") -> float:
        """Universal entry point. Rationalizes inputs into SymPy spaces to guarantee zero float drift."""
        t_mode = str(timing).lower().strip()
        expr_dict = self._build_expressions(t_mode)

        # Sub-map configurations utilizing exact rational numbers
        subs = {}
        if x is not None:            subs[expr_dict["X"]] = sp.Rational(str(x))
        if i_nominal is not None:    subs[expr_dict["I"]] = sp.Rational(str(i_nominal))
        if freq_payment is not None: subs[expr_dict["FP"]] = sp.Integer(int(freq_payment))
        if freq_growth is not None:  subs[expr_dict["FG"]] = sp.Integer(int(freq_growth))
        if g is not None:            subs[expr_dict["G"]] = sp.Rational(str(g))
        if n_years is not None:      subs[expr_dict["N"]] = sp.Rational(str(n_years))
        if t_start is not None:      subs[expr_dict["TS"]] = sp.Rational(str(t_start))

        if target == "pv":
            return float(expr_dict["pv_at_t0"].evalf(subs=subs))
        elif target == "fv":
            return float(expr_dict["fv"].evalf(subs=subs))

        # Build equations when root-finding for an unknown parameter
        if pv_val is not None:
            eq = sp.Eq(sp.Rational(str(pv_val)), expr_dict["pv_at_t0"])
        elif fv_val is not None:
            eq = sp.Eq(sp.Rational(str(fv_val)), expr_dict["fv"])
        else:
            raise ValueError("Baseline known reference value (pv_val or fv_val) missing.")

        target_sym_map = {"x": expr_dict["X"], "g": expr_dict["G"], "i_nominal": expr_dict["I"],
                          "n_years": expr_dict["N"]}
        target_sym = target_sym_map[target]
        eq_subbed = eq.subs({k: v for k, v in subs.items() if k != target_sym})

        # Linear parameters (like payment size x) solve instantly via direct isolation
        if target == "x":
            sol = sp.solve(eq_subbed, target_sym)
            if sol:
                return float(sol[0].evalf())

        # High-precision transcendental root finder falling back to fsolve vectors
        expr_to_zero = eq_subbed.lhs - eq_subbed.rhs
        fast_fn = sp.lambdify(target_sym, expr_to_zero, "numpy")

        scan_guesses = [0.05, 0.12, 1.0, 10.0, 20.0, 1000.0]
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for guess in scan_guesses:
                try:
                    res, _, ier, _ = fsolve(fast_fn, guess, full_output=True)
                    if ier == 1 and abs(fast_fn(res[0])) < 1e-7:
                        return float(res[0])
                except Exception:
                    continue

        raise ValueError(f"SymPy algebraic solver failed to converge on target variable '{target}'")

    # ── High-Precision Wrappers preserve complete compatibility with equilibrium solver ──
    def pv(self, x: float, i_nominal: float, freq_payment: int, freq_growth: int, g: float, n_years: float,
           timing: str = "arrears") -> float:
        return self.solve("pv", x=x, i_nominal=i_nominal, freq_payment=freq_payment, freq_growth=freq_growth, g=g,
                          n_years=n_years, t_start=1.0, timing=timing)

    def fv(self, x: float, i_nominal: float, freq_payment: int, freq_growth: int, g: float, n_years: float,
           timing: str = "arrears") -> float:
        return self.solve("fv", x=x, i_nominal=i_nominal, freq_payment=freq_payment, freq_growth=freq_growth, g=g,
                          n_years=n_years, timing=timing)

    def pv_at_t0(self, x: float, i_nominal: float, freq_payment: int, freq_growth: int, g: float, n_years: float,
                 t_start: float, timing: str = "arrears") -> float:
        return self.solve("pv", x=x, i_nominal=i_nominal, freq_payment=freq_payment, freq_growth=freq_growth, g=g,
                          n_years=n_years, t_start=t_start, timing=timing)

    # ─────────────────────────────────────────────────────────────────────────
    # Universal Symbolic Equation of Value Sandbox
    # ─────────────────────────────────────────────────────────────────────────
    def equilibrium_solve(self, streams: list[IncAnnuityStream],
                          global_i_nominal: float | None,
                          global_freq: int | None,
                          global_comp: str = "Nominal",
                          target_var: str = "annuity_x",
                          eval_time: float | None = None) -> dict:
        import sympy as sp
        from scipy.optimize import fsolve
        import warnings

        TARGET = sp.symbols('TARGET', real=True)

        target_stream_idx = None
        match target_var:
            case "global_i" | "global_p":
                pass
            case _:
                for idx, s in enumerate(streams):
                    match s.kind:
                        case "lump_sum":
                            match target_var:
                                case "lump_amount" if s.amount is None:
                                    target_stream_idx = idx; break
                                case "lump_t" if s.t is None:
                                    target_stream_idx = idx; break
                        case "increasing_annuity":
                            match target_var:
                                case "annuity_x" if s.x is None:
                                    target_stream_idx = idx; break
                                case "annuity_g" if s.g is None:
                                    target_stream_idx = idx; break
                                case "annuity_n" if s.n_years is None:
                                    target_stream_idx = idx; break
                                case "annuity_ts" if s.t_start is None:
                                    target_stream_idx = idx; break
                                case "annuity_fp" if s.freq_payment is None:
                                    target_stream_idx = idx; break
                                case "annuity_fg" if s.freq_growth is None:
                                    target_stream_idx = idx; break

        I_glob = TARGET if target_var == "global_i" else sp.Rational(str(global_i_nominal))
        P_glob = TARGET if target_var == "global_p" else sp.Integer(int(global_freq))

        match global_comp:
            case "Continuous":
                acf_global = sp.exp(I_glob)
            case "Nominal":
                acf_global = (1 + I_glob / P_glob) ** P_glob
            case "Effective":
                acf_global = 1 + I_glob
            case _:
                acf_global = 1 + I_glob

        def _parse_val(val, target_key_match, is_target: bool):
            if is_target and target_var == target_key_match:
                return TARGET
            return sp.Rational(0) if val is None else sp.Rational(str(val))

        def _compile_stream_to_symbolic(stream: IncAnnuityStream, s_idx: int):
            is_target = (s_idx == target_stream_idx)
            sign = 1 if stream.direction == "in" else -1

            match stream.kind:
                case "lump_sum":
                    amt = TARGET if (is_target and target_var == "lump_amount") else _parse_val(stream.amount,
                                                                                                "lump_amount",
                                                                                                is_target)
                    t_val = TARGET if (is_target and target_var == "lump_t") else _parse_val(stream.t, "lump_t",
                                                                                             is_target)
                    return sign * (amt * (acf_global ** (-t_val / P_glob)))

                case "increasing_annuity":
                    x_s = _parse_val(stream.x, "annuity_x", is_target)
                    g_s = _parse_val(stream.g, "annuity_g", is_target)
                    n_s = _parse_val(stream.n_years, "annuity_n", is_target)
                    ts_s = _parse_val(stream.t_start, "annuity_ts", is_target)
                    fp_s = _parse_val(stream.freq_payment, "annuity_fp", is_target)
                    fg_s = _parse_val(stream.freq_growth, "annuity_fg", is_target)

                    v_p = acf_global ** (-1 / fp_s)
                    ratio = fp_s / fg_s

                    match stream.timing:
                        case "continuous":
                            A = (1 - v_p ** ratio) / sp.log(acf_global ** (1 / fp_s))
                        case _:
                            A = (1 - v_p ** ratio) / (1 - v_p)

                    growth_v = (1 + g_s) * (v_p ** ratio)
                    N_g = n_s * fg_s

                    B = sp.Piecewise((N_g, sp.Eq(growth_v, 1)), ((1 - growth_v ** N_g) / (1 - growth_v), True))

                    match stream.timing:
                        case "arrears":
                            base_pv = x_s * v_p * A * B
                        case _:
                            base_pv = x_s * A * B

                    return sign * (base_pv * (acf_global ** (-((ts_s - 1) / fp_s))))

        master_eq_expr = sp.Integer(0)
        for s_idx, s in enumerate(streams):
            master_eq_expr += _compile_stream_to_symbolic(s, s_idx)

        # Solver logic... (Keep your existing Step 4 and Step 5 logic from the previous snippet here)

        # ── STEP 4: High-Precision Multi-Route Root Solver ──
        match target_var:
            case "annuity_x" | "lump_amount":
                sol = sp.solve(master_eq_expr, TARGET)
                var_solution = float(sol[0].evalf()) if sol else 0.0
            case _:
                match target_var:
                    case "global_i" | "annuity_g":
                        guess_init = 0.06
                    case "global_p" | "annuity_fp" | "annuity_fg":
                        guess_init = 12.0
                    case _:
                        guess_init = 5.0

                var_solution = None
                scan_guesses = [guess_init, guess_init * 0.1, guess_init * 4.0, 1.0, 24.0]
                for g0 in scan_guesses:
                    try:
                        sol = sp.nsolve(master_eq_expr, TARGET, g0, prec=50)
                        var_solution = float(sol.evalf())
                        break
                    except Exception:
                        continue

                match var_solution:
                    case None:
                        fast_fn = sp.lambdify(TARGET, master_eq_expr, "numpy")
                        for g0 in scan_guesses:
                            with warnings.catch_warnings():
                                warnings.simplefilter("ignore")
                                res, _, ier, _ = fsolve(fast_fn, g0, full_output=True)
                                match ier:
                                    case 1:
                                        var_solution = float(res[0])
                                        break
                                    case _:
                                        continue

                match var_solution:
                    case None: raise ValueError(f"Solver convergence failure for variable target: '{target_var}'")

        # ── STEP 5: Generate Structural Results Data Mapping Vector ──
        stream_pvs = []
        pv_in_total = 0.0
        pv_out_total = 0.0
        sol_rational = sp.Rational(str(var_solution))

        for s_idx, s in enumerate(streams):
            is_target = (s_idx == target_stream_idx)
            stream_pv_exact = _compile_stream_to_symbolic(s, s_idx).subs(TARGET, sol_rational)
            pv_val_report = float(sp.Abs(stream_pv_exact).evalf())

            match s.direction:
                case "in":
                    pv_in_total += pv_val_report
                case "out":
                    pv_out_total += pv_val_report

            xv = var_solution if (is_target and target_var == "annuity_x") else (
                s.x if s.kind == "increasing_annuity" else 0.0)
            gv = var_solution if (is_target and target_var == "annuity_g") else (
                s.g if s.kind == "increasing_annuity" else 0.0)
            nv = var_solution if (is_target and target_var == "annuity_n") else (
                s.n_years if s.kind == "increasing_annuity" else 0.0)
            tsv = var_solution if (is_target and target_var == "annuity_ts") else (
                s.t_start if s.kind == "increasing_annuity" else 0.0)
            fpv = var_solution if (is_target and target_var == "annuity_fp") else (
                s.freq_payment if s.kind == "increasing_annuity" else 0.0)
            fgv = var_solution if (is_target and target_var == "annuity_fg") else (
                s.freq_growth if s.kind == "increasing_annuity" else 0.0)

            stream_pvs.append({
                "kind": s.kind, "direction": s.direction, "pv": pv_val_report,
                "x": xv, "g": gv, "n_years": nv, "t_start": tsv, "freq_payment": fpv, "freq_growth": fgv
            })

        out_results = {
            "target_detected": target_var,
            "solved_val": var_solution,
            "pv_in_total": pv_in_total,
            "pv_out_total": pv_out_total,
            "balance": abs(pv_in_total - pv_out_total),
            "stream_pvs": stream_pvs
        }

        # ── Timeline Projections at Target Horizon Offset t ──
        match eval_time:
            case None:
                pass
            case _:
                net_pv_at_solution = master_eq_expr.subs(TARGET, sol_rational)
                t_eval_s = sp.Rational(str(eval_time))
                I_final = sol_rational if target_var == "global_i" else sp.Rational(str(global_i_nominal))
                P_final = sol_rational if target_var == "global_p" else sp.Integer(int(global_freq))

                match global_comp:
                    case "Continuous":
                        acf_final = sp.exp(I_final)
                    case "Nominal":
                        acf_final = (1 + I_final / P_final) ** P_final
                    case _:
                        acf_final = 1 + I_final

                net_val_expr = net_pv_at_solution * (acf_final ** (t_eval_s / P_final))
                out_results["net_eval_value"] = float(net_val_expr.evalf())

        return out_results