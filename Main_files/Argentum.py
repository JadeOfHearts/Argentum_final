"""
Argentum.py — Financial Engine Component
Refactored to use SymPy exact fractions for Interest Conversion tracking.
"""

from decimal import Decimal
import math
import datetime
import sympy as sp
from Main_files.utilities.utils import symbol_conversion
from simpleeval import simple_eval

Modes_menu = """1 - Settings
2 - Calculator
3 - Convertion_%
4 - Financial Calculator
5 - Exit"""


def get_smart_input(prompt):
    raw_input = input(prompt)
    clean_expression = symbol_conversion(raw_input)
    safe_math = {k: v for k, v in math.__dict__.items() if not k.startswith("__")}
    result = simple_eval(clean_expression,
                         functions={'Decimal': Decimal, **safe_math},
                         names={'pi': math.pi, 'e': math.e})
    return float(result)


def Calculator():
    try:
        result = get_smart_input("Equation: ")
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error evaluating equation: {e}")


def Settings() -> str:
    print("In progress")


# ─────────────────────────────────────────────────────────────────────────────
# SymPy-Driven Interest Converter (Absolute Precision Build)
# ─────────────────────────────────────────────────────────────────────────────
class InterestConverter:
    """
    Converts between interest rate types (Simple, Effective, Nominal, Continuous)
    using SymPy symbolic fractions to isolate and eradicate IEEE 754 float drift.
    """

    def __init__(self):
        self.unit_per_year = {
            1: 1.0, 2: 2.0, 3: 4.0, 4: 6.0,
            5: 12.0, 6: 24.0, 7: 26.0, 8: 52.0,
            9: 104.0, 10: 365.0
        }

    # ── helpers ──────────────────────────────────────────────────────────────

    def get_frequency_value(self, freq_idx):
        """Maps frequency parameters cleanly into uncompromised rational spaces."""
        try:
            val = int(freq_idx)
            if val in self.unit_per_year:
                return sp.Rational(str(self.unit_per_year[val]))
        except (ValueError, TypeError):
            pass
        return sp.Rational(str(freq_idx))

    @staticmethod
    def _year_fraction(start_date, end_date) -> float:
        """Actual/365 Day Count Engine."""

        def _to_pydate(d):
            if isinstance(d, (datetime.date, datetime.datetime)):
                return d if isinstance(d, datetime.date) else d.date()
            try:
                return datetime.date(d.year(), d.month(), d.dayOfMonth())
            except Exception:
                return d

        d1 = _to_pydate(start_date)
        d2 = _to_pydate(end_date)
        return (d2 - d1).days / 365.0

    # ── core conversion ───────────────────────────────────────────────────────

    def _annual_compound_factor(self, rate_pct, comp_idx: int, freq_val):
        """Evaluates Annual Compound Factor (ACF) with pure symbolic precision."""
        r = sp.Rational(str(rate_pct)) / 100
        fv = sp.Rational(str(freq_val))

        match int(comp_idx):
            case 4:  # Continuous  — ACF = e^δ
                return sp.exp(r)
            case 3:  # Nominal     — ACF = (1 + r_nom / n)^n
                return (1 + r / fv) ** fv
            case 2:  # Effective   — periodic effective rate
                if fv <= 1:
                    return 1 + r
                return (1 + r) ** fv
            case _:  # Simple
                if fv <= 1:
                    return 1 + r
                return 1 + r * fv

    def _rate_from_acf(self, acf, comp_idx: int, freq_val):
        """Extracts exact rate vectors back out from a target symbolic ACF."""
        fv = sp.Rational(str(freq_val))

        match int(comp_idx):
            case 4:  # Continuous
                annual = sp.log(acf) * 100
                periodic = annual
                main = annual

            case 3:  # Nominal
                per_factor = acf ** (1 / fv)
                periodic = (per_factor - 1) * 100
                annual = periodic * fv
                main = annual

            case 2:  # Effective
                if fv <= 1:
                    annual = periodic = main = (acf - 1) * 100
                else:
                    periodic = (acf ** (1 / fv) - 1) * 100
                    annual = (acf - 1) * 100
                    main = periodic

            case _:  # Simple
                annual = (acf - 1) * 100
                if fv <= 1:
                    periodic = annual
                    main = annual
                else:
                    periodic = annual / fv
                    main = periodic

        # Align "main" outputs with master architectural routing rules
        match (int(comp_idx), int(comp_idx) != 4 and fv <= 1):
            case (3, _):
                main = annual
            case (_, True):
                main = annual
            case _:
                pass

        return annual, periodic, main

    def convert(self,
                rate_pct,
                from_comp_idx: int, from_freq_idx,
                to_comp_idx: int, to_freq_idx,
                start_date=None, end_date=None) -> dict:
        """Universal conversion junction. Resolves calculations completely inside SymPy."""
        from_fv = self.get_frequency_value(from_freq_idx)
        to_fv = self.get_frequency_value(to_freq_idx)

        # Process compound metrics via strict symbolic arrays
        acf = self._annual_compound_factor(rate_pct, from_comp_idx, from_fv)
        annual, periodic, main = self._rate_from_acf(acf, to_comp_idx, to_fv)

        # High-precision evaluation prevents intermediate float degradation leakage
        return {
            'annual': float(annual.evalf()),
            'periodic': float(periodic.evalf()),
            'main': float(main.evalf())
        }

    # ── label helper (unchanged API) ─────────────────────────────────────────

    def identify_rate_type(self, comp_idx: int, freq_idx) -> str:
        match comp_idx:
            case 4:
                return "Continuous"
            case 1:
                return "Simple"
            case _:
                return "Effective" if self.get_frequency_value(freq_idx) <= 1 else "Nominal"


