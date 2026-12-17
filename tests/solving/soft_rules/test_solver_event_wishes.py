from dataclasses import replace

import pytest
from ortools.sat.python import cp_model

from scheduler.model import (LIKE_TO_ATTEND, REALLY_WANT, Event, Post, Problem, Settings,
                             Volunteer, all_blocks)
from scheduler.solving.soft_rules import add_event_wishes_penalty
from scheduler.solving.solver import solve
from scheduler.solving.variables import Works, create_variables


# Passed explicitly instead of relying on the defaults in model.py, including the weights
# (penalty points per block worked during an event). Only the event wishes soft rule is
# switched on, so no other soft rule can change the outcome; the skill score weights are
# here for the test that switches both rules on.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"),
                 soft_rules=frozenset({"event_wishes"}),
                 weight_miss_really_want=100, weight_miss_like_to_attend=20,
                 weight_skill_score_1=6, weight_skill_score_2=2, weight_skill_score_3=0)

ALL_DAYS = all_blocks(RULES)

# Without an objective CP-SAT takes any valid schedule (tried: it picks the LAST volunteer in
# the list), so in every preference test the volunteer who should work is FIRST in the list.
# After implementing, check with a few seeds that these tests go red without the rule.

# The event most tests use: the first hour (blocks 0-3, so block_after_last is 4).
OPENING_CEREMONY = Event(code="OPN", name="Opening Ceremony", room="Mane Hall",
                         first_block=0, block_after_last=4)


def _make_volunteer(name: str, wishes: dict[str, int] | None = None, skill: int = 1,
                    available_blocks: set[int] | None = None) -> Volunteer:
    """A volunteer qualified for Tickets with this skill score.

    They are available the whole convention unless available_blocks says otherwise, and have
    no wishes unless wishes gives them (event code -> REALLY_WANT or LIKE_TO_ATTEND).
    """
    if wishes is None:
        wishes = {}
    if available_blocks is None:
        available_blocks = set(ALL_DAYS)    # a copy, so volunteers never share one set

    return Volunteer(name=name, skills={"Tickets": skill}, available_blocks=available_blocks,
                     wishes=wishes)


def _make_problem(volunteers: list[Volunteer], events: list[Event], people_needed: int = 1,
                  blocks: range = range(0, 8), settings: Settings = RULES) -> Problem:
    """A problem with one post, Tickets, that needs people_needed people in each of blocks.

    The default is 1 person for 2 hours (blocks 0-7), and the settings of this file.
    """
    demand = {}
    for block in blocks:
        demand[("Tickets", block)] = people_needed

    return Problem(settings=settings, volunteers=volunteers, posts=[Post("Tickets")],
                   events=events, demand=demand)


def _model_and_works(problem: Problem) -> tuple[cp_model.CpModel, Works]:
    """A new model with the solver's variables for this problem.

    For the tests that call add_event_wishes_penalty directly, without solving.
    """
    model = cp_model.CpModel()
    works = create_variables(model, problem)

    return (model, works)


# Behaviour, through solve().

