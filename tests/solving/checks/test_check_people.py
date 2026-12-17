import pytest

from scheduler.errors import NotEnoughQualified, NotEnoughVolunteers
from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving.checks import check_problem


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)
SATURDAY = set(range(96, 192))


def test_post_needing_more_people_than_qualified_raises_not_enough_qualified():
    """A post that needs more people than are qualified raises NotEnoughQualified."""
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
        check_problem(problem)


def test_not_enough_qualified_message_names_the_post_day_and_time():
    """The message says which post, on which day and at what time."""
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
    with pytest.raises(NotEnoughQualified, match="Tickets.*Friday.*06:00"):
        check_problem(problem)


def test_not_enough_qualified_message_lists_who_is_qualified_and_available():
    """The message names the volunteers who are qualified and available then."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=SATURDAY),
                  Volunteer(name="Dummy Dash", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand={("Tickets", 0): 2},
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified, match=r"qualified and available \(Mock Mane\)"):
        check_problem(problem)


def test_qualified_but_unavailable_volunteers_do_not_count_and_are_listed_separately():
    """Qualified volunteers who are not there then don't count, and are named separately."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=SATURDAY),
                  Volunteer(name="Dummy Dash", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand={("Tickets", 0): 2},
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified, match=r"qualified but not available: Testy Hooves"):
        check_problem(problem)


def test_consecutive_blocks_with_the_same_shortage_become_one_time_range():
    """Several quarter-hours in a row with the same shortage make one line with a range."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=SATURDAY),
                  Volunteer(name="Dummy Dash", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 4):
        demand[("Tickets", block)] = 2

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified, match="06:00-07:00"):
        check_problem(problem)


def test_every_shortage_is_listed_not_just_the_first():
    """Shortages at two time ranges both appear in the message."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=SATURDAY),
                  Volunteer(name="Dummy Dash", skills={"Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 4):      # 06:00-07:00
        demand[("Tickets", block)] = 2
    for block in range(8, 12):     # 08:00-09:00
        demand[("Tickets", block)] = 2

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified, match="(?s)06:00-07:00.*08:00-09:00"):
        check_problem(problem)


def test_different_shortages_on_consecutive_blocks_give_separate_lines():
    """Consecutive blocks with a different shortage are not merged into one time range."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS)]

    demand = {}
    for block in range(0, 2):      # 06:00-06:30
        demand[("Tickets", block)] = 3
    for block in range(2, 4):      # 06:30-07:00
        demand[("Tickets", block)] = 2

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughQualified,
                       match="(?s)06:00-06:30: needs 3.*06:30-07:00: needs 2"):
        check_problem(problem)


def test_posts_together_needing_more_people_than_available_raise_not_enough_volunteers():
    """Two posts that each have enough qualified people, but not both at once, raise."""
    # Arrange
    volunteers = [Volunteer(name="Mock Mane", skills={"Tickets": 1},
                            available_blocks=ALL_DAYS),
                  Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 1},
                            available_blocks=ALL_DAYS)]

    problem = Problem(volunteers=volunteers,
                      posts=[Post(name="Tickets"), Post(name="Infobooth")],
                      demand={("Tickets", 0): 2, ("Infobooth", 0): 1},
                      settings=RULES)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(NotEnoughVolunteers):
        check_problem(problem)
