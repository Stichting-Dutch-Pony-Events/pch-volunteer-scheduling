"""Tests for the hard rule add_fixed_shifts_rule: shifts placed by hand are kept."""
import pytest

from scheduler.model import Settings


# The stretch and break rules also apply here, and block_of depends on the days, so the
# tests pass these limits and days explicitly instead of relying on the defaults in model.py.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def test_fixed_shift_goes_to_the_volunteer_it_names():
    """A fixed shift is worked by its volunteer, even when someone else could do it."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_covering_part_of_the_demand_leaves_the_rest_to_the_solver():
    """The fixed volunteer works the fixed blocks; the rest of the demand is still covered."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_two_people_fixed_at_the_same_post_both_work_there():
    """When a post needs two people and two are fixed there, both work it."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_shorter_than_the_minimum_stretch_is_extended():
    """The other hard rules still apply: a short fixed shift grows to the minimum stretch."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_longer_than_the_maximum_stretch_gives_no_schedule():
    """A fixed shift that breaks a hard rule leaves no possible schedule."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_the_test_workbook_keeps_its_fixed_shift():
    """Solving the test workbook puts Mock Mane at Tickets on Friday 14:00-15:00."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