@pytest.mark.parametrize("level", [REALLY_WANT, LIKE_TO_ATTEND])
def test_volunteer_who_wants_to_attend_does_not_work_during_the_event(level: int):
    """Of two qualified volunteers, the one with a wish for the event is spared during it."""
    # Arrange
    # Testy Hooves FIRST (no wish), Mock Mane with the wish; Tickets needs 1 person in
    # blocks 0-3 (1 hour), exactly the event (blocks 0-3). Expected: Testy Hooves works
    # every block. (Demand after the event would be free for Mock Mane to take.)
    volunteers = [_make_volunteer(name="Testy Hooves"),
                  _make_volunteer(name="Mock Mane", wishes={"OPN": level})]

    problem = _make_problem(volunteers=volunteers,
                            events=[OPENING_CEREMONY],
                            blocks=range(0, 4))

    expected = set()
    for block in range(0, 4):
        expected.add(("Testy Hooves", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


def test_volunteer_who_wants_to_attend_still_works_outside_the_event():
    """The rule moves the work during the event to someone else; it does not stop the wisher."""
    # Arrange
    # Mock Mane (the wisher, available all days) and Testy Hooves (available only in
    # blocks 4-7, the event). Tickets needs 1 person in blocks 0-11 (3 hours). Without the
    # rule Mock Mane could work all 12 blocks (exactly the maximum). Mock Mane goes LAST in
    # the list.
    volunteers = [_make_volunteer(name="Testy Hooves", available_blocks=set(range(4, 8))),
                  _make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT})]

    problem = _make_problem(volunteers=volunteers,
                            events=[replace(OPENING_CEREMONY, first_block=4, block_after_last=8)],
                            blocks=range(0, 12))

    expected = set()
    for block in [*range(0, 4), *range(8, 12)]:
        expected.add(("Mock Mane", "Tickets", block))
    for block in range(4, 8):
        expected.add(("Testy Hooves", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


def test_really_want_is_spared_before_like_to_attend():
    """With the same event wished by two volunteers, the one who only likes it works."""
    # Arrange
    # Testy Hooves (LIKE_TO_ATTEND) FIRST, Mock Mane (REALLY_WANT) second; Tickets
    # needs 1 person during the event (blocks 0-7).
    volunteers = [_make_volunteer(name="Testy Hooves", wishes={"OPN": LIKE_TO_ATTEND}),
                  _make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT})]

    problem = _make_problem(volunteers=volunteers,
                            events=[replace(OPENING_CEREMONY, first_block=0, block_after_last=8)])

    expected = set()
    for block in range(0, 8):
        expected.add(("Testy Hooves", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


def test_weights_come_from_the_settings():
    """With the two weights reversed, the volunteer who only likes the event is spared."""
    # Arrange
    # The same two volunteers as the test above, but Mock Mane FIRST; new settings with
    # replace(RULES, weight_miss_really_want=20, weight_miss_like_to_attend=100)
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT}),
                  _make_volunteer(name="Testy Hooves", wishes={"OPN": LIKE_TO_ATTEND})]

    new_settings = replace(RULES, weight_miss_really_want=20,
                           weight_miss_like_to_attend=100)

    problem = _make_problem(volunteers=volunteers,
                            events=[replace(OPENING_CEREMONY, first_block=0, block_after_last=8)],
                            settings=new_settings)

    expected = set()
    for block in range(0, 8):
        expected.add(("Mock Mane", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


def test_wish_gives_way_to_the_demand():
    """When the post needs two people during the event, both work although both want it."""
    # Arrange
    # Two volunteers with a wish for the same event (blocks 0-7), Tickets needs 2
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT}),
                  _make_volunteer(name="Testy Hooves", wishes={"OPN": LIKE_TO_ATTEND})]

    problem = _make_problem(volunteers=volunteers,
                            events=[replace(OPENING_CEREMONY, first_block=0, block_after_last=8)],
                            people_needed=2)

    expected = set()
    for block in range(0, 8):
        expected.add(("Mock Mane", "Tickets", block))
        expected.add(("Testy Hooves", "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


@pytest.mark.parametrize("like_weight, expected_worker", [(20, "Testy Hooves"),
                                                          (2, "Mock Mane")])
def test_weight_decides_between_the_wish_and_the_skill_score(like_weight: int,
                                                             expected_worker: str):
    """A high weight spares the wisher although their skill score is better; a low one not."""
    # Arrange
    # Mock Mane: skill score 3 (costs 0 per block) with a LIKE_TO_ATTEND wish for the event;
    # Testy Hooves: skill score 1 (6 per block), no wish. The event is blocks 0-3, so the
    # wish costs 4 x like_weight, and the lower skill score 4 x 6 = 24. The volunteer who
    # should work goes FIRST in the list.
    mock_mane = _make_volunteer(name="Mock Mane", wishes={"OPN": LIKE_TO_ATTEND}, skill=3)
    testy_hooves = _make_volunteer(name="Testy Hooves", skill=1)

    if expected_worker == "Testy Hooves":
        volunteers = [testy_hooves, mock_mane]
    else:
        volunteers = [mock_mane, testy_hooves]

    both_rules = replace(RULES, soft_rules=frozenset({"event_wishes", "skill_score"}),
                         weight_miss_like_to_attend=like_weight)

    problem = _make_problem(volunteers=volunteers,
                            events=[OPENING_CEREMONY],
                            blocks=range(0, 4),
                            settings=both_rules)

    expected = set()
    for block in range(0, 4):
        expected.add((expected_worker, "Tickets", block))

    # Act
    schedule = solve(problem)

    # Assert
    assert schedule.assignments == expected


# Counting wishes. Like in test_solver_round_times.py: one volunteer's work is fixed by hand
# and only this rule is added (no hard rules), so the lowest penalty CP-SAT can reach is
# exactly what the rule counts. Each case gives Mock Mane's wishes and the pieces he works
# as (post, first block, block after the last). Weights: 100 REALLY_WANT, 20 LIKE_TO_ATTEND.
# OPN = blocks 4-7, DRW = blocks 6-9, ENC (an encore of OPN) = blocks 4-7.
COUNTING_EVENTS = [Event(code="OPN", name="Opening ceremony", first_block=4, block_after_last=8),
                   Event(code="DRW", name="Drawing workshop", first_block=6, block_after_last=10),
                   Event(code="ENC", name="Encore", first_block=4, block_after_last=8)]

WISH_CASES = [({}, [("Tickets", 4, 8)], 0),                           # no wishes
              ({"OPN": REALLY_WANT}, [("Tickets", 4, 8)], 400),       # 4 blocks x 100
              ({"OPN": REALLY_WANT}, [("Tickets", 0, 4)], 0),         # works only before it
              ({"OPN": REALLY_WANT}, [("Tickets", 6, 10)], 200),      # works 2 of its blocks
              ({"OPN": LIKE_TO_ATTEND}, [("Tickets", 4, 8)], 80),     # 4 blocks x 20
              # Overlap: blocks 4-5 only OPN (100), 6-7 both (the higher, 100, not 120),
              # 8-9 only DRW (20): 200 + 200 + 40.
              ({"OPN": REALLY_WANT, "DRW": LIKE_TO_ATTEND}, [("Tickets", 4, 10)], 440),
              # Two events on the same blocks cost once: 4 blocks x 20, not x 40.
              ({"OPN": LIKE_TO_ATTEND, "ENC": LIKE_TO_ATTEND}, [("Tickets", 4, 8)], 80),
              # A switch of post inside the event does not matter: still per block.
              ({"OPN": REALLY_WANT}, [("Tickets", 4, 6), ("Infobooth", 6, 8)], 400)]


def _model_with_fixed_work(wishes: dict[str, int], pieces: list[tuple[str, int, int]]
                           ) -> tuple[cp_model.CpModel, Problem, Works]:
    """A model with only Mock Mane's variables, each fixed to 1 inside the pieces, else 0."""
    demand = {}
    for block in range(0, 16):
        demand[("Tickets", block)] = 1
        demand[("Infobooth", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane",
                                            skills={"Tickets": 1, "Infobooth": 1},
                                            available_blocks=ALL_DAYS, wishes=wishes)],
                      posts=[Post("Tickets"), Post("Infobooth")],
                      demand=demand, settings=RULES, events=COUNTING_EVENTS)
    model = cp_model.CpModel()
    works = create_variables(model, problem)

    # Fix every variable by hand: 1 for the (post, block) pairs in the pieces, 0 for all
    # others. CP-SAT then has no choice left about the work.
    worked = set()
    for (post, first_block, block_after_last) in pieces:
        for block in range(first_block, block_after_last):
            worked.add((post, block))

    for (volunteer_name, post, block), variable in works.items():
        if (post, block) in worked:
            model.add(variable == 1)
        else:
            model.add(variable == 0)

    return (model, problem, works)


@pytest.mark.parametrize("wishes, pieces, expected_penalty", WISH_CASES)
def test_each_block_worked_during_a_wished_event_costs_the_weight(
        wishes: dict[str, int], pieces: list[tuple[str, int, int]], expected_penalty: int):
    """Working during a wished event costs the weight per block; overlapping wishes cost the
    highest weight once."""
    # Arrange
    model, problem, works = _model_with_fixed_work(wishes=wishes, pieces=pieces)
    penalties = add_event_wishes_penalty(model, problem, works)
    model.minimize(cp_model.LinearExpr.sum(penalties))
    solver = cp_model.CpSolver()

    # Act
    solver.solve(model)

    # Assert
    assert solver.objective_value == expected_penalty


# Switching the rule on and off, and the terms it returns. The rule is called directly (no
# solving needed); the tests above show that solve() uses it.

def test_event_wishes_penalty_that_is_off_returns_nothing():
    """With the event wishes rule switched off, add_event_wishes_penalty returns no terms."""
    # Arrange
    # Same wish and event as a rule that is on would count, but no soft rule switched on.
    no_rules = replace(RULES, soft_rules=frozenset())
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT})]
    problem = _make_problem(volunteers=volunteers,
                            events=[OPENING_CEREMONY],
                            settings=no_rules)
    model, works = _model_and_works(problem)

    # Act
    penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    assert penalties == []


