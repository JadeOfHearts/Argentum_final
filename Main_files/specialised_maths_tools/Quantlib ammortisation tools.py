import QuantLib as ql
import pandas as pd

start_date = ql.Date(1, ql.January, 2024)
end_date = ql.Date(1, ql.January, 2025)

# The payment frequency (Tenor). E.g., 1 payment every month.
tenor = ql.Period(1, ql.Months)

calendar_with_holiday = ql.SouthAfrica()
calendar = ql.NullCalendar

# 'Following' means if a payment lands on a weekend/holiday, push it to the next valid business day.
business_convention_following = ql.Following
business_convention_assume_no_holiday = ql.Unadjusted
business_convention_preceding = ql.Preceding


schedule = ql.Schedule(
    start_date,
    end_date,
    tenor,
    calendar,
    business_convention_assume_no_holiday,
    business_convention_assume_no_holiday,
    ql.DateGeneration.Forward, # Generate dates from start to end
    True # All payments are made at the end of the period
)

# Assumes every month has 30 days and a year has 360 days.
day_counter = ql.Thirty360(ql.Thirty360.BondBasis)

# rate (know as coupon in the old days)
coupons = [0.105]

#principal balance at the start of the period
notionals = [30000.0, 20000.0, 10000.0]

# Settlement days dictate how long after the start date the money actually moves.
# We don't need to worry about this... yet.
settlement_days = 0

loan = ql.AmortizingFixedRateBond(
    settlement_days,
    notionals,
    schedule,
    coupons,
    day_counter
)

""" Extracting the numbers from the schedule"""

loan_amount = 10000.0
annual_rate = 0.12
months = 6

monthly_rate = annual_rate / 12
pmt = loan_amount * (monthly_rate * (1 + monthly_rate) ** months) / ((1 + monthly_rate) ** months - 1)

notionals_exp = []
temp_balance = loan_amount
for _ in range(months):
    notionals_exp.append(temp_balance)
    interest_comp = temp_balance * monthly_rate
    capital_comp = pmt - interest_comp
    temp_balance -= capital_comp

# 2. THE QUANTLIB TOOLS

start_date = ql.Date(1, ql.January, 2024)
# 6 months from start
end_date = start_date + ql.Period(months, ql.Months)

tenor = ql.Period(1, ql.Months)
calendar = ql.NullCalendar()
convention = ql.Unadjusted

schedule = ql.Schedule(
    start_date,
    end_date,
    tenor,
    calendar,
    convention,
    convention,
    ql.DateGeneration.Forward,
    False
)

day_counter = ql.Thirty360(ql.Thirty360.BondBasis)
coupons = [annual_rate]  # The bond expects a list of rates
settlement_days = 0

# 3. CREATING THE LOAN (BOND)

loan = ql.AmortizingFixedRateBond(
    settlement_days,
    notionals_exp,
    schedule,
    coupons,
    day_counter
)

# 4. DATA EXTRACTION

# QuantLib returns a flat list of cash flows. On a payment date, we get an interest object + a capital object.
data_by_date = {}

for cf in loan.cashflows():
    date_str = cf.date().ISO() # ISO = International Organization for Standardization (YYYY-MM-DD)

    if date_str not in data_by_date:
        data_by_date[date_str] = {
            "Date": date_str,
            "Starting Balance": 0.0,
            "Interest Paid": 0.0,
            "Capital Paid": 0.0
        }

    # Extract data if it's an Interest Payment

    if isinstance(cf, ql.FixedRateCoupon):
        data_by_date[date_str]["Starting Balance"] = cf.nominal()
        data_by_date[date_str]["Interest Paid"] = cf.amount()

    # Extract data if it's a Capital Repayment
    elif isinstance(cf, ql.AmortizingPayment):
        data_by_date[date_str]["Capital Paid"] = cf.amount()

# 5. BUILDING THE TABLE

df = pd.DataFrame(list(data_by_date.values()))

# Columns QuantLib doesn't explicitly return
df["Total Payment"] = df["Interest Paid"] + df["Capital Paid"]
df["Ending Balance"] = df["Starting Balance"] - df["Capital Paid"]

# Reorder the columns so it looks like a standard amortisation table
df = df[["Date", "Starting Balance", "Total Payment", "Interest Paid", "Capital Paid", "Ending Balance"]]

print(df.round(2).to_string(index=False))