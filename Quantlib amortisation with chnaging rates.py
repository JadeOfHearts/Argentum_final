import QuantLib as ql


current_index_rate = 0.08

start_date = ql.Date(1, ql.January, 2024)
end_date = ql.Date(1, ql.January, 2025)

day_counter = ql.Thirty360(ql.Thirty360.BondBasis)

notionals = [30000.0, 20000.0, 10000.0]

flat_curve = ql.FlatForward(start_date, current_index_rate, day_counter, ql.Compounded, ql.Monthly)
curve_handle = ql.YieldTermStructureHandle(flat_curve)

# Build the Index and attach the curve to it
unkown_bank_index = ql.IborIndex(
    "Bank x",              # Name of your custom index
    ql.Period(1, ql.Months),     # How often the rate updates
    0,                           # Settlement days
    ql.ZARCurrency(),            # Currency
    ql.NullCalendar(),           # Ignore holidays
    ql.Unadjusted,               # Business day convention
    True,                        # End of Month rule
    day_counter,                 # How your bank counts days
    curve_handle                 # Fictional rate curve
)

# 3. Define the Bank's Spread (e.g., 2% over the index)
spreads = [0.02] # -+ allowed spread

tenor = ql.Period(1, ql.Months)

calendar = ql.NullCalendar()

schedule = ql.Schedule(
    start_date,
    end_date,
    tenor,
    calendar,
    ql.Unadjusted,
    ql.Unadjusted,
    ql.DateGeneration.Forward, # Generate dates from start to end
    True # All payments are made at the end of the period
)

# New Bond Constructor
floating_loan = ql.AmortizingFloatingRateBond(
    0,
    notionals,
    schedule,
    unkown_bank_index,
    day_counter,
    spreads=spreads # Pass the spreads here!
)