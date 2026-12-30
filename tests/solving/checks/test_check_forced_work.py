"""Tests of the pre-checks for forced work.

Forced work: when a post needs exactly as many people at a block as there are qualified
and available volunteers, all of them must work there then. If that forced work breaks a
rule, there is no schedule, and the pre-check says who, when and why.
"""
from dataclasses import replace

import pytest

from scheduler.errors import ForcedWorkBreaksARule
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving.checks import check_problem, forced_work


# Maximum work stretch 180 minutes = 12 blocks, minimum break 30 minutes = 2 blocks.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 min_break_lunch_minutes=30, days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)
SATURDAY = set(range(96, 192))

# Friday lunch 12:00-13:00: blocks 24-27 (block 0 = Friday 06:00).
FRIDAY_LUNCH = ("Friday lunch", 24, 28)


def _volunteer(name: str, posts: list[str], available_blocks: set[int] | None = None
               ) -> Volunteer:
    """A volunteer qualified (score 1) for the given posts, available all weekend unless
    other blocks are given."""
    skills = {}
    for post in posts:
        skills[post] = 1

    if available_blocks is None:
        available_blocks = ALL_DAYS

    return Volunteer(name=name, skills=skills, available_blocks=available_blocks)


def _problem(volunteers: list[Volunteer], demand: dict[tuple[str, int], int],
             settings: Settings = RULES) -> Problem:
    """A problem with every post that appears in the demand."""
    posts = []
    for post, _ in demand:
        if Post(post) not in posts:
            posts.append(Post(post))

    return Problem(volunteers=volunteers, posts=posts, demand=demand, settings=settings)


def _driving(blocks: list[int], needed: int = 1) -> dict[tuple[str, int], int]:
    """Demand at Driving: the given number of people in each of the blocks."""
    demand = {}
    for block in blocks:
        demand[("Driving", block)] = needed

    return demand


# --- Forced work ---

def test_post_needing_as_many_people_as_are_qualified_and_available_forces_them():
    """A post that needs as many people as are qualified and available forces all of them."""
    # Arrange
    # Mock Mane is the only driver; Driving needs 1 on Friday 06:00-07:00.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(0, 4))))

    # Act
    result = forced_work(problem)

    # Assert
    expected = {"Mock Mane": set()}
    for block in range(0, 4):
        expected["Mock Mane"].add(("Driving", block))
    assert result == expected


def test_more_qualified_people_than_needed_forces_nobody():
    """With more qualified people than the post needs, nobody is forced."""
    # Arrange
    # Two drivers, Driving needs 1: either of them can do it.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"]),
                                   _volunteer("Testy Hooves", ["Driving"])],
                       demand=_driving(list(range(0, 4))))

    # Act
    result = forced_work(problem)

    # Assert
    assert result == {}


def test_qualified_but_unavailable_volunteers_do_not_count():
    """Someone qualified but not available doesn't count, so the others are forced."""
    # Arrange
    # Testy Hooves can drive but is only there on Saturday; Driving needs 1 on Friday.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"]),
                                   _volunteer("Testy Hooves", ["Driving"], SATURDAY)],
                       demand=_driving(list(range(0, 4))))

    # Act
    result = forced_work(problem)

    # Assert
    expected = {"Mock Mane": set()}
    for block in range(0, 4):
        expected["Mock Mane"].add(("Driving", block))
    assert result == expected


def test_post_needing_two_with_two_qualified_forces_both():
    """A post that needs 2 with exactly 2 qualified and available forces both."""
    # Arrange
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"]),
                                   _volunteer("Testy Hooves", ["Driving"])],
                       demand=_driving(list(range(0, 4)), needed=2))

    # Act
    result = forced_work(problem)

    # Assert
    expected = {"Mock Mane": set(), "Testy Hooves": set()}
    for name in ["Mock Mane", "Testy Hooves"]:
        for block in range(0, 4):
            expected[name].add(("Driving", block))
    assert result == expected


# --- Too long ---

def test_forced_work_longer_than_the_maximum_stretch_raises():
    """Forced work longer than the maximum work stretch can't be met."""
    # Arrange
    # Mock Mane is the only driver: Driving Friday 06:00-09:15 is 13 blocks, the maximum 12.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(0, 13))))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule):
        check_problem(problem)


def test_forced_work_as_long_as_the_maximum_stretch_is_fine():
    """Forced work exactly as long as the maximum work stretch is fine (the edge)."""
    # Arrange
    # Driving Friday 06:00-09:00: 12 blocks, exactly the maximum.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(0, 12))))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_forced_pieces_with_a_gap_shorter_than_the_minimum_break_count_as_one_stretch():
    """A gap shorter than the minimum break must be worked through, so it joins the pieces."""
    # Arrange
    # Driving 06:00-07:30 and 07:45-09:15 (6 blocks each), 15 minutes off in between: a
    # break that short isn't allowed, so it is one stretch of 13 blocks.
    blocks = [*range(0, 6), *range(7, 13)]     # * unpacks each range into the list
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(blocks))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule):
        check_problem(problem)


def test_a_gap_of_at_least_the_minimum_break_splits_forced_work():
    """A gap of at least the minimum break splits forced work into two stretches."""
    # Arrange
    # Driving 06:00-07:30 and 08:00-09:30 (6 blocks each), 30 minutes off in between.
    blocks = [*range(0, 6), *range(8, 14)]     # * unpacks each range into the list
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(blocks))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_forced_work_at_two_posts_after_each_other_counts_as_one_stretch():
    """Forced work at two posts right after each other is one work stretch."""
    # Arrange
    # Mock Mane is the only one for both posts: Driving 06:00-07:45 (7 blocks), then Tech
    # 07:45-09:15 (6 blocks), 13 blocks in a row.
    demand = _driving(list(range(0, 7)))
    for block in range(7, 13):
        demand[("Tech", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving", "Tech"])],
                       demand=demand)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule):
        check_problem(problem)


