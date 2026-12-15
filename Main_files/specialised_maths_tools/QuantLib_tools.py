import QuantLib as ql
import math
import numpy as np
import sympy as sp
from scipy.optimize import fsolve
import warnings
from decimal import Decimal

_original_period_str = ql.Period.__str__

def safe_period_str(self):
    if self.units() == ql.Milliseconds:
        return f"{self.length()} Millisecond(s)"
    elif self.units() == ql.Microseconds:
        return f"{self.length()} Microsecond(s)"
    return _original_period_str(self)

ql.Period.__str__ = safe_period_str
ql.Period.__repr__ = safe_period_str

class ExtremePeriodFactory:
    """An O(1) mathematical optimizer for scaling to high-frequency trading tenors."""

    UNITS_PER_YEAR = {
        ql.Years: 1,  # Added Years for completeness
        ql.Months: 12,
        ql.Weeks: 52,
        ql.Days: 365,
        ql.Hours: 8760,
        ql.Minutes: 525600,
        ql.Seconds: 31536000,
        ql.Milliseconds: 31536000000
    }

    # The maximum value a C++ 32-bit signed integer can hold
    MAX_QL_INT = 2147483647

    @classmethod
    def build(cls, target_frequency: float) -> ql.Period:

        # 1. THE GUARD CLAUSE
        if target_frequency <= 0 or math.isinf(target_frequency) or math.isnan(target_frequency):
            raise ValueError(f"Invalid frequency: {target_frequency}. Must be a positive, finite number.")

        candidates = []

        for unit, max_units_in_year in cls.UNITS_PER_YEAR.items():

            ideal_length = int(round(max_units_in_year / target_frequency))

            # --- THE 32-BIT BYPASS ---
            # If the calculated length is too large for QuantLib to hold in memory,
            # we just skip this unit entirely. (Smaller units will handle it fine).
            if ideal_length > cls.MAX_QL_INT:
                continue

            # Prevent 0-length periods
            ideal_length = max(1, ideal_length)

            candidates.append(ql.Period(ideal_length, unit))

        # 2. THE COST FUNCTION
        def calculate_error(period: ql.Period) -> float:
            unit = period.units()
            length = period.length()

            annual_multiplier = cls.UNITS_PER_YEAR[unit]
            implied_freq = annual_multiplier / length

            base_error = abs(implied_freq - target_frequency)

            penalties = {
                ql.Years: 0.0,
                ql.Months: 0.000001,  # Slightly penalize months so Years wins exact ties
                ql.Weeks: 0.00001,
                ql.Days: 0.00005,
                ql.Hours: 0.0001,
                ql.Minutes: 0.0005,
                ql.Seconds: 0.001,
                ql.Milliseconds: 0.005
            }

            return base_error + penalties.get(unit, 0.0)

        # 3. EVALUATE
        # We add a failsafe in case the target frequency is so small that EVERY unit overflows
        if not candidates:
            raise ValueError(f"Target frequency {target_frequency} is too small to be represented.")

        best_period = min(candidates, key=calculate_error)

        return best_period

class UniversalMaturityEngine:

    def __init__(self, payment_per_period: float, initial_balance: float):
        self.P = sp.Rational(payment_per_period)
        self.B_0 = sp.Rational(initial_balance)

        # Define our continuous calculus symbols
        # 'positive=True' helps SymPy optimize the integration paths
        self.s, self.t, self.T = sp.symbols('s t T', positive=True)

    def _build_piecewise_curve(self, rate_matrix: np.ndarray):
        """
        Translates a NumPy array of rate changes into a SymPy Piecewise function.
        rate_matrix shape: (N, 2) -> [[Rate, End_Period], ...]
        """
        conditions = []
        for row in rate_matrix:
            rate = sp.log((1 + sp.Rational(row[0])))
            end_period = sp.Rational(row[1])
            conditions.append((rate, self.t <= end_period))

        # Add a fallback condition (True) to prevent SymPy domain errors if T extends past our data
        conditions.append((sp.log(1 + sp.Rational(rate_matrix[-1, 0])), True))

        return sp.Piecewise(*conditions)

    def _build_integral_equation(self, r_t):

        # Step A: Inner Integral (Total accumulated interest up to time 's')
        accumulated_interest = sp.integrate(r_t, (self.t, 0, self.s))

        # Step B: Outer Integral (Sum of all discounted payments up to 'T')
        present_value = sp.integrate(self.P * sp.exp(-accumulated_interest), (self.s, 0, self.T))

        # Step C: The Residual (PV - Loan Amount)
        return present_value - self.B_0

    def solve_zero_state(self, rate_matrix: np.ndarray):
        """
        The main pipeline: Builds the math, lambdifies to C, and solves.
        """
        # 1. Build the SymPy math tree
        r_t = self._build_piecewise_curve(rate_matrix)
        residual_eq = self._build_integral_equation(r_t)

        # 2. Translate to a high-speed C-level NumPy function
        fast_residual = sp.lambdify(self.T, residual_eq, "numpy")

        guesses = [1.0, 0.1, 10.0, 100.0, 1000.0, 10000.0, 100000.0, 1000000.0, 10000000.0]

        solution = None

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for guess in guesses:
                result, infodict, ier, mesg = fsolve(fast_residual, guess, full_output=True)
                if ier == 1:
                    if abs(fast_residual(result[0])) < 1e-5:
                        solution = float(result[0])
                        break

        if solution is None:
            raise ValueError("fsolve could not find a valid zero-state.")

        return Decimal(solution), fast_residual


