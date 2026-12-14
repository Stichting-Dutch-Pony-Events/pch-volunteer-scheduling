import pytest

from scheduler.errors import NotEnoughHours, NotEnoughQualified
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving.checks import check_problem


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)


def test_post_needing_more_hours_than_its_qualified_volunteers_can_work_raises_not_enough_hours():
    """A post needing more hours than its qualified volunteers' total limits raises."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=120),
                  Volunteer(name="Testy Hooves", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 8):  # for 2 hours on Friday
        demand[("Tickets", block)] = 1
    for block in range(96, 104):  # for 2 hours on Saturday
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="Tickets.*over all days"):
        check_problem(problem)


def test_post_needing_exactly_the_hours_its_qualified_volunteers_can_work_is_fine():
    """A post needing exactly what its qualified volunteers can work in total raises nothing."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=240),
                  Volunteer(name="Testy Hooves", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 8):  # for 2 hours on Friday
        demand[("Tickets", block)] = 1
    for block in range(96, 104):  # for 2 hours on Saturday
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    check_problem(problem)


def test_post_short_of_hours_on_one_day_raises_not_enough_hours():
    """A post needing more hours on one day than its volunteers' daily limits raises."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=120),
                  Volunteer(name="Testy Hooves", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 12):  # for 3 hours on Friday
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="Tickets.*Friday"):
        check_problem(problem)


def test_post_needing_exactly_the_hours_its_qualified_volunteers_can_work_that_day_is_fine():
    """A post needing exactly what its volunteers can work that day raises nothing."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=180),
                  Volunteer(name="Testy Hooves", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 12):  # for 3 hours on Friday
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    check_problem(problem)


def test_posts_together_needing_more_hours_than_all_volunteers_can_work_raises_not_enough_hours():
    """Two posts that each fit, but together need more hours than everyone can work, raise."""
    # Arrange
    # 1 hour each in total: 2 hours together. Each post needs 2 hours (fits), both need 4.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=60),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=60)]

    demand = {}
    for block in range(0, 8):  # Tickets: 2 hours on Friday
        demand[("Tickets", block)] = 1
    for block in range(96, 104):  # Infobooth: 2 hours on Saturday
        demand[("Infobooth", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="All posts.*over all days"):
        check_problem(problem)


def test_posts_together_needing_exactly_the_hours_all_volunteers_can_work_is_fine():
    """Two posts that together need exactly what everyone can work raise nothing."""
    # Arrange
    # 2 hours each in total: 4 hours together, exactly what both posts need.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=120),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=120)]

    demand = {}
    for block in range(0, 8):  # Tickets: 2 hours on Friday
        demand[("Tickets", block)] = 1
    for block in range(96, 104):  # Infobooth: 2 hours on Saturday
        demand[("Infobooth", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    check_problem(problem)


def test_posts_together_short_of_hours_on_one_day_raise_not_enough_hours():
    """Two posts that each fit, but together need too many hours on one day, raise."""
    # Arrange
    # 1 hour each per day: 2 hours together on Friday, while both posts need 4 that day.
    # Over all days they can work 3 days * 2 hours = 6 hours, so only Friday is short.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=60),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=60)]

    demand = {}
    for block in range(0, 8):  # Tickets: 2 hours on Friday, 06:00-08:00
        demand[("Tickets", block)] = 1
    for block in range(8, 16):  # Infobooth: 2 hours on Friday, 08:00-10:00
        demand[("Infobooth", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="All posts.*Friday"):
        check_problem(problem)


def test_posts_together_needing_exactly_the_hours_all_volunteers_can_work_that_day_is_fine():
    """Two posts that together need exactly what everyone can work that day raise nothing."""
    # Arrange
    # 2 hours each per day: 4 hours together on Friday, exactly what both posts need.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=120),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=120)]

    demand = {}
    for block in range(0, 8):  # Tickets: 2 hours on Friday, 06:00-08:00
        demand[("Tickets", block)] = 1
    for block in range(8, 16):  # Infobooth: 2 hours on Friday, 08:00-10:00
        demand[("Infobooth", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    check_problem(problem)


def test_volunteer_counts_for_at_most_the_hours_they_are_available():
    """A volunteer without limits who is only there for 2 hours counts as 2 hours."""
    # Arrange
    # Tickets needs 4 hours. Mock Mane has no limits but is only there 06:00-08:00 (2 hours),
    # Testy Hooves is there all weekend but may work 1 hour: 3 hours together. Without the
    # cap by availability Mock Mane would count as unlimited and nothing would be short.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=set(range(0, 8))),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=60)]

    demand = {}
    for block in range(0, 16):  # Tickets: 4 hours on Friday, 06:00-10:00
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="Tickets"):
        check_problem(problem)


def test_volunteer_counts_for_at_most_their_total_limit_on_one_day():
    """With 8 hours per day but 6 in total, a volunteer counts as 6 hours on one day."""
    # Arrange
    # Tickets needs 7 hours on Friday. With only the daily limit Mock Mane could do 8 that
    # day; the total limit of 6 makes Friday short as well (not only "over all days"). The
    # 7 hours come in pieces with 30-minute breaks, so they aren't one forced stretch longer
    # than the maximum (the forced work check would find that first).
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=480,
                            max_minutes_total=360)]

    # Tickets: 06:00-09:00, 09:30-12:30 and 13:00-14:00 on Friday, 7 hours in total.
    # (* unpacks each range into the list)
    demand = {}
    for block in [*range(0, 12), *range(14, 26), *range(28, 32)]:
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughHours, match="Tickets, Friday"):
        check_problem(problem)


def test_not_enough_hours_message_names_the_post_the_day_and_both_numbers_of_hours():
    """The message names the post, the day, the hours needed and the hours available."""
    # Arrange
    # As test 3: Tickets needs 3 hours on Friday, Mock Mane may work 2 hours per day.
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_per_day=120)]

    demand = {}
    for block in range(0, 12):  # Tickets: 3 hours on Friday
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    with pytest.raises(NotEnoughHours) as caught:
        check_problem(problem)
    message = str(caught.value)

    # Assert
    assert "Tickets, Friday" in message
    assert "3 hours" in message      # needed
    assert "2 hours" in message      # what Mock Mane can work that day


def test_hours_checks_only_run_when_checks_one_and_two_find_nothing():
    """A problem short of both people and hours raises NotEnoughQualified, not NotEnoughHours."""
    # Arrange
    # Tickets needs 2 people for 2 hours, only Mock Mane is qualified (check 1), and they
    # may only work 1 hour (the hours check would be short too).
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS,
                            max_minutes_total=60)]

    demand = {}
    for block in range(0, 8):  # Tickets: 2 people for 2 hours on Friday
        demand[("Tickets", block)] = 2

    problem = Problem(volunteers=volunteers,
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified):
        check_problem(problem)
