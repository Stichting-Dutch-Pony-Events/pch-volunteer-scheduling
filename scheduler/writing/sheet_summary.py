"""The tab "Summary" of the output workbook: the summary lines and the search progress.

create_summary_sheet first, then the helpers it uses.
"""
from openpyxl import Workbook

from scheduler.model import Problem, Schedule


def create_summary_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the tab "Summary": a bold title, the summary lines (summary_lines) one per row,
    then the search progress: a bold "Search progress", a header row (Seconds, Penalty,
    Lowest possible penalty) and one row per SearchPoint, with a chart of both penalties
    over time to the right of the table. Without any progress (a schedule not made by the
    solver) one line says so instead, and there is no table or chart. A workbook that
    already has a "Summary" tab is a ValueError.
    """
    raise NotImplementedError
