"""Tests that solve() calls every rule.

A rule that is written but not called in solve() would silently do nothing; these tests
find every rule by its name and check that solve() calls it.
"""
import pytest
from ortools.sat.python import cp_model

from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving import hard_rules, soft_rules
from scheduler.solving.solver import solve
from scheduler.solving.variables import Works

# The names of all hard rules: every function in hard_rules.py named add_..._rule.
HARD_RULE_NAMES = []
for name in dir(hard_rules):
    if name.startswith("add_") and name.endswith("_rule"):
        HARD_RULE_NAMES.append(name)

# The names of all soft rules: every function in soft_rules.py named add_..._penalty.
SOFT_RULE_NAMES = []
for name in dir(soft_rules):
    if name.startswith("add_") and name.endswith("_penalty"):
        SOFT_RULE_NAMES.append(name)

RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


def _one_hour_at_tickets() -> Problem:
    """Mock Mane, qualified for Tickets, which needs 1 person on Friday 06:00-07:00.

    The problem itself doesn't matter for these tests, as long as solve() runs.
    """
    demand = {}
    for block in range(4):
        demand[("Tickets", block)] = 1
    return Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                         available_blocks=all_blocks(RULES))],
                   posts=[Post("Tickets")],
                   demand=demand,
                   settings=RULES)


# Why these tests: if the filter above found nothing, the parametrized tests below would get an
# empty list, and pytest would only report it as skipped instead of failing.
def test_hard_rules_are_found_by_their_names():
    """The list of hard rules is found from the function names in hard_rules.py."""
    # Arrange
    # (Nothing to arrange: HARD_RULE_NAMES is made when pytest imports this file.)

    # Act
    # (Nothing to do: the list is already made.)

    # Assert
    assert "add_demand_rule" in HARD_RULE_NAMES


def test_soft_rules_are_found_by_their_names():
    """The list of soft rules is found from the function names in soft_rules.py."""
    # Arrange
    # (Nothing to arrange: SOFT_RULE_NAMES is made when pytest imports this file.)

    # Act
    # (Nothing to do: the list is already made.)

    # Assert
    assert "add_skill_score_penalty" in SOFT_RULE_NAMES


@pytest.mark.parametrize("rule_name", HARD_RULE_NAMES)
def test_solve_uses_every_hard_rule_once(rule_name: str, monkeypatch: pytest.MonkeyPatch):
    """Every rule in hard_rules.py is called exactly once by solve()."""
    # Arrange
    real_rule = getattr(hard_rules, rule_name)
    calls = []

    def recording_rule(model: cp_model.CpModel, problem: Problem, works: Works) -> None:
        calls.append(rule_name)             # note that solve() called it
        real_rule(model, problem, works)    # and still do the real work

    monkeypatch.setattr(hard_rules, rule_name, recording_rule)

    problem = _one_hour_at_tickets()

    # Act
    solve(problem)

    # Assert
    assert calls == [rule_name]


@pytest.mark.parametrize("rule_name", SOFT_RULE_NAMES)
def test_solve_uses_every_soft_rule_once(rule_name: str, monkeypatch: pytest.MonkeyPatch):
    """Every rule in soft_rules.py is called exactly once by solve()."""
    # Arrange
    real_rule = getattr(soft_rules, rule_name)
    calls = []

    def recording_penalty(model: cp_model.CpModel, problem: Problem,
                          works: Works) -> list[cp_model.LinearExpr]:
        calls.append(rule_name)                    # note that solve() called it
        return real_rule(model, problem, works)    # and still do the real work

    monkeypatch.setattr(soft_rules, rule_name, recording_penalty)

    problem = _one_hour_at_tickets()

    # Act
    solve(problem)

    # Assert
    assert calls == [rule_name]
