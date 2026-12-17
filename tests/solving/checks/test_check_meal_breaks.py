from dataclasses import replace

import pytest

from scheduler.errors import MealBreakDoesNotFit
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving.checks import check_problem


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)


def _problem_with_lunch(lunch_minutes: int, window: tuple[str, int, int],
                        demand_blocks: list[int] | None = None,
                        posts: tuple[str, ...] = ("Tickets",)) -> Problem:
    """A problem that passes every other check, with one meal window and the given lunch
    break length. Each post needs 1 person in the demand blocks (default Friday
    07:00-08:00, outside every window); Mock Mane and Testy Hooves can do every post."""
    settings = replace(RULES, min_break_lunch_minutes=lunch_minutes, meal_windows=(window,))

    if demand_blocks is None:
        demand_blocks = [4, 5, 6, 7]

    demand = {}
    for post in posts:
        for block in demand_blocks:
            demand[(post, block)] = 1

    skills = {}
    for post in posts:
        skills[post] = 1

    volunteers = [Volunteer(name="Mock Mane", skills=skills, available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills=skills, available_blocks=ALL_DAYS)]

    post_list = []
    for post in posts:
        post_list.append(Post(post))

    return Problem(volunteers=volunteers,
                   posts=post_list,
                   demand=demand,
                   settings=settings)


def test_break_longer_than_its_window_raises_meal_break_does_not_fit():
    """A meal break longer than its window can never be taken."""
    # Arrange
    # Friday lunch 12:00-12:30 (blocks 24-25, 30 minutes), lunch break 60 minutes.
    problem = _problem_with_lunch(lunch_minutes=60, window=("Friday lunch", 24, 26))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit):
        check_problem(problem)


def test_break_as_long_as_its_window_is_fine():
    """A meal break exactly as long as its window fits (the edge)."""
    # Arrange
    # Friday lunch 12:00-12:30 (30 minutes), lunch break 30 minutes.
    problem = _problem_with_lunch(lunch_minutes=30, window=("Friday lunch", 24, 26))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_meal_break_does_not_fit_message_names_the_window_and_both_lengths():
    """The message names the window, the break length and the window's length."""
    # Arrange
    # As the first test: planned message "Friday lunch: a lunch break of 60 minutes does
    # not fit in the window 12:00-12:30 (30 minutes)."
    problem = _problem_with_lunch(lunch_minutes=60, window=("Friday lunch", 24, 26))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit, match="Friday lunch.*60 minutes.*30 minutes"):
        check_problem(problem)


def test_break_of_zero_in_a_short_window_is_fine():
    """A break length of 0 fits in any window."""
    # Arrange
    # Friday lunch 12:00-12:15 (one block), lunch break 0 = no break.
    problem = _problem_with_lunch(lunch_minutes=0, window=("Friday lunch", 24, 25))

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


# A window shorter than twice its break has a middle part where nobody can work: whoever
# works there has room for the whole break neither before nor after it, inside the window.
# The tests below use Friday lunch 12:00-13:15 (blocks 24-28, 75 minutes) with a lunch
# break of 60 minutes (4 blocks): the middle part is blocks 25-27, 12:15-13:00.
SHORT_LUNCH = ("Friday lunch", 24, 29)


@pytest.mark.parametrize("block", [25, 26, 27])
def test_demand_in_the_middle_of_a_short_window_raises_meal_break_does_not_fit(block: int):
    """Demand in the middle part of a window shorter than twice its break can't be met."""
    # Arrange
    # One quarter of an hour at Tickets, somewhere in 12:15-13:00.
    problem = _problem_with_lunch(lunch_minutes=60, window=SHORT_LUNCH, demand_blocks=[block])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit):
        check_problem(problem)


@pytest.mark.parametrize("block", [24, 28])
def test_demand_at_the_edge_of_a_short_window_is_fine(block: int):
    """Demand at the edge of a short window is fine: the break fits after or before it."""
    # Arrange
    # 12:00 (break 12:15-13:15 after it) or 13:00 (break 12:00-13:00 before it).
    problem = _problem_with_lunch(lunch_minutes=60, window=SHORT_LUNCH, demand_blocks=[block])

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_demand_in_a_window_twice_as_long_as_the_break_is_fine():
    """A window exactly twice as long as its break has no middle part (the edge)."""
    # Arrange
    # Friday lunch 12:00-13:00 (blocks 24-27), lunch break 30 minutes, Tickets needs 1 the
    # whole hour: one person works 12:00-12:30, the other 12:30-13:00.
    problem = _problem_with_lunch(lunch_minutes=30, window=("Friday lunch", 24, 28),
                                  demand_blocks=[24, 25, 26, 27])

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_nobody_can_work_message_names_the_window_the_times_and_the_post():
    """The message names the window, the break, the whole middle part and the post."""
    # Arrange
    # Demand only at 12:30, but the message gives the whole middle part. Planned message:
    # "'Friday lunch': with a break of 60 minutes nobody can work 12:15-13:00, but Tickets
    # needs someone then."
    problem = _problem_with_lunch(lunch_minutes=60, window=SHORT_LUNCH, demand_blocks=[26])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit,
                       match="Friday lunch.*60 minutes.*12:15-13:00.*Tickets"):
        check_problem(problem)


