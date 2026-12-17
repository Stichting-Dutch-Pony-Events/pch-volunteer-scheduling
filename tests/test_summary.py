from scheduler.model import (LIKE_TO_ATTEND, REALLY_WANT, Event, Post, Problem, Schedule,
                             Settings, Volunteer, all_blocks)
from scheduler.summary import summary_lines

# Passed explicitly instead of relying on the defaults in model.py: the summary reports the
# minimum and preferred maximum work stretch (1 h and 2 h here).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 preferred_max_stretch_minutes=120,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# The summary only reads the schedule; it does not check the rules. So the tests make
# schedules by hand (assignments that need not meet the demand or the hard rules) and only
# make the demand matter where the fair share is tested.

# The events of the wish tests: OPN in blocks 0-3, GQA in blocks 2-5.
OPENING = Event(code="OPN", name="Opening", first_block=0, block_after_last=4)
GUEST_QA = Event(code="GQA", name="Guest Q&A", first_block=2, block_after_last=6)


def _volunteer(name: str, wishes: dict[str, int] | None = None) -> Volunteer:
    """A volunteer for Tickets and Infobooth, available the whole convention."""
    if wishes is None:
        wishes = {}
    return Volunteer(name=name, skills={"Tickets": 1, "Infobooth": 1},
                     available_blocks=set(ALL_DAYS), wishes=wishes)


def _problem(volunteers: list[Volunteer], demand_blocks: range = range(0, 8),
             events: list[Event] | None = None) -> Problem:
    """A problem where Tickets needs 1 person in each of demand_blocks."""
    if events is None:
        events = []
    demand = {}
    for block in demand_blocks:
        demand[("Tickets", block)] = 1
    return Problem(settings=RULES, volunteers=volunteers,
                   posts=[Post("Tickets"), Post("Infobooth")], events=events, demand=demand)


def _work(assignments: set[tuple[str, str, int]], name: str, post: str,
          blocks: range) -> None:
    """Add name working at post in each of blocks to assignments."""
    for block in blocks:
        assignments.add((name, post, block))


def _line(lines: list[str], start: str) -> str:
    """The one line that starts with start."""
    found = []
    for line in lines:
        if line.startswith(start):
            found.append(line)
    assert len(found) == 1, f"expected one line starting with {start!r}, got {lines}"
    return found[0]


# --- the lines and their order ---