# ─────────────────────────────────────────────────────────────────────────────
# CLI helpers  (unchanged)
# ─────────────────────────────────────────────────────────────────────────────

def per_conv_start():
    converter = InterestConverter()
    try:
        rate_val = get_smart_input("Enter rate(%): ")
        print("\nCompounding types:\n1 - Simple\n2 - Effective\n3 - Nominal\n4 - Continuous")
        from_comp = int(input("Current compounding type: "))
        to_comp = int(input("Intended compounding type: "))
        print("1:Annual 2:Semi-annual 3:Quarterly 4:Bimonthly 5:Monthly "
              "6:Semi-monthly 7:Biweekly 8:Weekly 9:Semi-weekly 10:Daily")
        from_freq = int(input("Current Frequency: "))
        to_freq = int(input("Intended Frequency: "))

        res = converter.convert(rate_val, from_comp, from_freq, to_comp, to_freq)
        label_from = converter.identify_rate_type(from_comp, from_freq)
        label_to = converter.identify_rate_type(to_comp, to_freq)

        print(f"\n--- Results ---")
        print(f"Input:  {rate_val}% ({label_from})")
        print(f"Output: {res['main']:.6f}% ({label_to})")
        if to_freq > 1:
            print(f"Periodic Rate: {res['periodic']:.6f}%")
            if label_to != "Nominal":
                print(f"Annual Equivalent: {res['annual']:.6f}%")

    except Exception as e:
        print(f"\n[!] A calculation error occurred: {e}")


def Financial_Calculator() -> str:
    print("In progress")


def Exit_program():
    print("Exiting program...")
    import sys
    sys.exit()


Modes_map = {1: Settings,
             2: Calculator,
             3: per_conv_start,
             4: Financial_Calculator,
             5: Exit_program}

if __name__ == "__main__":
    while True:
        print(Modes_menu)
        choice = input("Mode: ")
        try:
            mode_id = int(choice)
            if mode_id in Modes_map:
                Modes_map[mode_id]()
            else:
                print("Invalid mode")
        except ValueError:
            print("Invalid")