def test_event_wishes_penalty_gives_a_term_for_each_block_they_could_work():
    """Only blocks where the volunteer has a variable give a term (the rest is impossible)."""
    # Arrange
    # The event is blocks 4-7, but Mock Mane can only work blocks 0-5: so only blocks 4 and
    # 5 have a variable (and a term).
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT},
                                  available_blocks=set(range(0, 6)))]
    problem = _make_problem(volunteers=volunteers,
                            events=[replace(OPENING_CEREMONY, first_block=4,
                                            block_after_last=8)])
    model, works = _model_and_works(problem)

    # Act
    penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    assert len(penalties) == 2


def test_event_wishes_penalty_with_weight_zero_returns_nothing():
    """A wish whose weight is 0 costs nothing, so it gives no terms."""
    # Arrange
    free_settings = replace(RULES, weight_miss_really_want=0)
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"OPN": REALLY_WANT})]
    problem = _make_problem(volunteers=volunteers,
                            events=[OPENING_CEREMONY],
                            settings=free_settings)
    model, works = _model_and_works(problem)

    # Act
    penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    assert penalties == []


def test_volunteer_without_wishes_gives_no_terms():
    """A volunteer who has no wishes adds nothing, even when events exist."""
    # Arrange
    volunteers = [_make_volunteer(name="Mock Mane")]
    problem = _make_problem(volunteers=volunteers, events=[OPENING_CEREMONY])
    model, works = _model_and_works(problem)

    # Act
    penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    assert penalties == []


def test_wish_for_an_event_that_is_not_in_the_problem_raises_value_error():
    """A wish for an event code that is not in problem.events is an error naming the code."""
    # Arrange
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"XYZ": REALLY_WANT})]
    problem = _make_problem(volunteers=volunteers, events=[])
    model, works = _model_and_works(problem)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="XYZ"):
        add_event_wishes_penalty(model, problem, works)


def test_wish_for_an_unknown_event_raises_value_error_even_when_both_weights_are_zero():
    """The unknown event code is still an error when the wishes cost nothing (both weights 0)."""
    # Arrange
    free_settings = replace(RULES, weight_miss_really_want=0, weight_miss_like_to_attend=0)
    volunteers = [_make_volunteer(name="Mock Mane", wishes={"XYZ": REALLY_WANT})]
    problem = _make_problem(volunteers=volunteers, events=[], settings=free_settings)
    model, works = _model_and_works(problem)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="XYZ"):
        add_event_wishes_penalty(model, problem, works)
