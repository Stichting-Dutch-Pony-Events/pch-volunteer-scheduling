"""Tests of the plain helpers of the Full overview tab (no workbook needed)."""
import pytest

from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.writing.full_overview_sheet import (block_is_white, overview_days, shift_text,
                                                   split_at_day_boundaries)


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 32 = Friday 14:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def _problem(demand: dict[tuple[str, int], int],
             volunteers: list[Volunteer] | None = None) -> Problem:
    """A problem with this demand at Tickets and Infobooth, and these volunteers (or none)."""
    if volunteers is None:
        volunteers = []
    return Problem(volunteers=volunteers,
                   posts=[Post("Tickets"), Post("Infobooth")],
                   demand=demand,
                   settings=RULES)


# overview_days

def test_day_starts_at_the_whole_hour_before_its_first_demand():
    """A day whose demand starts on :15 gets columns from the whole hour before it."""
    # Idea: Tickets Friday 14:15-15:00 (blocks 33-35) -> Friday starts at block 32 (14:00).
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_day_ends_at_the_end_of_the_hour_of_its_last_demand():
    """A day whose demand ends on :15 gets columns up to the end of that hour."""
    # Idea: Tickets Friday 14:00-15:15 (blocks 32-36) -> the last block is 39 (15:45).
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_demand_on_whole_hours_keeps_exactly_its_blocks():
    """Demand from a whole hour to a whole hour gives exactly those blocks."""
    # Idea: Tickets Friday 14:00-16:00 (blocks 32-39) -> [("Friday", [32, ..., 39])].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_gaps_in_a_days_demand_keep_their_columns():
    """The blocks between two pieces of demand on one day are kept."""
    # Idea: Tickets Friday 10:00-11:00 and 14:00-15:00 -> blocks 16-39 without a gap.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_each_day_with_demand_gets_its_own_entry_in_day_order():
    """Every day with demand is an entry of its own, in day order; a day without is left out."""
    # Idea: demand Sunday 10:00-11:00 and Friday 14:00-15:00 (not Saturday) -> Friday first,
    # then Sunday.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_night_demand_belongs_to_its_convention_day():
    """Demand after midnight is part of the convention day before it."""
    # Idea: Tickets Saturday 23:00 to Saturday 01:00 (blocks 164-171) -> one Saturday entry.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_no_demand_gives_no_days():
    """Without any demand there are no days to show."""
    # Idea: overview_days(_problem({})) == [].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# shift_text

def test_shift_text_has_the_post_and_the_times_on_two_lines():
    """The text is the post, a newline, then the start and end time."""
    # Idea: shift_text("Tickets", 32, 40, RULES) == "Tickets\n14:00-16:00".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_until_the_end_of_the_convention_ends_at_06_00():
    """A shift that runs to the very end of the last day ends at 06:00."""
    # Idea: shift_text("Tickets", 284, 288, RULES) == "Tickets\n05:00-06:00".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# block_is_white

def test_free_block_is_white_when_available_and_the_convention_is_on():
    """Available and some post has demand at that block: white."""
    # Idea: Mock Mane available all weekend, Tickets demand at block 32 -> True.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_free_block_is_grey_when_not_available():
    """Not available at that block: grey, even with demand."""
    # Idea: Mock Mane available only on Saturday, demand Friday block 32 -> False.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_free_block_is_grey_without_demand():
    """No post has demand at that block: grey, even when available."""
    # Idea: Mock Mane available all weekend, demand only at block 32 -> block 33 is False.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_demand_at_a_post_the_volunteer_cannot_do_still_counts():
    """Demand at any post counts, also one the volunteer is not qualified for."""
    # Idea: Mock Mane only qualified for Tickets, demand only at Infobooth block 32 -> True.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# split_at_day_boundaries

def test_shift_within_one_day_is_one_piece():
    """A shift that does not cross 06:00 stays as it is."""
    # Idea: split_at_day_boundaries(32, 40) == [(32, 40)].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_across_the_day_boundary_becomes_two_pieces():
    """A shift across 06:00 is split there: one piece per convention day."""
    # Idea: Friday 05:00 to Saturday 07:00 (blocks 92-100) -> [(92, 96), (96, 100)].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