def test_long_opening_that_is_not_forced_is_fine():
    """A long opening with enough qualified people to take turns is fine."""
    # Arrange
    # Driving Friday 06:00-10:00 (16 blocks), two drivers who can take turns.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"]),
                                   _volunteer("Testy Hooves", ["Driving"])],
                       demand=_driving(list(range(0, 16))))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_forced_work_too_long_message_names_the_volunteer_the_times_the_post_and_the_maximum():
    """The message names the volunteer, the times, the post and the maximum stretch."""
    # Arrange
    # As the first test. Planned message: "Mock Mane must work Friday 06:00-09:15 (Driving),
    # longer than the maximum work stretch of 3 hours."
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(0, 13))))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule,
                       match="Mock Mane.*Friday 06:00-09:15.*Driving.*3 hours"):
        check_problem(problem)


# --- Meal window ---
# Friday lunch 12:00-13:00 (blocks 24-27) with a lunch break of 30 minutes (2 blocks). The
# window is exactly twice the break, so the meal check itself finds nothing.

def test_forced_work_through_a_whole_meal_window_raises():
    """Forced work through a whole meal window leaves no room for the meal break."""
    # Arrange
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(24, 28))),
                       settings=replace(RULES, meal_windows=(FRIDAY_LUNCH,)))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule):
        check_problem(problem)


def test_forced_work_that_leaves_exactly_the_break_free_is_fine():
    """Forced work that leaves exactly the break length free in the window is fine."""
    # Arrange
    # Driving 12:00-12:30, so 12:30-13:00 is free for the break.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(24, 26))),
                       settings=replace(RULES, meal_windows=(FRIDAY_LUNCH,)))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_scattered_forced_blocks_without_a_long_enough_free_run_raise():
    """Forced blocks spread over the window that leave no free run of the break length raise."""
    # Arrange
    # Driving at 12:15 and 12:45: free are 12:00 and 12:30, never 30 minutes in a row.
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving([25, 27]),
                       settings=replace(RULES, meal_windows=(FRIDAY_LUNCH,)))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule):
        check_problem(problem)


def test_forced_work_just_outside_the_meal_window_does_not_count():
    """Forced work right before and after the window leaves the whole window free."""
    # Arrange
    # Driving 11:00-12:00 and 13:00-14:00; the whole lunch window is free.
    blocks = [*range(20, 24), *range(28, 32)]     # * unpacks each range into the list
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(blocks),
                       settings=replace(RULES, meal_windows=(FRIDAY_LUNCH,)))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_break_of_zero_with_forced_work_through_the_window_is_fine():
    """A meal break of 0 is fine, even with forced work through the whole window."""
    # Arrange
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(24, 28))),
                       settings=replace(RULES, min_break_lunch_minutes=0,
                                        meal_windows=(FRIDAY_LUNCH,)))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_no_meal_break_message_names_the_volunteer_the_window_the_post_and_the_break():
    """The message names the volunteer, the meal window, the post and the break length."""
    # Arrange
    # As the first meal test. Planned message: "Mock Mane must work Driving during 'Friday
    # lunch' and has no room for a break of 30 minutes."
    problem = _problem(volunteers=[_volunteer("Mock Mane", ["Driving"])],
                       demand=_driving(list(range(24, 28))),
                       settings=replace(RULES, meal_windows=(FRIDAY_LUNCH,)))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ForcedWorkBreaksARule, match="Mock Mane.*Driving.*Friday lunch.*30 minutes"):
        check_problem(problem)


# --- Fixed shifts count as forced work ---

def test_forced_work_includes_the_blocks_of_a_fixed_shift():
    """The blocks of a fixed shift are forced, even when someone else could do the post."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_longer_than_the_maximum_stretch_raises():
    """A fixed shift longer than the maximum work stretch raises, naming the times."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_and_forced_work_with_a_short_gap_count_as_one_stretch():
    """A fixed shift and other forced work close together make one stretch, too long here."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shift_through_a_whole_meal_window_raises():
    """A fixed shift through a whole meal window leaves no room for the meal break."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Forced at two posts at once ---

def test_overlapping_fixed_shifts_at_two_posts_raise_naming_both_posts():
    """One volunteer fixed at two posts at the same time raises, naming both posts."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_fixed_shifts_at_two_posts_after_each_other_are_fine():
    """A fixed shift that starts when the other one ends is no clash."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_at_two_posts_in_the_same_block_raises():
    """The only qualified person for two posts in the same block can't do both."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Forced hours above the hour limit ---

def test_forced_work_above_the_limit_per_day_raises():
    """Forced work on one day above the volunteer's limit per day raises."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_above_the_total_limit_raises():
    """Forced work above the total limit raises, even when every day is under its limit."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_forced_work_of_exactly_the_limit_is_fine():
    """Forced work of exactly the volunteer's limit is fine."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_night_work_counts_for_its_convention_day():
    """Work after midnight counts for the convention day it belongs to."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# --- Several forced work problems ---

def test_two_posts_at_once_and_too_long_give_two_lines_two_posts_first():
    """Different forced work problems share one message, the clash at two posts first."""
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
