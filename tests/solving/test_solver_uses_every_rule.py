"""Tests that solve() calls every rule.

A rule that is written but not called in solve() would silently do nothing; these tests
find every rule by its name and check that solve() calls it.
"""
import pytest
from ortools.sat.python import cp_model

from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks
from scheduler.solving import hard_rules
from scheduler.solving.solver import solve
from scheduler.solving.variables import Works

# The names of all hard rules: every function in hard_rules.py named add_..._rule.
HARD_RULE_NAMES = []
for name in dir(hard_rules):
    if name.startswith("add_") and name.endswith("_rule"):
        HARD_RULE_NAMES.append(name)

RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


# Why this test: if the filter above found nothing, the parametrized test below would get an
# empty list, and pytest would only report it as skipped instead of failing.
def test_hard_rules_are_found_by_their_names():
    """The list of hard rules is found from the function names in hard_rules.py."""
    # Arrange
    # (Nothing to arrange: HARD_RULE_NAMES is made when pytest imports this file.)

    # Act
    # (Nothing to do: the list is already made.)

    # Assert
    assert "add_demand_rule" in HARD_RULE_NAMES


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

    demand = {}
    for block in range(4):
        demand[("Tickets", block)] = 1

    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Tickets": 1},
                                            available_blocks=all_blocks(RULES))],
                      posts=[Post("Tickets")],
                      demand=demand,
                      settings=RULES)

    # Act
    solve(problem)

    # Assert
    assert calls == [rule_name]
