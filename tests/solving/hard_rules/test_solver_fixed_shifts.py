"""Tests for the hard rule add_fixed_shifts_rule: shifts placed by hand are kept."""
from pathlib import Path

import pytest

from scheduler.errors import NoScheduleFound
from scheduler.model import FixedShift, Post, Problem, Settings, Volunteer, all_blocks
from scheduler.reading.workbook import read_problem
from scheduler.solving.solver import solve


# The stretch and break rules also apply here, and block_of depends on the days, so the
# tests pass these limits and days explicitly instead of relying on the defaults in model.py.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

TEST_WORKBOOK = Path(__file__).parent.parent.parent / "data" / "test_input.xlsx"


def _problem(fixed_shifts: list[FixedShift], demand_blocks: range, needed: int = 1,
             names: tuple[str, ...] = ("Mock Mane", "Testy Hooves")) -> Problem:
    """A problem where Tickets needs `needed` people in the demand blocks, and every volunteer
    in `names` can do Tickets and is always available.

    Without an objective CP-SAT tends to pick the last volunteer, so each test fixes the
    first one(s): then only the rule can make the test pass.
    """
    demand = {}
    for block in demand_blocks:
        demand[("Tickets", block)] = needed

    volunteers = []
    for name in names:
        volunteers.append(Volunteer(name=name, skills={"Tickets": 1}, available_blocks=ALL_DAYS))

    return Problem(volunteers=volunteers,
                   posts=[Post(name="Tickets")],
                   demand=demand,
                   settings=RULES,
                   fixed_shifts=fixed_shifts)


def test_fixed_shift_goes_to_the_volunteer_it_names():
    """A fixed shift is worked by its volunteer, even when someone else could do it."""
    # Arrange
    # Tickets needs one person Friday 14:00-15:00 (blocks 32 to 35); Mock Mane is fixed there.
    fixed = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                       first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[fixed], demand_blocks=range(32, 36))

    expected = set()
    for block in range(32, 36):
        expected.add(("Mock Mane", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


def test_fixed_shift_covering_part_of_the_demand_leaves_the_rest_to_the_solver():
    """The fixed volunteer works the fixed blocks; the rest of the demand is still covered."""
    # Arrange
    # Tickets needs one person Friday 13:00-17:00 (blocks 28 to 43); Mock Mane is fixed
    # 14:00-16:00 (blocks 32 to 39), with an hour of demand before and after it. The shift
    # is longer than the minimum stretch, so the stretch rule can't fill in fixed blocks the
    # rule would have missed.
    fixed = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                       first_block=32, block_after_last=40)
    problem = _problem(fixed_shifts=[fixed], demand_blocks=range(28, 44))

    # Act
    schedule = solve(problem)

    # Assert
    for block in range(32, 40):
        assert schedule.people_at("Tickets", block) == {"Mock Mane"}
    # (* unpacks each range into the list: the blocks before and after the fixed shift.)
    for block in [*range(28, 32), *range(40, 44)]:
        assert len(schedule.people_at("Tickets", block)) == 1


def test_two_people_fixed_at_the_same_post_both_work_there():
    """When a post needs two people and two are fixed there, both work it."""
    # Arrange
    # Tickets needs two people Friday 14:00-15:00 (blocks 32 to 35). Mock Mane and Testy
    # Hooves are fixed there; Dummy Dash (last, so CP-SAT's own pick) could do it too.
    mock_mane = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                           first_block=32, block_after_last=36)
    testy_hooves = FixedShift(volunteer_name="Testy Hooves", post="Tickets",
                              first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[mock_mane, testy_hooves], demand_blocks=range(32, 36),
                       needed=2, names=("Mock Mane", "Testy Hooves", "Dummy Dash"))

    # Act
    schedule = solve(problem)

    # Assert
    for block in range(32, 36):
        assert schedule.people_at("Tickets", block) == {"Mock Mane", "Testy Hooves"}


def test_fixed_shift_shorter_than_the_minimum_stretch_is_extended():
    """The other hard rules still apply: a short fixed shift grows to the minimum stretch."""
    # Arrange
    # Tickets needs one person Friday 14:00-16:00 (blocks 32 to 39). Mock Mane is fixed for
    # only 14:00-14:30 (blocks 32 and 33), shorter than the minimum stretch (60 minutes).
    fixed = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                       first_block=32, block_after_last=34)
    problem = _problem(fixed_shifts=[fixed], demand_blocks=range(32, 40))

    # Act
    schedule = solve(problem)

    # Assert
    # Mock Mane works at least the minimum stretch: 14:00-15:00 (blocks 32 to 35).
    for block in range(32, 36):
        assert ("Mock Mane", "Tickets", block) in schedule.assignments


def test_fixed_shift_longer_than_the_maximum_stretch_gives_no_schedule():
    """A fixed shift that breaks a hard rule leaves no possible schedule."""
    # Arrange
    # Tickets needs one person Friday 14:00-18:00 (blocks 32 to 47). Mock Mane is fixed for
    # all 4 hours, longer than the maximum stretch (180 minutes). Without the fixed shift
    # Testy Hooves could take over after 3 hours.
    fixed = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                       first_block=32, block_after_last=48)
    problem = _problem(fixed_shifts=[fixed], demand_blocks=range(32, 48))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the solve runs.)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


def test_the_test_workbook_keeps_its_fixed_shifts():
    """Solving the test workbook keeps both its fixed shifts."""
    # Arrange
    # The Fixed tab of the test workbook: Mock Mane, Tickets, Friday 14:00-15:00 (blocks 32
    # to 35), and Placeholder Pip, Infobooth, Saturday 10:00-11:00 (blocks 112 to 115).
    # Without the fixed shift the solver would put Testy Hooves (skill score 3) there.
    problem = read_problem(TEST_WORKBOOK)

    # Act
    schedule = solve(problem)

    # Assert
    for block in range(32, 36):
        assert ("Mock Mane", "Tickets", block) in schedule.assignments
    for block in range(112, 116):
        assert ("Placeholder Pip", "Infobooth", block) in schedule.assignments