def test_summary_has_its_lines_in_a_fixed_order():
    """Seven lines: totals, hours, fair share, no shift, event wishes, stretches, switches."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert len(lines) == 7
    assert lines[0].startswith("1 volunteer,")
    starts = ["Hours per volunteer:", "Fair share:", "No shift at all:", "Event wishes:",
              "Work stretches:", "Post switches inside a work stretch:"]
    for line, start in zip(lines[1:], starts):
        assert line.startswith(start)


def test_first_line_counts_the_volunteers_and_the_hours_of_work():
    """The first line: how many volunteers and how many hours of work in total."""
    # Arrange
    # Mock Mane 2 hours (blocks 0-7), Testy Hooves 1 hour (blocks 8-11): 3 hours.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Tickets", range(8, 12))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert lines[0] == "2 volunteers, 3 hours of work."


# --- hours per volunteer ---

def test_hours_per_volunteer_gives_the_lowest_the_highest_and_the_average():
    """The lowest and highest hours of any volunteer, and the average over all of them."""
    # Arrange
    # Mock Mane 2 hours, Testy Hooves 1 hour: average 1.5.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Tickets", range(8, 12))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Hours") == "Hours per volunteer: 1 to 2 h, average 1.5 h."


def test_volunteer_without_work_counts_as_0_hours():
    """A volunteer who got no work is the lowest (0 h) and counts in the average."""
    # Arrange
    # Mock Mane 2 hours, Testy Hooves nothing: average 1.0.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Hours") == "Hours per volunteer: 0 to 2 h, average 1.0 h."


def test_quarter_hours_are_shown_exactly():
    """Hours that are not whole are shown to the quarter (2.25, 0.75), not rounded."""
    # Arrange
    # Mock Mane 9 blocks (2.25 hours), Testy Hooves 3 blocks (0.75 hours): average 1.5.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 9))
    _work(assignments, "Testy Hooves", "Tickets", range(9, 12))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Hours") == "Hours per volunteer: 0.75 to 2.25 h, average 1.5 h."


# --- fair share ---
# Three volunteers, all available all weekend, Tickets needs 1 person in blocks 0-23 (only
# on Friday): 24 person-blocks shared equally, so everyone's fair share is 8 blocks (2 h).

def _fair_share_problem() -> Problem:
    """Three volunteers with a fair share of 8 blocks (2 hours) each."""
    volunteers = [_volunteer("Mock Mane"), _volunteer("Testy Hooves"), _volunteer("Dummy Dash")]
    return _problem(volunteers, demand_blocks=range(0, 24))


def test_fair_share_counts_who_is_within_above_and_below_and_names_the_furthest_off():
    """Within an hour of the share, more than an hour above, more than an hour below, each
    with its share of all volunteers as a whole percentage.
    """
    # Arrange
    # Mock Mane 4 h (+2 h), Testy Hooves 2 h (exactly the share), Dummy Dash 0 h (-2 h).
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 16))
    _work(assignments, "Testy Hooves", "Tickets", range(16, 24))

    # Act
    lines = summary_lines(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Fair share") == (
        "Fair share: 1 within an hour of their share (33%); 1 more than an hour above (33%, "
        "most: Mock Mane +2 h); 1 more than an hour below (33%, most: Dummy Dash -2 h).")


def test_exactly_an_hour_off_the_fair_share_counts_as_within():
    """One hour above or below the share is still within; nobody is then above or below."""
    # Arrange
    # Mock Mane 3 h (+1 h), Testy Hooves 2 h, Dummy Dash 1 h (-1 h).
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 12))
    _work(assignments, "Testy Hooves", "Tickets", range(12, 20))
    _work(assignments, "Dummy Dash", "Tickets", range(20, 24))

    # Act
    lines = summary_lines(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Fair share") == (
        "Fair share: 3 within an hour of their share (100%); nobody more than an hour above; "
        "nobody more than an hour below.")


def test_fair_share_names_the_volunteer_furthest_above():
    """Of two volunteers above their share, the one furthest above is named."""
    # Arrange
    # Mock Mane 3.25 h (+1.25 h), Testy Hooves 4.75 h (+2.75 h), Dummy Dash 0 h (-2 h).
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 13))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 19))

    # Act
    lines = summary_lines(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    expected = "2 more than an hour above (67%, most: Testy Hooves +2.75 h)"
    assert expected in _line(lines, "Fair share")


def test_fair_share_names_the_first_in_name_order_when_two_are_equally_far_off():
    """Two volunteers equally far below their share: the first in name order is named."""
    # Arrange
    # Mock Mane 6 h (+4 h); Testy Hooves and Dummy Dash 0 h (-2 h each): Dummy Dash first.
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 24))

    # Act
    lines = summary_lines(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    expected = "2 more than an hour below (67%, most: Dummy Dash -2 h)"
    assert expected in _line(lines, "Fair share")


# --- no shift at all ---

def test_no_shift_at_all_lists_the_volunteers_without_work_in_name_order():
    """Everyone who got no work at all, in name order."""
    # Arrange
    problem = _problem([_volunteer("Testy Hooves"), _volunteer("Mock Mane"),
                        _volunteer("Dummy Dash")])
    assignments = set()
    _work(assignments, "Testy Hooves", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "No shift") == "No shift at all: Dummy Dash, Mock Mane."


def test_no_shift_at_all_says_nobody_when_everyone_works():
    """When every volunteer has work, the line says nobody."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "No shift") == "No shift at all: nobody."


# --- event wishes ---

def test_event_wishes_gives_the_hours_worked_during_really_and_like_wishes():
    """Hours worked during wished events, per level, with how many volunteers it concerns."""
    # Arrange
    # Mock Mane REALLY wants OPN (blocks 0-3) and works 0-7: 1 h during it. Testy Hooves
    # likes OPN and works blocks 2-3: 0.5 h during it.
    problem = _problem([_volunteer("Mock Mane", wishes={"OPN": REALLY_WANT}),
                        _volunteer("Testy Hooves", wishes={"OPN": LIKE_TO_ATTEND})],
                       events=[OPENING])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Infobooth", range(2, 4))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Event wishes") == (
        "Event wishes: 1 h worked during REALLY-wishes (1 volunteer), 0.5 h during "
        "like-wishes (1 volunteer).")


