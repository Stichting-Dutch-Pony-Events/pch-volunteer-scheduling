import openpyxl
import pytest

from scheduler.model import Post, Problem, Schedule, Settings
from scheduler.writing.sheet_assignments import create_assignments_sheet


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def test_the_header_row_is_nickname_post_day_time():
    """Row 1 holds the headers Nickname, Post, Day and Time, in that order."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_there_is_one_row_per_assignment():
    """Below the header there is exactly one row for every assignment in the schedule."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_a_row_holds_the_nickname_post_day_and_time_of_the_block():
    """An assignment becomes a row with the nickname, the post, the day and the time."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_a_night_block_is_under_its_convention_day():
    """A block at Saturday 01:00 (on the calendar early Sunday) is written as Saturday."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_without_assignments_there_is_only_the_header_row():
    """An empty schedule gives a tab with just the header row."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_the_sheet_is_hidden():
    """The Assignments tab is hidden: it is for the program, not for people."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
