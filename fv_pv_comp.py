import sympy as sp
from decimal import Decimal


class FinancialCalculator:
    def solve_financials(self,
                         target: str,
                         future_value: float = None,
                         present_value: float = None,
                         interest: float = None,
                         years: float = None,
                         period: int = None,
                         compounding_type: str = "Simple"):

        # 1. Initialize purely mathematical symbols
        Fv, Pv, i, n, p = sp.symbols('Fv, Pv, i, n, p')

        # Map your string targets to the actual SymPy symbols
        symbol_map = {
            'Fv': Fv,
            'Pv': Pv,
            'i': i,
            'n': n,
            'p': p
        }

        # Validate target
        if target not in symbol_map:
            raise ValueError(f"Target must be one of {list(symbol_map.keys())}")

        # 2. Define the equations ALGEBRAICALLY (No numbers yet)
        if compounding_type == "Simple":
            equation = sp.Eq(Fv, Pv * (1 + i * (n * p)))
        elif compounding_type == "Effective":
            equation = sp.Eq(Fv, Pv * (1 + i) ** (n * p))
        else:
            equation = sp.Eq(Fv, Pv * (1 + i / p) ** (n * p))

        # 3. Format inputs (handle interest decimal conversion safely)
        interest_val = float(Decimal(interest) / Decimal(100)) if interest is not None else None

        # 4. Map known parameters to their SymPy symbols
        input_values = {
            Fv: future_value,
            Pv: present_value,
            i: interest_val,
            n: years,
            p: period
        }

        # 5. Build a dictionary of ONLY the values we know (Filter out None)
        # We also ensure we don't accidentally substitute a value for our target
        subs_dict = {sym: val for sym, val in input_values.items()
                     if val is not None and sym != symbol_map[target]}

        # 6. Substitute the known numbers into the algebraic equation
        equation_with_values = equation.subs(subs_dict)

        # 7. Solve for the target symbol
        target_symbol = symbol_map[target]
        solution = sp.solveset(equation_with_values, target_symbol)

        return solution


# --- Example Usage ---
calc = FinancialCalculator()

# Solving for Future Value
print("Solving for Fv:", calc.solve_financials(target='Fv', present_value=1000, interest=5, years=10, period=1))

# Solving for Present Value (Notice Fv is provided, Pv is left out)
print("Solving for Pv:", calc.solve_financials(target='Pv', future_value=1500, interest=5, years=10, period=1))

# Solving for Interest Rate
print("Solving for i:", calc.solve_financials(target='i', future_value=1500, present_value=1000, years=10, period=1))