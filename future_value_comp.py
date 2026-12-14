import QuantLib as ql
import math
import decimal as dc

class FinancialEngine_Fixed:
    """
    Corrected version of the FinancialEngine for Future Value calculation.
    Matches the InterestConverter mapping from Argentum.py to ensure the math
    remains consistent across the entire toolkit.
    """
    def __init__(self):
        # We define these dictionaries to match the user's existing logic
        self.comp_map = {"Simple": 1, "Effective": 2, "Nominal": 3}
        # Mapping constants for QuantLib's internal engines
        self.comp_types = {1: ql.Simple, 2: ql.Compounded, 3: ql.Compounded}
        self.day_counter = ql.Actual365Fixed()

    def future_value(self,
                     principal: float,
                     compounding_type: str,
                     years: int,
                     frequency: int, # e.g., 1 for Annual, 12 for Monthly
                     day: int,
                     month: int,
                     year: int,
                     test_rate: float) -> float:
        """
        Calculates the Future Value using a QuantLib FlatForward term structure.
        
        FIXED ISSUES:
        1. Type Mismatch: ql.FlatForward expects an integer 'Frequency' enum, not a float.
        2. Logic Error: Nominal rates are annual (p.a.), but Effective/Simple are periodic in this toolkit.
        3. Standardization: Using impliedRate ensures we pass a correctly annualized rate to the engine.
        """
        
        # 1. Get the Compounding ID (1=Simple, 2=Effective, 3=Nominal)
        comp_num = self.comp_map[compounding_type]
        rate_decimal = test_rate / 100.0
        
        # 2. Match the Argentum.py logic for periodic vs. annual rates:
        # - Nominal (3): Treated as an annual rate (p.a.)
        # - Effective (2): Treated as a periodic rate (growth per period)
        # - Simple (1): Treated as a periodic rate (growth per period)
        
        if comp_num == 3: # Nominal
            # Nominal rates are annual rates that are divided by the frequency.
            periodic_rate = rate_decimal / frequency
            t_period = 1.0 / frequency
        else: # Effective (2) or Simple (1)
            # These are treated as periodic rates based on your InterestConverter logic.
            # If the frequency is 1 (Annual), it is the growth per year.
            periodic_rate = rate_decimal
            t_period = 1.0 / frequency if frequency > 1 else 1.0

        # 3. Create a QuantLib 'InterestRate' object as a "Ground Truth"
        # We always imply an ANNUAL rate to standardize it for the term structure.
        # This prevents the errors caused by passing periodic rates into annual slots.
        source_rate_obj = ql.InterestRate.impliedRate(
            1.0 + periodic_rate,
            self.day_counter,
            self.comp_types[comp_num],
            ql.Annual,
            t_period
        )

        # 4. Set up the Term Structure (FlatForward) correctly
        start_date = ql.Date(day, month, year)
        ql.Settings.instance().evaluationDate = start_date
        
        # Use the standardized annual rate from our smart object.
        rate_handle = ql.QuoteHandle(ql.SimpleQuote(source_rate_obj.rate()))
        
        # FIXED: We use the frequency and compounding rule directly from the
        # InterestRate object. Since we implied an 'Annual' rate, source_rate_obj.frequency()
        # will always be ql.Annual (integer 1), which is safe for FlatForward.
        flat_curve = ql.FlatForward(
            start_date,
            rate_handle,
            self.day_counter,
            source_rate_obj.compounding(),
            source_rate_obj.frequency() # Correctly returns an integer (ql.Annual)
        )

        # 5. Calculate Future Value via the Discount Factor
        # years * 1.0 handles the conversion to float safely
        end_date = start_date + ql.Period(int(years), ql.Years)
        df = flat_curve.discount(end_date)
        
        # The Discount Factor (df) represents the value today of $1 in the future.
        # To find FV: Principal / df
        fv = principal / df
        return fv

# --- Line-by-Line Evaluation of why the original code failed ---
"""
CRITICAL FIXES:
1. frequency = 1.0 / frequency 
   -> WRONG: This turned an integer (12) into a float (0.083). 
   -> QuantLib's FlatForward requires an integer enum for frequency.

2. test_rate = test_rate / frequency (for Nominal)
   -> WRONG: You were dividing the rate but then passing it to a 
      Compounding engine that expected the full annual rate. 
      This resulted in "double division" or incorrect discounting.

3. Lack of Standardization:
   -> QuantLib engines are strictly defined (Annual vs. Monthly). 
      By using 'impliedRate' first, we "translate" your periodic rates 
      into a format that the FlatForward engine understands perfectly.
"""

if __name__ == "__main__":
    # Test cases matching your toolkit's logic
    engine = FinancialEngine_Fixed()
    
    # Example 1: 12% Nominal Monthly for 1 year
    # Math: 1000 * (1.01)^12 = 1126.83
    res_nom = engine.future_value(1000, "Nominal", 1, 12, 1, 1, 2024, 12.0)
    print(f"--- Nominal Test ---")
    print(f"Principal: 1000, 12% Nominal Monthly, 1 Year")
    print(f"Result: {res_nom:.4f} (Expected: 1126.8250)")

    # Example 2: 10% Simple Annual for 2 years
    # Math: 1000 * (1 + 0.10 * 2) = 1200
    res_sim = engine.future_value(1000, "Simple", 2, 1, 1, 1, 2024, 10.0)
    print(f"\n--- Simple Test ---")
    print(f"Principal: 1000, 10% Simple Annual, 2 Years")
    print(f"Result: {res_sim:.4f} (Expected: 1200.0000)")
    
    # Example 3: 5% Effective Monthly for 2 months (0.1666 years)
    # Math: 1000 * (1.05)^2 = 1102.50
    # Note: Period(2, Months) is used here for 2 months.
    # In your code, you pass 'years', so let's verify growth over 1 year (12 periods).
    # Math: 1000 * (1.05)^12 = 1795.86
    res_eff = engine.future_value(1000, "Effective", 1, 12, 1, 1, 2024, 5.0)
    print(f"\n--- Effective Test ---")
    print(f"Principal: 1000, 5% Effective Monthly (Periodic), 1 Year")
    print(f"Result: {res_eff:.4f} (Expected: 1795.8563)")