def test_work_outside_wished_events_does_not_count():
    """Wishes that were all respected give 0 h at both levels."""
    # Arrange
    # Mock Mane REALLY wants OPN (blocks 0-3) and works blocks 4-11 only.
    problem = _problem([_volunteer("Mock Mane", wishes={"OPN": REALLY_WANT})],
                       events=[OPENING])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(4, 12))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Event wishes") == (
        "Event wishes: 0 h worked during REALLY-wishes (0 volunteers), 0 h during "
        "like-wishes (0 volunteers).")


def test_a_block_in_two_wished_events_counts_once_at_the_highest_level():
    """Overlapping wishes: a block counts once, for the REALLY-wish rather than the like-wish."""
    # Arrange
    # Mock Mane REALLY wants OPN (blocks 0-3) and likes GQA (blocks 2-5), works blocks 0-5:
    # blocks 0-3 count as REALLY (1 h), only blocks 4-5 as like (0.5 h).
    problem = _problem([_volunteer("Mock Mane",
                                   wishes={"OPN": REALLY_WANT, "GQA": LIKE_TO_ATTEND})],
                       events=[OPENING, GUEST_QA])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 6))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Event wishes") == (
        "Event wishes: 1 h worked during REALLY-wishes (1 volunteer), 0.5 h during "
        "like-wishes (1 volunteer).")


def test_event_wishes_line_says_so_when_nobody_has_wishes():
    """Without any wish in the input, the line says there are none."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")], events=[OPENING])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Event wishes") == "Event wishes: none in the input."


# --- work stretches ---

def test_work_stretches_gives_the_count_the_range_the_average_and_the_minimum():
    """How many stretches, shortest to longest, average, and how many of exactly the minimum."""
    # Arrange
    # Mock Mane 2 h (blocks 0-7); Testy Hooves 1 h (0-3) and 2 h (8-15): 3 stretches, average
    # 5 / 3 = 1.7 h, one of exactly the minimum (1 h), none longer than 2 h.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 4))
    _work(assignments, "Testy Hooves", "Infobooth", range(8, 16))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Work stretches") == (
        "Work stretches: 3, from 1 to 2 h, average 1.7 h; 1 of exactly the minimum (1 h), "
        "0 longer than the preferred maximum (2 h).")


def test_work_stretches_counts_those_longer_than_the_preferred_maximum():
    """A stretch longer than the preferred maximum is counted (and exactly it is not)."""
    # Arrange
    # Mock Mane 2.5 h (blocks 0-9), Testy Hooves exactly 2 h (blocks 0-7).
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 10))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert "1 longer than the preferred maximum (2 h)" in _line(lines, "Work stretches")


def test_work_stretches_says_none_when_nobody_works():
    """An empty schedule has no work stretches."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])

    # Act
    lines = summary_lines(problem, Schedule(assignments=set()))

    # Assert
    assert _line(lines, "Work stretches") == "Work stretches: none."


# --- post switches ---

def test_post_switches_counts_every_switch_inside_a_stretch_and_who_switched():
    """Each change of post within a stretch is a switch; the line counts them and the people."""
    # Arrange
    # Mock Mane Tickets then Infobooth (1 switch); Testy Hooves Infobooth, Tickets,
    # Infobooth (2 switches): 3 switches by 2 volunteers.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 4))
    _work(assignments, "Mock Mane", "Infobooth", range(4, 8))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 4))
    _work(assignments, "Testy Hooves", "Tickets", range(4, 6))
    _work(assignments, "Testy Hooves", "Infobooth", range(6, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Post switches") == (
        "Post switches inside a work stretch: 3, by 2 volunteers.")


def test_a_new_stretch_at_another_post_is_not_a_switch():
    """Another post after a break starts a new stretch: no switch."""
    # Arrange
    # Mock Mane Tickets blocks 0-3, a break, Infobooth blocks 8-11.
    problem = _problem([_volunteer("Mock Mane")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 4))
    _work(assignments, "Mock Mane", "Infobooth", range(8, 12))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert _line(lines, "Post switches") == "Post switches inside a work stretch: none."
