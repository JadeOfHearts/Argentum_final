"""
COMPREHENSIVE EXAMPLES FOR LOAN CLASS
======================================

This file demonstrates real-world usage scenarios for the universal Loan solver.
"""

from Main_files.engine import Loan


def example_1_find_payment():
    """Example 1: Find the required periodic payment amount."""
    print("\n" + "="*70)
    print("EXAMPLE 1: Calculate Required Monthly Payment")
    print("="*70)
    print("\nScenario:")
    print("  - Loan Amount: $100,000")
    print("  - Monthly Interest Rate: 0.5% (6% annual)")
    print("  - Number of Periods: 12 months")
    print("  - Find: Monthly payment amount")

    loan = Loan()
    result = loan.solve(
        payment_amount=None,        # FIND THIS
        loan_amount=100000,
        interest=500,               # Monthly interest (first month)
        interest_sum=6000,
        capital=7833.33,            # P - I (what's left for principal)
        capital_sum=94000,
        balance_beginning=100000,
        balance_end=92166.67,
        periodic_rate=0.005,
        period_count=12
    )

    print(f"\nResult:")
    print(f"  Required Monthly Payment: ${result['payment_amount']:.2f}")
    print(f"  Total Interest Cost: ${result['interest_sum']:.2f}")
    print(f"  Total Principal: ${result['loan_amount']:.2f}")
    print(f"  Final Balance: ${result['balance_end']:.2f}")


def example_2_find_remaining_balance():
    """Example 2: Find the remaining balance after a payment."""
    print("\n" + "="*70)
    print("EXAMPLE 2: Calculate Remaining Loan Balance")
    print("="*70)
    print("\nScenario:")
    print("  - Monthly Payment: $10,000")
    print("  - Interest Charged: $500")
    print("  - Principal Reduced: $9,500")
    print("  - Opening Balance: $100,000")
    print("  - Find: Closing balance after this payment")

    loan = Loan()
    result = loan.solve(
        payment_amount=10000,
        loan_amount=100000,
        interest=500,
        interest_sum=6000,
        capital=9500,
        capital_sum=94000,
        balance_beginning=100000,
        balance_end=None,           # FIND THIS
        periodic_rate=0.005,
        period_count=12
    )

    print(f"\nResult:")
    print(f"  Opening Balance: ${result['balance_beginning']:.2f}")
    print(f"  Monthly Payment: ${result['payment_amount']:.2f}")
    print(f"  Interest Portion: ${result['interest']:.2f}")
    print(f"  Principal Portion: ${result['capital']:.2f}")
    print(f"  Closing Balance: ${result['balance_end']:.2f}")


def example_3_find_capital():
    """Example 3: Find the principal portion of a payment."""
    print("\n" + "="*70)
    print("EXAMPLE 3: Calculate Principal Portion of Payment")
    print("="*70)
    print("\nScenario:")
    print("  - Loan Amount: $50,000")
    print("  - Monthly Payment: $5,000")
    print("  - Interest Charged: $200")
    print("  - Find: Principal reduction amount")

    loan = Loan()
    result = loan.solve(
        payment_amount=5000,
        loan_amount=50000,
        interest=200,
        interest_sum=3000,
        capital=None,               # FIND THIS
        capital_sum=48000,
        balance_beginning=50000,
        balance_end=None,           # Will also be derived
        periodic_rate=0.004,
        period_count=10
    )

    print(f"\nResult:")
    print(f"  Monthly Payment: ${result['payment_amount']:.2f}")
    print(f"  Interest Portion: ${result['interest']:.2f}")
    print(f"  Principal Portion: ${result['capital']:.2f}")
    print(f"  Percentage to Interest: {(result['interest']/result['payment_amount']*100) if result['payment_amount'] else 0:.1f}%")
    print(f"  Percentage to Principal: {(result['capital']/result['payment_amount']*100) if result['payment_amount'] else 0:.1f}%")


def example_4_find_closing_balance():
    """Example 4: Calculate closing balance using B_end = B_beg - C."""
    print("\n" + "="*70)
    print("EXAMPLE 4: Find Closing Balance from Opening Balance and Capital")
    print("="*70)
    print("\nScenario:")
    print("  - Opening Balance: $100,000")
    print("  - Principal Reduction: $5,000")
    print("  - Find: Closing balance")

    loan = Loan()
    result = loan.solve(
        payment_amount=5000,
        loan_amount=100000,
        interest=500,
        interest_sum=3000,
        capital=5000,
        capital_sum=50000,
        balance_beginning=100000,
        balance_end=None,           # FIND THIS
        periodic_rate=0.005,
        period_count=10
    )

    print(f"\nResult:")
    print(f"  Opening Balance: ${result['balance_beginning']:.2f}")
    print(f"  Principal Reduced: ${result['capital']:.2f}")
    print(f"  Closing Balance: ${result['balance_end']:.2f}")
    print(f"  Percentage Remaining: {(result['balance_end']/result['balance_beginning']*100):.1f}%")