def test_each_post_in_the_middle_of_a_short_window_gets_its_own_line():
    """Every post with demand in the middle part is named, each on its own line."""
    # Arrange
    # Tickets and Infobooth both need 1 at 12:30.
    problem = _problem_with_lunch(lunch_minutes=60, window=SHORT_LUNCH, demand_blocks=[26],
                                  posts=("Tickets", "Infobooth"))

    # Act
    with pytest.raises(MealBreakDoesNotFit) as caught:
        check_problem(problem)
    lines = str(caught.value).splitlines()

    # Assert
    assert len(lines) == 2
    assert "Tickets" in lines[0]
    assert "Infobooth" in lines[1]


def test_break_longer_than_its_window_gives_only_one_line():
    """A break that doesn't fit at all gives only that line, not also "nobody can work"."""
    # Arrange
    # Friday lunch 12:00-12:30, lunch break 60 minutes, Tickets needs 1 at 12:15: the whole
    # window is a middle part, but "does not fit the window" already says it all.
    problem = _problem_with_lunch(lunch_minutes=60, window=("Friday lunch", 24, 26),
                                  demand_blocks=[25])

    # Act
    with pytest.raises(MealBreakDoesNotFit) as caught:
        check_problem(problem)
    lines = str(caught.value).splitlines()

    # Assert
    assert len(lines) == 1
    assert "does not fit the window" in lines[0]


# --- Room for meal breaks ---
# Inside a meal window each volunteer can work at most the window minus the break. If the
# qualified volunteers together can't cover a post's demand inside the window that way,
# there is no schedule, even when nobody is forced. The tests below use Friday lunch
# 12:00-13:00 (blocks 24-27) with a lunch break of 30 minutes: each driver can work at most
# 30 minutes of it.
LUNCH_HOUR = ("Friday lunch", 24, 28)


def _driver(name: str, available_blocks: set[int] = ALL_DAYS) -> Volunteer:
    """A volunteer who can only do Driving."""
    return Volunteer(name=name, skills={"Driving": 1}, available_blocks=available_blocks)


def _driving_problem(volunteers: list[Volunteer], demand_blocks: list[int],
                     lunch_minutes: int = 30) -> Problem:
    """A problem with Friday lunch 12:00-13:00 where Driving needs 2 people in the demand
    blocks. Tickets is a post too, without demand."""
    settings = replace(RULES, min_break_lunch_minutes=lunch_minutes,
                       meal_windows=(LUNCH_HOUR,))

    demand = {}
    for block in demand_blocks:
        demand[("Driving", block)] = 2

    return Problem(volunteers=volunteers,
                   posts=[Post("Driving"), Post("Tickets")],
                   demand=demand,
                   settings=settings)


def test_too_little_room_for_meal_breaks_raises_meal_break_does_not_fit():
    """Volunteers who all need their break can't cover the demand inside the window."""
    # Arrange
    # Driving needs 2 the whole lunch hour (2 hours of work), 3 drivers can each work at
    # most 30 minutes of it (1.5 hours). Nobody is forced (3 drivers for 2 places).
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle")]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(24, 28)])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit):
        check_problem(problem)


def test_just_enough_room_for_meal_breaks_is_fine():
    """Volunteers who can just cover the demand inside the window is fine (the edge)."""
    # Arrange
    # As above with a 4th driver: 4 x 30 minutes = the 2 hours needed.
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle"),
               _driver("Placeholder Pip")]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(24, 28)])

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_room_for_meal_breaks_counts_only_the_time_a_volunteer_is_available():
    """A volunteer counts for at most the part of the window they are available."""
    # Arrange
    # As the first test, plus Placeholder Pip available only 12:00-12:15: 1.5 hours plus
    # 15 minutes, still less than the 2 hours needed (with 30 minutes it would be enough).
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle"),
               _driver("Placeholder Pip", available_blocks={24})]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(24, 28)])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit):
        check_problem(problem)


def test_room_for_meal_breaks_counts_only_the_demand_inside_the_window():
    """Demand outside the meal window doesn't count against the room inside it."""
    # Arrange
    # Driving needs 2 from 11:00 to 12:30: inside the window only 12:00-12:30 (1 hour of
    # work), and the 3 drivers can do 1.5 hours of it. All the demand (3 hours) would not
    # fit.
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle")]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(20, 26)])

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_room_for_meal_breaks_with_a_break_of_zero_is_fine():
    """With a break length of 0 the whole window is room to work."""
    # Arrange
    # As the first test, but lunch break 0 = no break.
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle")]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(24, 28)],
                               lunch_minutes=0)

    # Act
    result = check_problem(problem)     # raises if a check finds something

    # Assert
    assert result is None


def test_room_for_meal_breaks_counts_only_qualified_volunteers():
    """A volunteer who can't do the post adds no room for it."""
    # Arrange
    # As the first test, plus Testy Hooves who can only do Tickets.
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle")]
    testy = Volunteer(name="Testy Hooves", skills={"Tickets": 1}, available_blocks=ALL_DAYS)
    problem = _driving_problem(volunteers=[*drivers, testy], demand_blocks=[*range(24, 28)])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit):
        check_problem(problem)


def test_too_little_room_message_names_the_window_the_post_and_the_hours():
    """The message names the window, the post, the hours needed, the break and the room."""
    # Arrange
    # As the first test. Planned message: "'Friday lunch': Driving needs 2 hours, but with
    # a break of 30 minutes the qualified volunteers can work at most 1.5 hours (Mock
    # Mane, Dummy Dash, Sample Sparkle)."
    drivers = [_driver("Mock Mane"), _driver("Dummy Dash"), _driver("Sample Sparkle")]
    problem = _driving_problem(volunteers=drivers, demand_blocks=[*range(24, 28)])

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(MealBreakDoesNotFit,
                       match="Friday lunch.*Driving.*2 hours.*30 minutes.*1.5 hours"):
        check_problem(problem)
