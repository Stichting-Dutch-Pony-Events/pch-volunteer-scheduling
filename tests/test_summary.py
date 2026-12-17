from scheduler.model import (LIKE_TO_ATTEND, REALLY_WANT, SOFT_RULE_NAMES, Event, Post,
                             Problem, Schedule, Settings, Volunteer, all_blocks)
from scheduler.summary import (RULE_LABELS, fair_share_differences, hours_histogram,
                               penalties_by_rule, summary_lines, team_averages)

# Passed explicitly instead of relying on the defaults in model.py: the summary reports the
# minimum and preferred maximum work stretch (1 h and 2 h here), and the unavoidable penalty
# of the work stretches (the minimum number of stretches times the weight of 20).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 preferred_max_stretch_minutes=120, weight_work_stretch=20,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# The summary only reads the schedule; it does not check the rules. So the tests make
# schedules by hand (assignments that need not meet the demand or the hard rules) and only
# make the demand matter where the fair share is tested.

# The events of the wish tests: OPN in blocks 0-3, GQA in blocks 2-5.
OPENING = Event(code="OPN", name="Opening", first_block=0, block_after_last=4)
GUEST_QA = Event(code="GQA", name="Guest Q&A", first_block=2, block_after_last=6)


def _volunteer(name: str, wishes: dict[str, int] | None = None, team: str = "") -> Volunteer:
    """A volunteer for Tickets and Infobooth, available the whole convention."""
    if wishes is None:
        wishes = {}
    return Volunteer(name=name, team=team, skills={"Tickets": 1, "Infobooth": 1},
                     available_blocks=set(ALL_DAYS), wishes=wishes)


def _problem(volunteers: list[Volunteer], demand_blocks: range = range(0, 8),
             events: list[Event] | None = None,
             team_colours: dict[str, str] | None = None) -> Problem:
    """A problem where Tickets needs 1 person in each of demand_blocks."""
    if events is None:
        events = []
    if team_colours is None:
        team_colours = {}
    demand = {}
    for block in demand_blocks:
        demand[("Tickets", block)] = 1
    return Problem(settings=RULES, volunteers=volunteers, team_colours=team_colours,
                   posts=[Post("Tickets"), Post("Infobooth")], events=events, demand=demand)


def _work(assignments: set[tuple[str, str, int]], name: str, post: str,
          blocks: range | list[int]) -> None:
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
    """Eight lines: totals, hours, fair share, no shift, event wishes, stretches, switches,
    penalty per rule.
    """
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))

    # Act
    lines = summary_lines(problem, Schedule(assignments=assignments))

    # Assert
    assert len(lines) == 8
    assert lines[0].startswith("1 volunteer,")
    starts = ["Hours per volunteer:", "Fair share:", "No shift at all:", "Event wishes:",
              "Work stretches:", "Post switches inside a work stretch:", "Penalty per rule:"]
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


# --- penalty per rule ---

def test_every_soft_rule_has_a_readable_label():
    """Every soft rule has a label for the summary, so a new rule can't be forgotten."""
    # Arrange
    # (nothing to arrange: compares two tables of the code)

    # Act
    labelled = set(RULE_LABELS)

    # Assert
    assert labelled == set(SOFT_RULE_NAMES)


def test_penalty_line_gives_each_rule_its_penalty_and_share_from_largest_to_smallest():
    """Each rule that is on with its label, penalty and share of the total, largest first."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    schedule = Schedule(assignments=set(), penalty=1440,
                        penalty_per_rule={"skill_score": 240, "fair_spread": 1200,
                                          "round_times": 0})

    # Act
    lines = summary_lines(problem, schedule)

    # Assert
    assert _line(lines, "Penalty per rule:") == (
        "Penalty per rule: work above fair share 1,200 (83%), skill score 240 (17%), "
        "start or end off the half hour 0 (0%).")


def test_penalty_line_leaves_out_the_shares_when_every_rule_costs_nothing():
    """With a total of 0 there is nothing to divide: only the penalties."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    schedule = Schedule(assignments=set(), penalty=0,
                        penalty_per_rule={"skill_score": 0, "event_wishes": 0})

    # Act
    lines = summary_lines(problem, schedule)

    # Assert
    assert _line(lines, "Penalty per rule:") == (
        "Penalty per rule: skill score 0, work during wished events 0.")


