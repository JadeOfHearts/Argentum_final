print("Testing Calculator:")
res = engine.evaluate('5000 * (1 + 5%)^10')
print(f"5000 * (1 + 5%)^10 = {res}")

# --- TEST PDF EXERCISES (Rate Conversions) ---
print("\nTesting Rate Conversion Logic (Exercise Cases):")

# Exercise 1: 9% pa effectively
# a) nominal daily (Expected: 8.6188%)
res = engine.convert_rate(Decimal("9"), "Effective", "Nominal", "Annual", "Daily")
print(f"1a) 9% Eff -> Nom Daily: {res['equivalent_rate']:.4f}% (Expected: 8.6188%)")

# b) effective weekly (Expected: 0.1659%)
res = engine.convert_rate(Decimal("9"), "Effective", "Effective", "Annual", "Weekly")
print(f"1b) 9% Eff -> Eff Weekly: {res['equivalent_rate']:.4f}% (Expected: 0.1659%)")

# c) simple quarterly (Expected: 2.2500%)
res = engine.convert_rate(Decimal("9"), "Effective", "Simple", "Annual", "Quarterly")
print(f"1c) 9% Eff -> Sim Quarterly: {res['equivalent_rate']:.4f}% (Expected: 2.2500%)")

# Exercise 2: 7% pa, compounded monthly
# a) nominal quarterly (Expected: 7.0409%)
res = engine.convert_rate(Decimal("7"), "Nominal", "Nominal", "Monthly", "Quarterly")
print(f"2a) 7% Nom Monthly -> Nom Quarterly: {res['equivalent_rate']:.4f}% (Expected: 7.0409%)")

# b) effective semi-annual (Expected: 3.5514%)
res = engine.convert_rate(Decimal("7"), "Nominal", "Effective", "Monthly", "Semi-annual")
print(f"2b) 7% Nom Monthly -> Eff Semi-annual: {res['equivalent_rate']:.4f}% (Expected: 3.5514%)")

# c) simple annual (Expected: 7.2290%)
res = engine.convert_rate(Decimal("7"), "Nominal", "Simple", "Monthly", "Annual")
print(f"2c) 7% Nom Monthly -> Sim Annual: {res['equivalent_rate']:.4f}% (Expected: 7.2290%)")

# d) effective monthly (Expected: 0.5833%)
res = engine.convert_rate(Decimal("7"), "Nominal", "Effective", "Monthly", "Monthly")
print(f"2d) 7% Nom Monthly -> Eff Monthly: {res['equivalent_rate']:.4f}% (Expected: 0.5833%)")

# Exercise 3: 0.05% simple daily
# a) effective annual (Expected: 18.2500%)
res = engine.convert_rate(Decimal("0.05"), "Simple", "Effective", "Daily", "Annual")
print(f"3a) 0.05% Sim Daily -> Eff Annual: {res['equivalent_rate']:.4f}% (Expected: 18.2500%)")

# b) nominal monthly (Expected: 16.8807%)
res = engine.convert_rate(Decimal("0.05"), "Simple", "Nominal", "Daily", "Monthly")
print(f"3b) 0.05% Sim Daily -> Nom Monthly: {res['equivalent_rate']:.4f}% (Expected: 16.8807%)")

# --- TEST GEOMETRIC MEAN (Multiple Segments) ---
print("\nTesting Geometric Mean (Page 14 Example):")
# Seg 1: 5% pa compounded monthly for 2 years
# Seg 2: 1.5% simple per quarter for 1 year (6% simple annual)
# Seg 3: 2.5% per quarter effective for 2 years
segments = [
    (Decimal("5"), "Nominal", "Monthly", Decimal("2")),
    (Decimal("1.5"), "Simple", "Quarterly", Decimal("1")),
    (Decimal("2.5"), "Effective", "Quarterly", Decimal("2"))
]
gm = engine.calculate_geometric_mean_rate(segments)
print(f"Mean Effective Annual: {gm:.4f}% (Expected: 7.3711%)")

# --- TEST ANNUITY ---
print("\nTesting Annuity PV (1000 for 10 periods at 5% periodic):")
pv = engine.annuity_present_value(Decimal("5"), 10, Decimal("1000"))
print(f"PV: {pv:.2f}")