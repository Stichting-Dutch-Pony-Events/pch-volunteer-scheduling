from dataclasses import replace

import pytest

from scheduler.errors import NoScheduleFound
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks, meal_break_blocks
from scheduler.solving.solver import solve


# The tests below pass the stretch and break limits explicitly (in blocks: 4, 12 and 2)
# instead of relying on the defaults in model.py, and one lunch window: Friday 12:00-13:00
# (blocks 24-27) with a lunch break of 30 minutes (2 blocks). Tests that need another
# window or length make their own Settings.
# Friday times as blocks: 10:00 = 16, 11:00 = 20, 11:30 = 22, 12:00 = 24, 12:30 = 26,
# 13:00 = 28, 13:30 = 30, 14:00 = 32, 17:00 = 44, 18:00 = 48, 19:00 = 52, 20:00 = 56.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"),
                 min_break_lunch_minutes=30,
                 meal_windows=(("Friday lunch", 24, 28),))

ALL_DAYS = all_blocks(RULES)


# --- meal_break_blocks ---

@pytest.mark.parametrize("window_name, expected",
                         [("Friday breakfast", 1), ("Saturday lunch", 2), ("Sunday dinner", 4)])
def test_each_meal_uses_its_own_break_length(window_name: str, expected: int):
    """Each window gets the break length of its own meal, in blocks."""
    # Settings with breakfast 15, lunch 30, dinner 60 (three different lengths, so
    # mixed-up meals give a wrong number). meal_break_blocks(window_name, settings).
    # Arrange
    settings = replace(RULES, min_break_breakfast_minutes=15,
                       min_break_lunch_minutes=30,
                       min_break_dinner_minutes=60)

    # Act
    result = meal_break_blocks(window_name, settings)

    # Assert
    assert result == expected


@pytest.mark.parametrize("window_name", ["Friday breakfast", "Saturday lunch", "Sunday dinner"])
def test_break_length_of_zero_gives_zero_blocks(window_name: str):
    """A meal with a break length of 0 gives 0 blocks: no break."""
    # Settings with all three lengths 0; meal_break_blocks(window_name, settings) == 0.
    # Arrange
    settings = replace(RULES, min_break_breakfast_minutes=0,
                       min_break_lunch_minutes=0,
                       min_break_dinner_minutes=0)

    # Act
    result = meal_break_blocks(window_name, settings)

    # Assert
    assert result == 0


def test_unknown_meal_raises_value_error():
    """A window whose name doesn't end in breakfast, lunch or dinner raises ValueError."""
    # Arrange
    # Nothing to set up: RULES is enough, the window name is the wrong part.

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="'Friday snack'.*breakfast, lunch or dinner"):
        meal_break_blocks("Friday snack", RULES)


# --- The rule ---

def test_working_through_a_whole_meal_window_raises_no_schedule_found():
    """Someone who would work through the whole meal window means no schedule."""
    # (forced): only Mock Mane, Tickets 11:00-14:00 (blocks 20-31, 3 hours: within the
    # maximum stretch), RULES. Raises NoScheduleFound.
    # Arrange
    demand = {}
    for block in range(20, 32):
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


def test_break_of_the_meal_length_inside_the_window_is_allowed():
    """A free half hour inside the lunch window is enough for a 30-minute lunch break."""
    # (guard): only Mock Mane, Tickets 11:00-12:30 (20-25) and 13:00-14:00 (28-31),
    # so 12:30-13:00 is free, inside the window. solve() finds a schedule.
    # Arrange
    demand = {}
    for block in range(20, 26):
        demand[("Tickets", block)] = 1
    for block in range(28, 32):
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    schedule = solve(problem)

    # Assert
    assert len(schedule.shifts_of("Mock Mane")) == 2


def test_break_shorter_than_the_meal_length_raises_no_schedule_found():
    """A 30-minute gap is not enough when the lunch break is 45 minutes."""
    # (forced): as the test above, but Settings with lunch 45 (3 blocks). Raises.
    # Arrange
    demand = {}
    for block in range(20, 26):
        demand[("Tickets", block)] = 1
    for block in range(28, 32):
        demand[("Tickets", block)] = 1

    settings = replace(RULES, min_break_lunch_minutes=45)

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=settings)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


@pytest.mark.parametrize("work_blocks",
                         [[*range(16, 22), *range(24, 30)], [*range(18, 28), *range(30, 34)]],
                         ids=["break just before", "break just after"])
def test_break_just_outside_the_window_does_not_count(work_blocks: list[int]):
    """A break right before or right after the meal window is not a meal break."""
    # (forced): only Mock Mane, Tickets needs 1 in work_blocks, so the whole window
    # (24-27) is worked. Before: 10:00-11:30 and 12:00-13:30, break 11:30-12:00. After:
    # 10:30-13:00 and 13:30-14:30, break 13:00-13:30. Raises.
    # (* unpacks a range into the list, so one list holds both pieces.)
    # Arrange
    demand = {}
    for block in work_blocks:
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


