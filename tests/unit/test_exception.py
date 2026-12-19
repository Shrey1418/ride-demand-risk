import sys

import pytest

from ride_risk.exception import RideRiskException


def test_exception_has_file_and_message():
    with pytest.raises(RideRiskException) as info:
        try:
            1 / 0
        except Exception as e:
            raise RideRiskException(e, sys)
    assert "division by zero" in str(info.value)
    assert "test_exception.py" in str(info.value)
