"""Reads the input workbook (.xlsx) into a Problem the solver can work with.

read_problem is the table of contents: it checks the file and the tabs, calls one
reader per tab (each in its own module in this folder) and checks across tabs.
"""
import zipfile
from pathlib import Path

import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import Problem
from scheduler.reading.cells import find_post_columns
from scheduler.reading.demand import read_demand
from scheduler.reading.events import read_events
from scheduler.reading.fixed import read_fixed
from scheduler.reading.posts import read_posts
from scheduler.reading.settings import read_settings
from scheduler.reading.skills import read_skills
from scheduler.reading.teams import read_teams
from scheduler.reading.volunteers import read_volunteers
from scheduler.reading.wishes import read_wishes

# The tabs read_problem needs, and the ones it knows but does not read.
REQUIRED_TABS = ["Settings", "Volunteers", "Teams", "Posts", "Skills", "Events",
                 "Demand", "Wishes", "Fixed"]
TABS_NOT_USED_YET = ["ReadMe"]


def read_problem(path: str | Path) -> Problem:
    """Read the input workbook at path into a Problem the solver can work with.

    Checks the file (.xlsx, exists) and the tabs (Settings, Volunteers, Teams, Posts, Skills,
    Events, Demand, Wishes and Fixed are required; ReadMe is known and ignored; any other
    tab is an error), calls the tab readers, checks across tabs (every team on Volunteers is
    on Teams; every volunteer has a Skills row and every Skills row is a volunteer; every
    wish is by a volunteer and for an event on the Events tab, matching the nickname and the
    event code exactly; Posts, the Skills columns and the Demand columns name the same
    posts; every fixed shift is by a volunteer and at a post on the Posts tab, matching the
    nickname and the post exactly) and combines it all: each volunteer gets their skills
    and wishes, and the Problem gets the events and the fixed shifts.
    Raises WorkbookError for the first problem it finds.
    """
    # 1. The file: an .xlsx that exists and can be opened.
    path = Path(path)
    if path.suffix.lower() != ".xlsx":
        raise WorkbookError(f"{path.name}: the scheduler reads .xlsx files only. Save the "
                            f"workbook as Excel (.xlsx), e.g. File > Save As in LibreOffice.")
    if not path.exists():
        raise WorkbookError(f"{path.name}: file not found ({path}).")

    try:
        workbook = openpyxl.load_workbook(path)
    except zipfile.BadZipFile:
        # An .xlsx is a zip file inside, so a damaged one fails as "not a zip file".
        raise WorkbookError(f"{path.name}: not a readable .xlsx workbook (damaged, or another "
                            "file type renamed to .xlsx). "
                            "Save it again from Excel or LibreOffice.") from None

    # 2. The tabs: every required one, and nothing unknown.
    for tab in REQUIRED_TABS:
        if tab not in workbook.sheetnames:
            raise WorkbookError(f"{path.name}: no tab {tab!r}. The workbook needs the tabs "
                                f"{', '.join(REQUIRED_TABS)}.")
    for tab in workbook.sheetnames:
        if tab not in REQUIRED_TABS and tab not in TABS_NOT_USED_YET:
            raise WorkbookError(f"{path.name}: unknown tab {tab!r}.")

    # 3. Each tab on its own. Settings first: the other readers need the days.
    settings = read_settings(workbook["Settings"])
    volunteers = read_volunteers(workbook["Volunteers"], settings)
    team_colours = read_teams(workbook["Teams"])
    posts = read_posts(workbook["Posts"])
    skills = read_skills(workbook["Skills"])
    events = read_events(workbook["Events"], settings)
    demand = read_demand(workbook["Demand"], settings)
    wishes = read_wishes(workbook["Wishes"])
    fixed = read_fixed(workbook["Fixed"], settings)

    # 4. Across tabs: every team on Volunteers is on Teams (an empty team is fine)...
    for nickname, volunteer in volunteers.items():
        if volunteer.team != "" and volunteer.team not in team_colours:
            raise WorkbookError(f"Volunteers, {nickname}: the team {volunteer.team!r} is not on "
                                f"the Teams tab.")

    # ...the same volunteers on Volunteers and Skills...
    for nickname in volunteers:
        if nickname not in skills:
            raise WorkbookError(f"Skills: no row for {nickname} (from the Volunteers tab).")
    for nickname in skills:
        if nickname not in volunteers:
            raise WorkbookError(f"Skills: {nickname!r} is not on the Volunteers tab.")

    # ...every wish is by a volunteer and for an event that is on the Events tab...
    event_codes = []
    for event in events:
        event_codes.append(event.code)

    for nickname, volunteer_wishes in wishes.items():
        if nickname not in volunteers:
            raise WorkbookError(f"Wishes: {nickname!r} is not on the Volunteers tab.")
        for code in volunteer_wishes:
            if code not in event_codes:
                raise WorkbookError(f"Wishes, {nickname}: the event code {code} is "
                                    f"not on the Events tab.")

    # ...the same posts on Posts, Skills and Demand...
    post_names = []
    for post in posts:
        post_names.append(post.name)
    _check_same_posts(workbook["Skills"], ["Nickname", "Team", "Notes"], post_names)
    _check_same_posts(workbook["Demand"], ["Day", "Time", "Notes"], post_names)

    # ...and every fixed shift is by a known volunteer, at a known post.
    for fixed_shift in fixed:
        nickname = fixed_shift.volunteer_name
        if nickname not in volunteers:
            raise WorkbookError(f"Fixed: {nickname!r} is not on the Volunteers tab.")

        post = fixed_shift.post
        if post not in post_names:
            raise WorkbookError(f"Fixed, {nickname}: the post {post!r} is not on the Posts tab.")

    # 5. Combine: each volunteer gets their skills and wishes.
    for nickname, volunteer in volunteers.items():
        volunteer.skills = skills[nickname]
        volunteer.wishes = wishes.get(nickname, {})

    return Problem(volunteers=list(volunteers.values()),
                   posts=posts,
                   demand=demand,
                   settings=settings,
                   team_colours=team_colours,
                   events=events,
                   fixed_shifts=fixed)


def _check_same_posts(sheet: Worksheet, not_posts: list[str], post_names: list[str]) -> None:
    """Check that the post columns of this tab are exactly the posts on the Posts tab."""
    columns = find_post_columns(sheet, not_posts)
    for header in columns:
        if header not in post_names:
            raise WorkbookError(f"{sheet.title}: column {header!r} is not a post on the "
                                f"Posts tab.")
    for name in post_names:
        if name not in columns:
            raise WorkbookError(f"{sheet.title}: no column for the post {name!r} (from the "
                                f"Posts tab).")