def test_break_length_of_zero_means_no_meal_break():
    """With a lunch break of 0 minutes, working through the lunch window is fine."""
    # (guard): as test_working_through_a_whole_meal_window..., but Settings with
    # lunch 0. solve() finds a schedule.
    # Arrange
    demand = {}
    for block in range(20, 32):
        demand[("Tickets", block)] = 1

    settings = replace(RULES, min_break_lunch_minutes=0)

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=settings)

    # Act
    schedule = solve(problem)

    # Assert
    assert len(schedule.shifts_of("Mock Mane")) == 1


def test_every_meal_window_needs_its_own_break():
    """A break at lunch does not cover dinner: every window needs its own break."""
    # (forced): Settings with windows Friday lunch (24-27) and Friday dinner 18:00-19:00
    # (48-51), both 30 minutes. Only Mock Mane: Tickets 11:00-12:30 (20-25) and 13:00-14:00
    # (28-31), so lunch is fine, and Tickets 17:00-20:00 (44-55) through dinner. Raises.
    # Catches "only the first window".
    # Arrange
    demand = {}
    for block in range(20, 26):
        demand[("Tickets", block)] = 1
    for block in range(28, 32):
        demand[("Tickets", block)] = 1
    for block in range(44, 56):
        demand[("Tickets", block)] = 1

    settings = replace(RULES, meal_windows=(("Friday lunch", 24, 28),
                                            ("Friday dinner", 48, 52)))

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=settings)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


def test_the_meal_of_the_window_decides_the_length():
    """A dinner window uses the dinner break length, not the lunch one."""
    # (forced): Settings with one window ("Friday dinner", 48, 52), dinner 60 and
    # lunch 30. Only Mock Mane: Tickets 17:00-18:30 (44-49) and 19:00-20:00 (52-55): a
    # 30-minute gap at 18:30, too short for dinner. Raises (with the lunch length by
    # mistake, the gap would be enough and a schedule would be found).
    # Arrange
    demand = {}
    for block in range(44, 50):
        demand[("Tickets", block)] = 1
    for block in range(52, 56):
        demand[("Tickets", block)] = 1

    # The comma after the window matters: it makes a tuple holding one window.
    settings = replace(RULES, meal_windows=(("Friday dinner", 48, 52),),
                       min_break_lunch_minutes=30, min_break_dinner_minutes=60)

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=settings)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)


@pytest.mark.parametrize("available_blocks, work_blocks",
                         [(set(range(0, 24)), range(20, 24)),
                          (set(range(28, 96)), range(28, 32))],
                         ids=["leaves when the window starts", "arrives when the window ends"])
def test_time_not_available_counts_as_the_break(available_blocks: set[int],
                                                work_blocks: range):
    """A volunteer who is not there during the meal window needs no break in it."""
    # (guard): Mock Mane with available_blocks, Tickets needs 1 in work_blocks
    # (11:00-12:00 or 13:00-14:00). solve() finds a schedule. Catches a rule that asks for
    # available time.
    # Arrange
    demand = {}
    for block in work_blocks:
        demand[("Tickets", block)] = 1

    # RULES keeps the 30-minute lunch break on: this test is about the rule being on.
    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=available_blocks)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    schedule = solve(problem)

    # Assert
    assert len(schedule.shifts_of("Mock Mane")) == 1


def test_two_volunteers_take_turns_for_their_breaks():
    """Two volunteers can cover a post through lunch by taking their breaks in turn."""
    # (guard): Tickets needs 1 from 11:00 to 14:00 (20-31), Mock Mane and Testy
    # Hooves. solve() finds a schedule; afterwards each has 2 blocks in a row without work
    # inside 24-27 (check with schedule.assignments).
    # Arrange
    volunteer_names = ["Mock Mane", "Testy Hooves"]

    volunteers = []
    for name in volunteer_names:
        volunteers.append(Volunteer(name=name, skills={"Tickets": 1},
                                    available_blocks=ALL_DAYS))

    demand = {}
    for block in range(20, 32):
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    schedule = solve(problem)

    # Assert
    # Each volunteer needs two blocks in a row without work inside the window (24-27):
    # the pairs (24, 25), (25, 26) and (26, 27).
    for name in volunteer_names:
        break_taken = False

        for block in range(24, 27):
            works_now = (name, "Tickets", block) in schedule.assignments
            works_next = (name, "Tickets", block + 1) in schedule.assignments
            if not works_now and not works_next:
                break_taken = True

        assert break_taken, f"{name} has no 30-minute break in the window."


def test_meal_break_shorter_than_the_minimum_break_is_still_a_normal_break():
    """A 15-minute lunch break is still a break, so it must be the minimum break long."""
    # (pin): Settings with lunch 15 and minimum break 30. Only Mock Mane: Tickets
    # 11:00-12:30 (20-25) and 12:45-14:00 (27-31), so a 15-minute gap in the window.
    # Raises (from the minimum break rule: green already, it documents the interaction).
    # Arrange
    demand = {}
    for block in range(20, 26):
        demand[("Tickets", block)] = 1
    for block in range(27, 32):
        demand[("Tickets", block)] = 1

    # A 15-minute lunch break is allowed by the meal rule, the minimum break (30) is not.
    settings = replace(RULES, min_break_lunch_minutes=15)

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=settings)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NoScheduleFound):
        solve(problem)