def test_penalty_line_says_none_without_soft_rules():
    """A schedule without soft rules (or made by hand) has no penalty per rule."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])

    # Act
    lines = summary_lines(problem, Schedule(assignments=set()))

    # Assert
    assert _line(lines, "Penalty per rule:") == "Penalty per rule: none."


def test_penalties_by_rule_go_from_largest_to_smallest_with_their_labels():
    """(label, penalty, unavoidable part) per rule that is on, the largest penalty first."""
    # Arrange
    # Tickets needs 1 person in 8 blocks: at least 1 work stretch, so 20 is unavoidable.
    problem = _problem([_volunteer("Mock Mane")])
    schedule = Schedule(assignments=set(),
                        penalty_per_rule={"round_times": 20, "fewer_stretches": 300,
                                          "preferred_max_stretch": 60})

    # Act
    penalties = penalties_by_rule(problem, schedule)

    # Assert
    assert penalties == [("number of work stretches", 300, 20),
                         ("work stretches longer than preferred", 60, 0),
                         ("start or end off the half hour", 20, 0)]


def test_penalties_by_rule_keep_label_order_between_equals():
    """Two rules with the same penalty are in the order of their labels."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")])
    schedule = Schedule(assignments=set(),
                        penalty_per_rule={"fair_spread": 0, "event_wishes": 0,
                                          "skill_score": 0})

    # Act
    penalties = penalties_by_rule(problem, schedule)

    # Assert
    assert penalties == [("skill score", 0, 0), ("work above fair share", 0, 0),
                         ("work during wished events", 0, 0)]


def test_unavoidable_stretch_penalty_is_the_minimum_number_of_stretches_times_the_weight():
    """30 blocks of demand with a maximum stretch of 12 blocks: at least 3 stretches x 20."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane")], demand_blocks=range(0, 30))
    schedule = Schedule(assignments=set(), penalty_per_rule={"fewer_stretches": 100})

    # Act
    penalties = penalties_by_rule(problem, schedule)

    # Assert
    assert penalties == [("number of work stretches", 100, 60)]


def test_penalty_line_gives_the_unavoidable_part_of_a_rule():
    """A rule with an unavoidable part says how much of its penalty can't be avoided."""
    # Arrange
    # Tickets needs 1 person in 8 blocks: at least 1 work stretch, so 20 is unavoidable.
    problem = _problem([_volunteer("Mock Mane")])
    schedule = Schedule(assignments=set(), penalty=400,
                        penalty_per_rule={"fewer_stretches": 300, "skill_score": 100})

    # Act
    lines = summary_lines(problem, schedule)

    # Assert
    assert _line(lines, "Penalty per rule:") == (
        "Penalty per rule: number of work stretches 300 (75%; at least 20 unavoidable), "
        "skill score 100 (25%).")


# --- hours_histogram (the chart of hours worked) ---

def test_hours_histogram_counts_the_volunteers_per_whole_hour():
    """One range per whole hour from 0 up to the longest, with how many worked that long."""
    # Arrange
    # Mock Mane 2 h, Testy Hooves 1 h, Dummy Dash 0 h.
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves"),
                        _volunteer("Dummy Dash")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 4))

    # Act
    histogram = hours_histogram(problem, Schedule(assignments=assignments))

    # Assert
    assert histogram == [("0-1", 1), ("1-2", 1), ("2-3", 1)]


def test_hours_histogram_puts_a_whole_hour_in_the_range_above_it():
    """Exactly 2 h is in "2-3" (the upper end is not included), 1.75 h in "1-2"."""
    # Arrange
    # Mock Mane 8 blocks (2 h), Testy Hooves 7 blocks (1.75 h).
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 8))
    _work(assignments, "Testy Hooves", "Infobooth", range(0, 7))

    # Act
    histogram = hours_histogram(problem, Schedule(assignments=assignments))

    # Assert
    assert histogram == [("0-1", 0), ("1-2", 1), ("2-3", 1)]


def test_hours_histogram_without_any_work_has_everyone_in_the_first_range():
    """Nobody works: one range, "0-1", with every volunteer in it."""
    # Arrange
    problem = _problem([_volunteer("Mock Mane"), _volunteer("Testy Hooves")])

    # Act
    histogram = hours_histogram(problem, Schedule(assignments=set()))

    # Assert
    assert histogram == [("0-1", 2)]


# --- team_averages (the chart of hours per team) ---

def _team_problem(team_colours: dict[str, str]) -> Problem:
    """Mock Mane and Testy Hooves in Ticketing, Dummy Dash in Infobooth, Sample Sparkle in
    no team; a fair share of 6 blocks (1.5 h) each.
    """
    volunteers = [_volunteer("Mock Mane", team="Ticketing"),
                  _volunteer("Testy Hooves", team="Ticketing"),
                  _volunteer("Dummy Dash", team="Infobooth"),
                  _volunteer("Sample Sparkle")]
    return _problem(volunteers, demand_blocks=range(0, 24), team_colours=team_colours)


