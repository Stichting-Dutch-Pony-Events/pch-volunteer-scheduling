"""The hidden tab "Assignments" of the output workbook: schedule.assignments, one row each.

Not meant for people (the other tabs show the same schedule): a plain list the program can
read back in later, to start a new run from an earlier schedule. One row per (volunteer,
post, block): Nickname, Post, Day, Time. Day and Time instead of the block number, so a
row keeps its meaning when the Days on Settings change. The tab is hidden; in Excel it can
be shown again with right-click on a tab, Unhide.
"""
from openpyxl import Workbook

from scheduler.model import Problem, Schedule


def create_assignments_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the hidden tab "Assignments": a header, then one row per assignment, sorted."""
    raise NotImplementedError
