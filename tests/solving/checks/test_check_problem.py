from dataclasses import replace

import pytest

from scheduler.errors import (FixedShiftImpossible, ForcedWorkBreaksARule, MealBreakDoesNotFit,
                              NoScheduleFound, NotEnoughHours, NotEnoughQualified,
                              NotEnoughVolunteers)
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving import checks
from scheduler.solving.checks import check_problem
from scheduler.solving.solver import solve


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)


def test_message_stops_after_the_maximum_number_of_lines_and_counts_the_rest(monkeypatch):
    """With more shortages than the maximum, the first ones are listed and the rest counted."""
    # Arrange
    monkeypatch.setattr(checks, "MAX_LINES", 10)

    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS)]

    # 12 separate shortages: Tickets needs 2 every other quarter-hour, 06:00 to 11:30.
    demand = {}
    for block in range(0, 24, 2):
        demand[("Tickets", block)] = 2

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    with pytest.raises(NotEnoughQualified) as caught:
        check_problem(problem)
    message = str(caught.value)

    # Assert
    assert "and 2 more" in message
    assert "11:00-11:15" not in message  # the 11th shortage is only counted


@pytest.mark.parametrize("error", [NotEnoughQualified, NotEnoughVolunteers, NotEnoughHours,
                                   MealBreakDoesNotFit, ForcedWorkBreaksARule,
                                   FixedShiftImpossible])
def test_every_check_error_is_a_kind_of_no_schedule_found(error):
    """Code that catches NoScheduleFound also catches the errors from the checks."""
    # Arrange
    # Nothing to set up: the error class comes from parametrize

    # Act
    result = issubclass(error, NoScheduleFound)

    # Assert
    assert result


def test_solve_runs_the_checks_and_raises_not_enough_qualified():
    """solve() runs the checks first, so a shortage gives NotEnoughQualified."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand={("Tickets", 0): 2},
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified):
        solve(problem)


def test_a_conflict_between_rules_still_raises_plain_no_schedule_found():
    """When no check finds a cause, solve() raises NoScheduleFound itself, not a child."""
    # Arrange
    # A minimum stretch conflict no pre-check can see: Tickets needs 1 for 4 hours, two
    # people can do it (so nobody is forced), but with a minimum stretch of 150 minutes and
    # a maximum of 180 every way to split the 4 hours leaves a piece that is too short.
    # (Mock Mane alone for 4 hours was used before; the forced work check now catches that.)
    demand = {}
    for block in range(0, 16):
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS),
                                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post(name="Tickets")],
                      demand=demand,
                      settings=replace(RULES, min_stretch_minutes=150))

    # Act
    with pytest.raises(NoScheduleFound) as caught:
        solve(problem)

    # Assert
    assert type(caught.value) is NoScheduleFound
