import pytest

from scheduler.errors import FixedShiftImpossible
from scheduler.model import FixedShift, Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving.checks import check_problem
from scheduler.solving.solver import solve


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# Friday 14:00-15:00 = blocks 32 to 36 (not including 36); 14:30 = block 34.
TICKETS_FRIDAY_14_TO_15 = FixedShift(volunteer_name="Mock Mane", post="Tickets",
                                     first_block=32, block_after_last=36)


def _problem(fixed_shifts: list[FixedShift], needed: int = 1,
             demand_blocks: range = range(32, 36),
             mock_mane_available: set[int] = ALL_DAYS) -> Problem:
    """A problem that passes every other check: Tickets needs `needed` people in the demand
    blocks (default Friday 14:00-15:00). Mock Mane and Testy Hooves can both do Tickets, only
    Testy Hooves can do Infobooth (which has no demand). Testy Hooves is always available."""
    demand = {}
    for block in demand_blocks:
        demand[("Tickets", block)] = needed

    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=mock_mane_available),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    return Problem(volunteers=volunteers,
                   posts=[Post(name="Tickets"), Post(name="Infobooth")],
                   demand=demand,
                   settings=RULES,
                   fixed_shifts=fixed_shifts)


def test_fixed_shift_at_a_post_the_volunteer_is_not_qualified_for_raises():
    """A fixed shift at a post the volunteer has no skill score for can never be worked."""
    # Arrange
    # Mock Mane has no skill score for Infobooth; Infobooth needs someone then.
    fixed = FixedShift(volunteer_name="Mock Mane", post="Infobooth",
                       first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[fixed])
    for block in range(32, 36):
        problem.demand[("Infobooth", block)] = 1

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(FixedShiftImpossible):
        check_problem(problem)


def test_not_qualified_message_names_the_shift_and_the_reason():
    """The message names the volunteer, the post, the day and time, and says "not qualified"."""
    # Arrange
    fixed = FixedShift(volunteer_name="Mock Mane", post="Infobooth",
                       first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[fixed])
    for block in range(32, 36):
        problem.demand[("Infobooth", block)] = 1

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(FixedShiftImpossible,
                       match="Mock Mane.*Infobooth.*Friday 14:00-15:00.*not qualified"):
        check_problem(problem)


def test_fixed_shift_when_the_volunteer_is_not_available_names_the_time():
    """A fixed shift partly outside the volunteer's availability raises, naming that part."""
    # Arrange
    # Mock Mane is only available until Friday 14:30 (blocks 0 to 33).
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15],
                       mock_mane_available=set(range(0, 34)))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(FixedShiftImpossible,
                       match="Mock Mane.*not available Friday 14:30-15:00"):
        check_problem(problem)


def test_fixed_shift_while_the_post_is_closed_names_the_time():
    """A fixed shift partly outside the post's demand raises, naming when the post is closed."""
    # Arrange
    # Tickets only needs someone Friday 14:00-14:30 (blocks 32 and 33).
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15], demand_blocks=range(32, 34))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(FixedShiftImpossible,
                       match="Mock Mane.*Tickets is closed Friday 14:30-15:00"):
        check_problem(problem)


def test_more_people_fixed_than_the_post_needs_names_them_and_the_numbers():
    """Two people fixed at a post that needs one raises, naming the post, time and people."""
    # Arrange
    testy_hooves = FixedShift(volunteer_name="Testy Hooves", post="Tickets",
                              first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15, testy_hooves], needed=1)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    # A regex: the brackets around the names need a backslash.
    with pytest.raises(FixedShiftImpossible,
                       match=r"Tickets, Friday 14:00-15:00: 2 people fixed "
                             r"\(Mock Mane, Testy Hooves\), but it needs only 1\."):
        check_problem(problem)


def test_too_many_fixed_at_two_posts_gives_each_post_its_own_names():
    """With too many people fixed at two posts, each line names the people of its own post."""
    # Arrange
    # Tickets and Infobooth each need one person Friday 14:00-15:00, and each has two people
    # fixed: Mock Mane and Testy Hooves at Tickets, Dummy Dash and Sample Sparkle at
    # Infobooth (they are added here, the helper only has Mock Mane and Testy Hooves).
    fixed_shifts = []
    for name, post in [("Mock Mane", "Tickets"), ("Testy Hooves", "Tickets"),
                       ("Dummy Dash", "Infobooth"), ("Sample Sparkle", "Infobooth")]:
        fixed_shifts.append(FixedShift(volunteer_name=name, post=post,
                                       first_block=32, block_after_last=36))
    problem = _problem(fixed_shifts=fixed_shifts)
    for name in ["Dummy Dash", "Sample Sparkle"]:
        problem.volunteers.append(Volunteer(name=name, skills={"Infobooth": 1},
                                            available_blocks=ALL_DAYS))
    for block in range(32, 36):
        problem.demand[("Infobooth", block)] = 1

    # Act
    # (as caught: the message is checked for two lines, which match= can't do in one go.)
    with pytest.raises(FixedShiftImpossible) as caught:
        check_problem(problem)
    message = str(caught.value)

    # Assert
    assert "Tickets, Friday 14:00-15:00: 2 people fixed (Mock Mane, Testy Hooves)" in message
    assert ("Infobooth, Friday 14:00-15:00: 2 people fixed (Dummy Dash, Sample Sparkle)"
            in message)


def test_as_many_people_fixed_as_the_post_needs_is_fine():
    """Two people fixed at the same post and time is fine when the post needs two."""
    # Arrange
    testy_hooves = FixedShift(volunteer_name="Testy Hooves", post="Tickets",
                              first_block=32, block_after_last=36)
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15, testy_hooves], needed=2)

    # Act
    result = check_problem(problem)

    # Assert
    assert result is None   # no error raised


def test_fixed_shift_that_can_be_worked_is_fine():
    """A fixed shift by a qualified, available volunteer while the post is open: no error."""
    # Arrange
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15])

    # Act
    result = check_problem(problem)

    # Assert
    assert result is None   # no error raised


def test_every_impossible_fixed_shift_is_listed():
    """Two broken fixed shifts give two lines in one message."""
    # Arrange
    # Mock Mane is not qualified for Infobooth; Testy Hooves' Tickets shift runs past the
    # demand (Tickets closes at 15:00).
    not_qualified = FixedShift(volunteer_name="Mock Mane", post="Infobooth",
                               first_block=32, block_after_last=36)
    post_closed = FixedShift(volunteer_name="Testy Hooves", post="Tickets",
                             first_block=32, block_after_last=40)    # until 16:00
    problem = _problem(fixed_shifts=[not_qualified, post_closed])
    for block in range(32, 36):
        problem.demand[("Infobooth", block)] = 1

    # Act
    with pytest.raises(FixedShiftImpossible) as caught:
        check_problem(problem)
    lines = str(caught.value).splitlines()

    # Assert
    assert len(lines) == 2
    assert "not qualified" in lines[0]
    assert "Tickets is closed Friday 15:00-16:00" in lines[1]


def test_solve_runs_the_check_and_raises_fixed_shift_impossible():
    """solve() runs the checks first, so an impossible fixed shift gives FixedShiftImpossible."""
    # Arrange
    problem = _problem(fixed_shifts=[TICKETS_FRIDAY_14_TO_15], demand_blocks=range(32, 34))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(FixedShiftImpossible):
        solve(problem)
