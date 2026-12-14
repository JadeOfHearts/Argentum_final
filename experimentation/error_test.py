import pytest
import numpy as np
import QuantLib as ql
from QuantLib_tools import ExtremePeriodFactory

# (Assuming ExtremePeriodFactory is imported here)

# 1. Define our test arrays (converted to lists for the framework)
DANGER_ZONES = [0.0, -1.0, np.inf, -np.inf, np.nan]
STANDARD_FREQS = np.linspace(0.1, 365, 5000).tolist()
HIGH_FREQS = np.logspace(3, 10, 1000).tolist()

class TestExtremePeriodFactory:

    # 2. Parameterize the "Good" Data
    # Pytest will automatically run this function 10 times, once for each value
    @pytest.mark.parametrize("target_freq", STANDARD_FREQS + HIGH_FREQS)
    def test_valid_frequencies(self, target_freq):

        # We simply build the period. If it crashes, pytest catches it.
        result = ExtremePeriodFactory.build(target_freq)

        # We 'assert' (demand) that the result is a QuantLib Period
        assert isinstance(result, ql.Period)


    # 3. Parameterize the "Bad" Data (Testing our Guard Clauses)
    @pytest.mark.parametrize("bad_freq", DANGER_ZONES)
    def test_invalid_frequencies_raise_errors(self, bad_freq):

        # We tell pytest: "I EXPECT this specific code to crash with a ValueError."
        # If it doesn't crash, the test actually fails!
        with pytest.raises(ValueError):
            ExtremePeriodFactory.build(bad_freq)