def test_team_averages_give_the_average_hours_and_fair_share_in_the_order_of_the_teams_tab():
    """Per team the number of volunteers, the average hours and the average fair share."""
    # Arrange
    # Ticketing: Mock Mane 3 h, Testy Hooves 1 h (average 2 h); Infobooth: Dummy Dash 0 h;
    # no team: Sample Sparkle 2 h. The Teams tab lists Infobooth first.
    problem = _team_problem({"Infobooth": "D9EAD3", "Ticketing": "C9DAF8"})
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 12))
    _work(assignments, "Testy Hooves", "Tickets", range(12, 16))
    _work(assignments, "Sample Sparkle", "Tickets", range(16, 24))

    # Act
    averages = team_averages(problem, Schedule(assignments=assignments))

    # Assert
    assert averages == [("Infobooth", 1, 0.0, 1.5),
                        ("Ticketing", 2, 2.0, 1.5),
                        ("No team", 1, 2.0, 1.5)]


def test_team_averages_leave_out_a_team_without_volunteers():
    """A team on the Teams tab that nobody is in gets no entry."""
    # Arrange
    problem = _team_problem({"Security": "F4CCCC", "Ticketing": "C9DAF8",
                             "Infobooth": "D9EAD3"})

    # Act
    averages = team_averages(problem, Schedule(assignments=set()))

    # Assert
    teams = []
    for team, volunteers, hours, share in averages:
        teams.append(team)
    assert teams == ["Ticketing", "Infobooth", "No team"]


def test_team_averages_have_no_no_team_entry_when_everyone_has_a_team():
    """Without volunteers outside a team there is no "No team" entry."""
    # Arrange
    volunteers = [_volunteer("Mock Mane", team="Ticketing")]
    problem = _problem(volunteers, team_colours={"Ticketing": "C9DAF8"})

    # Act
    averages = team_averages(problem, Schedule(assignments=set()))

    # Assert
    assert averages == [("Ticketing", 1, 0.0, 2.0)]


# --- fair_share_differences (the chart of hours above or below the fair share) ---
# The fair share problem: everyone's share is 2 h.

def test_fair_share_differences_go_from_furthest_above_to_furthest_below():
    """Each volunteer's hours and fair share, sorted by how far above their share."""
    # Arrange
    # Mock Mane 1 h (-1 h), Testy Hooves 3.25 h (+1.25 h), Dummy Dash 1.75 h (-0.25 h).
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 4))
    _work(assignments, "Testy Hooves", "Tickets", range(4, 17))
    _work(assignments, "Dummy Dash", "Tickets", range(17, 24))

    # Act
    differences = fair_share_differences(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    assert differences == [("Testy Hooves", 3.25, 2.0),
                           ("Dummy Dash", 1.75, 2.0),
                           ("Mock Mane", 1.0, 2.0)]


def test_fair_share_differences_keep_name_order_between_equals():
    """Two volunteers equally far off their share are in name order."""
    # Arrange
    # Mock Mane 6 h (+4 h); Testy Hooves and Dummy Dash 0 h (-2 h each).
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", range(0, 24))

    # Act
    differences = fair_share_differences(_fair_share_problem(), Schedule(assignments=assignments))

    # Assert
    assert differences == [("Mock Mane", 6.0, 2.0),
                           ("Dummy Dash", 0.0, 2.0),
                           ("Testy Hooves", 0.0, 2.0)]


def test_fair_share_differences_sort_on_the_difference_not_on_the_hours():
    """Someone with fewer hours but further above their (smaller) share comes first."""
    # Arrange
    # Tickets needs 1 person on Friday blocks 0-7 and Saturday blocks 96-103: 16 blocks.
    # Mock Mane is there both days (share 11 blocks), Testy Hooves only on Friday (5).
    # Mock Mane works 11 blocks (exactly the share), Testy Hooves 7 blocks (2 above).
    demand = {}
    for block in [*range(0, 8), *range(96, 104)]:   # * unpacks each range into the list
        demand[("Tickets", block)] = 1
    friday_only = Volunteer(name="Testy Hooves", skills={"Tickets": 1},
                            available_blocks=set(range(0, 96)))
    problem = Problem(settings=RULES, volunteers=[_volunteer("Mock Mane"), friday_only],
                      posts=[Post("Tickets"), Post("Infobooth")], demand=demand)
    assignments = set()
    _work(assignments, "Mock Mane", "Tickets", [*range(1, 8), *range(96, 100)])
    _work(assignments, "Testy Hooves", "Tickets", range(0, 7))

    # Act
    differences = fair_share_differences(problem, Schedule(assignments=assignments))

    # Assert
    assert differences == [("Testy Hooves", 1.75, 1.25), ("Mock Mane", 2.75, 2.75)]
