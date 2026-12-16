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


# Behaviour, through solve().

@pytest.mark.parametrize("level", [REALLY_WANT, LIKE_TO_ATTEND])
def test_volunteer_who_wants_to_attend_does_not_work_during_the_event(level: int):
    """Of two qualified volunteers, the one with a wish for the event is spared during it."""
    # Arrange
    # Idea: Testy Hooves FIRST (no wish), Mock Mane with the wish; Tickets needs 1 person in
    # blocks 0-7 (2 hours); the event is blocks 0-3. Expected: Testy Hooves works every block.

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: the assignments equal the expected set (build it with a loop over range(0, 8))
    pytest.skip("not written yet")


def test_volunteer_who_wants_to_attend_still_works_outside_the_event():
    """The rule moves the work during the event to someone else; it does not stop the wisher."""
    # Arrange
    # Idea: Mock Mane (the wisher, available all days) and Testy Hooves (available only in
    # blocks 4-7, the event). Tickets needs 1 person in blocks 0-11 (3 hours). Without the
    # rule Mock Mane could work all 12 blocks (exactly the maximum). Mock Mane goes LAST in
    # the list.

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: Testy Hooves works blocks 4-7, Mock Mane works blocks 0-3 and 8-11
    # (use [*range(0, 4), *range(8, 12)], like the other tests)
    pytest.skip("not written yet")


def test_really_want_is_spared_before_like_to_attend():
    """With the same event wished by two volunteers, the one who only likes it works."""
    # Arrange
    # Idea: Testy Hooves (LIKE_TO_ATTEND) FIRST, Mock Mane (REALLY_WANT) second; Tickets
    # needs 1 person during the event (blocks 0-7).

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: Testy Hooves works every block
    pytest.skip("not written yet")


def test_weights_come_from_the_settings():
    """With the two weights reversed, the volunteer who only likes the event is spared."""
    # Arrange
    # Idea: the same two volunteers as the test above, but Mock Mane FIRST; new settings with
    # replace(RULES, weight_miss_really_want=20, weight_miss_like_to_attend=100)

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: Mock Mane works every block
    pytest.skip("not written yet")


def test_wish_gives_way_to_the_demand():
    """When the post needs two people during the event, both work although both want it."""
    # Arrange
    # Idea: two volunteers with a wish for the same event (blocks 0-7), Tickets needs 2

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: for each block of range(0, 8), two people at Tickets
    pytest.skip("not written yet")


@pytest.mark.parametrize("like_weight, expected_worker", [(20, "Testy Hooves"),
                                                          (2, "Mock Mane")])
def test_weight_decides_between_the_wish_and_the_skill_score(like_weight: int,
                                                             expected_worker: str):
    """A high weight spares the wisher although their skill score is better; a low one not."""
    # Arrange
    # Idea: both rules on (replace(RULES, soft_rules=frozenset({"event_wishes",
    # "skill_score"}), weight_miss_like_to_attend=like_weight)). Mock Mane: skill score 3
    # (costs 0 per block) with a LIKE_TO_ATTEND wish; Testy Hooves: skill score 1 (6 per
    # block), no wish. Expected worker goes FIRST in the list in both cases.

    # Act
    # Idea: schedule = solve(problem)

    # Assert
    # Idea: expected_worker works every block of the event
    pytest.skip("not written yet")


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
    # Idea: model, problem, works = _model_with_fixed_work(wishes, pieces); the penalties from
    # add_event_wishes_penalty; model.minimize(cp_model.LinearExpr.sum(penalties)); a CpSolver

    # Act
    # Idea: solver.solve(model)

    # Assert
    # Idea: solver.objective_value == expected_penalty
    pytest.skip("not written yet")


# Switching the rule on and off, and the terms it returns. The rule is called directly (no
# solving needed); the tests above show that solve() uses it.

def test_event_wishes_penalty_that_is_off_returns_nothing():
    """With the event wishes rule switched off, add_event_wishes_penalty returns no terms."""
    # Arrange
    # Idea: replace(RULES, soft_rules=frozenset()); Mock Mane with a wish and the event

    # Act
    # Idea: penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    # Idea: penalties == []
    pytest.skip("not written yet")


def test_event_wishes_penalty_gives_a_term_for_each_block_they_could_work():
    """Only blocks where the volunteer has a variable give a term (the rest is impossible)."""
    # Arrange
    # Idea: event on blocks 4-7, Mock Mane available only in blocks 0-5 (set(range(0, 6))),
    # Tickets needs 1 person in blocks 0-7, a REALLY_WANT wish for the event

    # Act
    # Idea: penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    # Idea: len(penalties) == 2 (blocks 4 and 5)
    pytest.skip("not written yet")


def test_event_wishes_penalty_with_weight_zero_returns_nothing():
    """A wish whose weight is 0 costs nothing, so it gives no terms."""
    # Arrange
    # Idea: replace(RULES, weight_miss_really_want=0); a REALLY_WANT wish only

    # Act
    # Idea: penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    # Idea: penalties == []
    pytest.skip("not written yet")


def test_volunteer_without_wishes_gives_no_terms():
    """A volunteer who has no wishes adds nothing, even when events exist."""
    # Arrange
    # Idea: Mock Mane without wishes, one event in problem.events

    # Act
    # Idea: penalties = add_event_wishes_penalty(model, problem, works)

    # Assert
    # Idea: penalties == []
    pytest.skip("not written yet")


def test_wish_for_an_event_that_is_not_in_the_problem_raises_value_error():
    """A wish for an event code that is not in problem.events is an error naming the code."""
    # Arrange
    # Idea: Mock Mane with the wish {"XYZ": REALLY_WANT}, problem.events = []

    # Act
    # (Act and Assert on the same line)

    # Assert
    # Idea: pytest.raises(ValueError, match="XYZ") around add_event_wishes_penalty(...)
    pytest.skip("not written yet")
