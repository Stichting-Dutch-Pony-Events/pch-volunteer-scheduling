"""Writes the schedule to an output workbook (.xlsx).

write_output is the table of contents: a new workbook, one create_<name>_sheet call per
tab, then save. Each tab has its own module in this folder.
"""
from pathlib import Path

from openpyxl import Workbook

from scheduler.model import Problem, Schedule
from scheduler.writing.sheet_assignments import create_assignments_sheet
from scheduler.writing.sheet_individual_schedules import create_individual_schedules_sheet
from scheduler.writing.sheet_post_schedule import create_post_schedule_sheet
from scheduler.writing.sheet_summary import create_summary_sheet
from scheduler.writing.sheet_ukpc_individual_schedules import (
    create_team_schedules_sheets, create_ukpc_individual_schedules_sheet)


def write_output(problem: Problem, schedule: Schedule, path: str | Path,
                 ukpc: bool = False) -> None:
    """Write the schedule to a new .xlsx workbook at path, overwriting an existing file.

    The table of contents of the output: a new workbook, one create_<name>_sheet call per
    tab, then save. The tabs: "Summary", "Post schedule", then "Individual schedules"; or,
    with ukpc = True (UK PonyCon style), "Individual schedules (UKPC)" and one "Team ..."
    tab per team instead; last the hidden "Assignments" (for the program, to read the
    schedule back in). The file opens on the Summary. A path that does not end in .xlsx is a
    ValueError.
    """
    # 1. Only .xlsx for now (like read_problem); other file types maybe later.
    if Path(path).suffix.lower() != ".xlsx":
        raise ValueError(f"Cannot write {path}: the output must be an .xlsx file.")

    # 2. A new workbook starts with an empty tab called "Sheet"; we don't need it.
    workbook = Workbook()
    workbook.remove(workbook.active)

    # 3. One line per tab, in the order of the tabs; Excel opens on the first one, the
    # Summary. Later tabs (e.g. "No double check") are added here.
    create_summary_sheet(workbook, problem, schedule)
    create_post_schedule_sheet(workbook, problem, schedule)

    # The individual schedules: the default style, or the UK PonyCon style with team tabs.
    if ukpc:
        create_ukpc_individual_schedules_sheet(workbook, problem, schedule)
        create_team_schedules_sheets(workbook, problem, schedule)
    else:
        create_individual_schedules_sheet(workbook, problem, schedule)

    # Last, hidden: every assignment as a row, for reading the schedule back in later.
    create_assignments_sheet(workbook, problem, schedule)

    # 4. Save. An existing file at path is overwritten without asking.
    workbook.save(path)
