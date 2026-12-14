"""
graph_engine.py — Vectorized Visualization Core
Converts symbolic formulas into ultra-fast NumPy arrays via sp.lambdify.
"""
import numpy as np
import sympy as sp
import math


class GraphEngine:
    def __init__(self):
        # Declare explicit timeline symbols
        self.t = sp.Symbol('t', real=True, positive=True)
        self.PV = sp.Symbol('PV', real=True, positive=True)
        self.r = sp.Symbol('r', real=True, positive=True)
        self.j = sp.Symbol('j', real=True, positive=True)
        self.x = sp.Symbol('x', real=True, positive=True)
        self.g = sp.Symbol('g', real=True, positive=True)

        # 1. Build Single Lump Sum symbolic equations
        self._lump_nom_expr = self.PV * (1 + self.r / 100) ** self.t
        self._lump_real_expr = self.PV * ((1 + self.r / 100) / (1 + self.j / 100)) ** self.t

        # Compile symbolic formulas into hyper-fast C-level vectorized arrays
        self._lambdif_lump_nom = sp.lambdify((self.t, self.PV, self.r), self._lump_nom_expr, 'numpy')
        self._lambdif_lump_real = sp.lambdify((self.t, self.PV, self.r, self.j), self._lump_real_expr, 'numpy')

    def evaluate_lump_sum_trace(self, pv: float, nom_rate: float, inflation: float, total_years: int) -> tuple[
        np.ndarray, np.ndarray, np.ndarray]:
        """Returns (years_vector, nominal_values, real_values) generated via lambdify."""
        years_vector = np.arange(1, total_years + 1)
        nominal_values = self._lambdif_lump_nom(years_vector, pv, nom_rate)
        real_values = self._lambdif_lump_real(years_vector, pv, nom_rate, inflation)
        return years_vector, nominal_values, real_values

    def evaluate_annuity_trace(self, x: float, g: float, fp: int, fg: int, total_years: int) -> tuple[
        np.ndarray, np.ndarray, np.ndarray]:
        """
        Generates payment size projections and cumulative outturn matrices.
        Uses NumPy arrays to trace step-wise growth adjustments cleanly.
        """
        years_vector = np.arange(1, total_years + 1)

        # Determine the exact step-growth cycles using NumPy's floor function
        growth_cycles = np.floor((years_vector - 1) * fg)
        yearly_payment_sizes = x * ((1.0 + g) ** growth_cycles)
        nominal_cashflows = yearly_payment_sizes * fp

        # Construct cumulative tracking arrays
        nominal_cumulative = np.cumsum(nominal_cashflows)

        # Deflate currency vectors over time to match true base purchasing metrics
        inflation_discounting_factors = (1.0 + g) ** years_vector
        real_cumulative = np.cumsum(nominal_cashflows / inflation_discounting_factors)

        return years_vector, nominal_cumulative, real_cumulative

    def evaluate_opportunity_cost_trace(self, loan_pmt: float, loan_rate_pct: float, invest_rate_pct: float,
                                        total_years: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Generates coordinate arrays mapping total debt repayments vs shadow investment values."""
        total_months = total_years * 12
        months_vector = np.arange(0, total_months + 1)

        # Debt tracking vector
        total_repaid_trace = loan_pmt * months_vector

        # Investment tracking vector via compound geometric series expansion
        r_invest = (invest_rate_pct / 100.0) / 12.0
        if r_invest == 0:
            shadow_investment_trace = loan_pmt * months_vector
        else:
            shadow_investment_trace = loan_pmt * ((1.0 + r_invest) ** months_vector - 1.0) / r_invest

        return months_vector, total_repaid_trace, shadow_investment_trace