class DiscreteMaturityEngine:
    def __init__(self, payment_per_period: float, initial_balance: float):
        self.P = sp.Rational(str(payment_per_period))
        self.B_0 = sp.Rational(str(initial_balance))

        # 'T' is our continuous fractional period count
        self.T = sp.Symbol('T', positive=True)

    def _build_discrete_residual(self, rate_matrix: np.ndarray):
        conditions = []
        accumulated_pv = sp.Rational(0)
        accumulated_discount = sp.Rational(1)
        prev_period = sp.Rational(0)

        for row in rate_matrix:
            i = sp.Rational(str(row[0]))
            end_period = sp.Rational(str(row[1]))

            # 1. The Symbolic Equation for this specific zone
            zone_time = self.T - prev_period

            # The exact discrete algebraic formula (Present Value of an Annuity)
            zone_annuity = (1 - (1 + i) ** (-zone_time)) / i
            zone_pv = self.P * accumulated_discount * zone_annuity

            # Total PV if T falls inside this boundary
            total_equation = accumulated_pv + zone_pv
            conditions.append((total_equation, self.T <= end_period))

            # 2. Update the numeric constants for the NEXT zone
            max_zone_time = end_period - prev_period
            max_zone_annuity = (1 - (1 + i) ** (-max_zone_time)) / i

            accumulated_pv += self.P * accumulated_discount * max_zone_annuity
            accumulated_discount *= (1 + i) ** (-max_zone_time)
            prev_period = end_period

        # Fallback condition to prevent Domain Errors if fsolve guesses too high
        conditions.append((total_equation, True))

        # Return the final Piecewise tree - Balance = 0
        return sp.Piecewise(*conditions) - self.B_0

    def solve_zero_state(self, rate_matrix: np.ndarray):

        residual_eq = self._build_discrete_residual(rate_matrix)

        fast_residual = sp.lambdify(self.T, residual_eq, "numpy")

        # 3. Robust hunt for the exact zero-state
        guesses = [1.0, 0.1, 0.01, 0.001, 0.0001, 0.00001, 10.0, 100.0, 1000.0, 10000.0, 100000.0]
        solution = None

        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            for guess in guesses:
                result, infodict, ier, mesg = fsolve(fast_residual, guess, full_output=True)
                if ier == 1:
                    # Tight tolerance check
                    if abs(fast_residual(result[0])) < 1e-5:
                        solution = float(result[0])
                        break

        if solution is None:
            raise ValueError("fsolve could not find a valid zero-state.")

        return Decimal(str(solution)), fast_residual

if __name__ == "__main__":
    engine = DiscreteMaturityEngine(payment_per_period=12000, initial_balance=400000)

    # Matrix: [Discrete_Rate, End_Period]
    rate_changes = np.array([
        [0.0075, 50],
    ])

    exact_periods, formula = engine.solve_zero_state(rate_matrix=rate_changes)

    print(f"Exact Discrete Periods (T): {exact_periods}")

    ceiled = math.ceil(exact_periods)

    print(f"Discrete Zero-State (Schedule Array length): {ceiled}")

    periods_array = np.arange(0, ceiled + 1)
    notionals_array = formula(periods_array)
    notionals = np.array([float(val) for val in notionals_array])
    notionals = notionals * -1
    notionals[-1] = 0
    print(notionals)
