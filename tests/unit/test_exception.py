import sys

import pytest

from ride_risk.exception import RideRiskException


def test_exception_has_file_and_message():
    with pytest.raises(RideRiskException) as info:
        try:
            _ = 1 / 0
        except ZeroDivisionError as e:
            raise RideRiskException(e, sys) from e
    assert "division by zero" in str(info.value)
    assert "test_exception.py" in str(info.value)
