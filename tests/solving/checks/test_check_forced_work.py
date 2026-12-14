"""Tests of the pre-checks for forced work.

Forced work: when a post needs exactly as many people at a block as there are qualified
and available volunteers, all of them must work there then. If that forced work breaks a
rule, there is no schedule, and the pre-check says who, when and why.
"""
import pytest


# --- Forced work ---

def test_post_needing_as_many_people_as_are_qualified_and_available_forces_them():
    """A post that needs as many people as are qualified and available forces all of them."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_more_qualified_people_than_needed_forces_nobody():
    """With more qualified people than the post needs, nobody is forced."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_qualified_but_unavailable_volunteers_do_not_count():
    """Someone qualified but not available doesn't count, so the others are forced."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_post_needing_two_with_two_qualified_forces_both():
    """A post that needs 2 with exactly 2 qualified and available forces both."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Too long ---

def test_forced_work_longer_than_the_maximum_stretch_raises():
    """Forced work longer than the maximum work stretch can't be met."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_as_long_as_the_maximum_stretch_is_fine():
    """Forced work exactly as long as the maximum work stretch is fine (the edge)."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_pieces_with_a_gap_shorter_than_the_minimum_break_count_as_one_stretch():
    """A gap shorter than the minimum break must be worked through, so it joins the pieces."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_a_gap_of_at_least_the_minimum_break_splits_forced_work():
    """A gap of at least the minimum break splits forced work into two stretches."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_at_two_posts_after_each_other_counts_as_one_stretch():
    """Forced work at two posts right after each other is one work stretch."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_long_opening_that_is_not_forced_is_fine():
    """A long opening with enough qualified people to take turns is fine."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_too_long_message_names_the_volunteer_the_times_the_post_and_the_maximum():
    """The message names the volunteer, the times, the post and the maximum stretch."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Meal window ---

def test_forced_work_through_a_whole_meal_window_raises():
    """Forced work through a whole meal window leaves no room for the meal break."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_that_leaves_exactly_the_break_free_is_fine():
    """Forced work that leaves exactly the break length free in the window is fine."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_scattered_forced_blocks_without_a_long_enough_free_run_raise():
    """Forced blocks spread over the window that leave no free run of the break length raise."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_just_outside_the_meal_window_does_not_count():
    """Forced work right before and after the window leaves the whole window free."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_break_of_zero_with_forced_work_through_the_window_is_fine():
    """A meal break of 0 is fine, even with forced work through the whole window."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_no_meal_break_message_names_the_volunteer_the_window_the_post_and_the_break():
    """The message names the volunteer, the meal window, the post and the break length."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