def example_5_find_interest_rate():
    """Example 5: Calculate interest rate from period interest and balance."""
    print("\n" + "="*70)
    print("EXAMPLE 5: Determine Interest Rate (r = I / B_beg)")
    print("="*70)
    print("\nScenario:")
    print("  - Opening Balance: $50,000")
    print("  - Interest Charged: $250")
    print("  - Find: Interest rate per period")

    loan = Loan()
    result = loan.solve(
        payment_amount=5000,
        loan_amount=50000,
        interest=250,
        interest_sum=3000,
        capital=4750,
        capital_sum=48000,
        balance_beginning=50000,
        balance_end=None,
        periodic_rate=None,         # FIND THIS
        period_count=10
    )

    print(f"\nResult:")
    print(f"  Period Interest: ${result['interest']:.2f}")
    print(f"  Opening Balance: ${result['balance_beginning']:.2f}")
    print(f"  Interest Rate (Monthly): {result['periodic_rate']*100:.4f}%")
    print(f"  Interest Rate (Annual): {result['periodic_rate']*12*100:.2f}%")


def example_6_find_interest_sum():
    """Example 6: Calculate cumulative interest using B = I_total + C_total."""
    print("\n" + "="*70)
    print("EXAMPLE 6: Find Cumulative Interest (B = I_total + C_total)")
    print("="*70)
    print("\nScenario:")
    print("  - Total Loan: $100,000")
    print("  - Cumulative Principal Paid: $50,000")
    print("  - Find: Cumulative interest paid")

    loan = Loan()
    result = loan.solve(
        payment_amount=2500,
        loan_amount=100000,
        interest=500,
        interest_sum=None,          # FIND THIS
        capital=2000,
        capital_sum=50000,
        balance_beginning=100000,
        balance_end=50000,
        periodic_rate=0.005,
        period_count=20
    )

    print(f"\nResult:")
    print(f"  Total Loan Amount: ${result['loan_amount']:.2f}")
    print(f"  Total Principal Paid: ${result['capital_sum']:.2f}")
    print(f"  Total Interest Paid: ${result['interest_sum']:.2f}")
    print(f"  Total Payments Made: ${(result['capital_sum'] + result['interest_sum']):.2f}")
    print(f"  Interest as % of Principal: {(result['interest_sum']/result['capital_sum']*100):.1f}%")


def example_7_find_period_count():
    """Example 7: Calculate number of periods using P*n = I_total + C_total."""
    print("\n" + "="*70)
    print("EXAMPLE 7: Calculate Loan Maturity (P*n = I_total + C_total)")
    print("="*70)
    print("\nScenario:")
    print("  - Loan Amount: $50,000")
    print("  - Monthly Payment: $500")
    print("  - Cumulative Interest: $10,000")
    print("  - Cumulative Principal: $50,000")
    print("  - Find: Total number of months")

    loan = Loan()
    result = loan.solve(
        payment_amount=500,
        loan_amount=50000,
        interest=250,
        interest_sum=10000,
        capital=250,
        capital_sum=50000,
        balance_beginning=50000,
        balance_end=None,
        periodic_rate=0.005,
        period_count=None           # FIND THIS
    )

    years = result['period_count'] / 12
    total_paid = result['payment_amount'] * result['period_count']

    print(f"\nResult:")
    print(f"  Loan Maturity: {result['period_count']} months ({years:.1f} years)")
    print(f"  Monthly Payment: ${result['payment_amount']:.2f}")
    print(f"  Total Amount Paid: ${total_paid:.2f}")
    print(f"  Total Interest Cost: ${result['interest_sum']:.2f}")
    print(f"  Total Principal: ${result['capital_sum']:.2f}")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("LOAN CLASS EXAMPLES - UNIVERSAL LOAN SOLVER")
    print("="*70)

    example_1_find_payment()
    example_2_find_remaining_balance()
    example_3_find_capital()
    example_4_find_closing_balance()
    example_5_find_interest_rate()
    example_6_find_interest_sum()
    example_7_find_period_count()

    print("\n" + "="*70)
    print("All examples completed successfully!")
    print("="*70 + "\n")








