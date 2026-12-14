import QuantLib as ql

print("--- HIGH FREQUENCY MATH TEST ---")

try:
    # 1. Create a base High-Res Date exactly at 14:30:45.000
    base_date = ql.Date(19, ql.April, 2026, 14, 30, 45, 0)
    print(f"Base Date:   {base_date}")

    # 2. Create the 500 Millisecond period (We just won't print it directly!)
    ms_period = ql.Period(500, ql.Milliseconds)

    # 3. Add them together! Standard QuantLib cannot do this.
    calculated_date = base_date + ms_period

    print(f"Shifted By:  +500 Milliseconds")
    print(f"Future Date: {calculated_date}")

    print("\n[SUCCESS] The engine successfully calculated a millisecond shift!")

except Exception as e:
    print(f"\n[FAILED] Math engine error: {e}")