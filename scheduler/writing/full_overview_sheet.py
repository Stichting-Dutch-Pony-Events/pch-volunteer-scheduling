"""The tab "Full overview" of the output workbook: one row per volunteer, one column per 15 min.

Inspired by the "Full Overview" sheet of UK PonyCon 2026: every volunteer's whole weekend
on one row, the days side by side, each shift a coloured run of cells with the post and
its times. create_full_overview_sheet first, then the plain helpers it uses (tested
without writing a file), then the private helpers that write cells.
"""
from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.model import (BLOCKS_PER_DAY, MINUTES_PER_BLOCK, Post, Problem, Schedule,
                             Settings, Volunteer, day_and_time_of, end_time_of)

# The layout of the tab: row 1 = the day above every whole hour, row 2 = "Name" and the
# times, one row per volunteer from row 3; column A = the names, the first day's quarter
# hours from column B, one separator column between two days.
TAB_NAME = "Full overview"
# A team tab is called "Team <team>"; Excel allows at most 31 characters in a tab name and
# none of the characters in FORBIDDEN_IN_TAB_NAMES.
TEAM_TAB_PREFIX = "Team "
MAX_TAB_NAME_LENGTH = 31
FORBIDDEN_IN_TAB_NAMES = "[]:*?/\\"
FIRST_ROW = 3
NAME_COLUMN = 1
FIRST_BLOCK_COLUMN = 2

BLOCKS_PER_HOUR = 60 // MINUTES_PER_BLOCK   # 4 quarter hours

# A free cell when the volunteer can't work then (the same grey as Individual schedules).
GREY = "D9D9D9"
# Borrowed from UKPC: the black day separator and header band, the dark red hour lines,
# the light orange behind the whole hours in the time row.
BLACK = "000000"
WHITE = "FFFFFF"
HOUR_LINE = "660000"
HOUR_FILL = "FCE5CD"
# Borrowed from UKPC: the task colours of its Full Overview, given in turn to the post
# groups and teams that have no colour of their own (see post_colours, team_colours).
PALETTE = ["B4A7D6", "EA9999", "A4C2F4", "B6D7A8", "D0E0E3", "D5A6BD", "FBE69C", "A2C4C9",
           "F9CB9C"]

# Sizes (checked by rendering the tab to a picture): a shift's text is two or three lines
# (post, maybe a detail, times), up to four when a narrow shift wraps, hence 45 points; a
# shift of at most SHORT_SHIFT_BLOCKS blocks is narrow, so it gets a smaller font.
ROW_HEIGHT = 45
BLOCK_COLUMN_WIDTH = 5.6
NAME_COLUMN_WIDTH = 20
SEPARATOR_COLUMN_WIDTH = 1.5
FONT_SIZE = 9
SMALL_FONT_SIZE = 7
HEADER_FONT_SIZE = 8
SHORT_SHIFT_BLOCKS = 3

THIN = Side(style="thin")
HOUR_SIDE = Side(style="medium", color=HOUR_LINE)


def create_full_overview_sheet(workbook: Workbook, problem: Problem,
                               schedule: Schedule) -> None:
    """Add the tab "Full overview" to the workbook: one row per volunteer, a column per block.

    Row 1 has the day name above every whole hour (white on black), row 2 "Name" in A2 and
    the time of every column. Column A has one volunteer per row from row 3, A-Z: the
    nickname in bold and the team on a second line, in the team's colour. Then per day
    (overview_days) one column per block, with a thick line before every whole hour and
    a black separator column between two days. Each shift (split at the day boundary,
    split_at_day_boundaries) is a run of cells in its post's colour with an outside border
    and shift_text centred across it (no merged cells). A free cell is white when
    block_is_white, grey otherwise. Panes frozen at B3. A workbook that already has the
    tab is a ValueError.
    """
    debug_print("create_full_overview_sheet: creating tab Full overview")

    # 1. Guard against a second tab (create_sheet would silently call it "Full overview1").
    if TAB_NAME in workbook.sheetnames:
        raise ValueError(f"The workbook already has a '{TAB_NAME}' tab.")
    sheet: Worksheet = workbook.create_sheet(TAB_NAME)

    # 2. Everything else: the same for a team tab, only with fewer volunteers.
    _write_overview(sheet, problem, schedule, problem.volunteers)


def create_team_overview_sheets(workbook: Workbook, problem: Problem,
                                schedule: Schedule) -> None:
    """Add one tab per team: the Full overview of only that team's volunteers.

    Only teams with volunteers get a tab, named team_tab_name(team), in the order of the
    Teams tab (problem.team_colours); a team that is not there comes after those, A-Z.
    Volunteers without a team are only on the Full overview. Every team tab has the same
    columns as the Full overview. A tab name that is already in the workbook is a
    ValueError.
    """
    debug_print("create_team_overview_sheets: creating one tab per team")

    # 1. The teams in tab order: first those on the Teams tab, then any other team of a
    #    volunteer, A-Z. Only teams with volunteers.
    teams = []
    for team in problem.team_colours:
        teams.append(team)
    for volunteer in sorted(problem.volunteers, key=lambda volunteer: volunteer.team):
        if volunteer.team != "" and volunteer.team not in teams:
            teams.append(volunteer.team)

    # 2. One tab per team with that team's volunteers (the others are left out).
    for team in teams:
        volunteers = []
        for volunteer in problem.volunteers:
            if volunteer.team == team:
                volunteers.append(volunteer)
        if not volunteers:
            continue

        tab_name = team_tab_name(team)
        if tab_name in workbook.sheetnames:
            raise ValueError(f"The workbook already has a '{tab_name}' tab.")
        sheet: Worksheet = workbook.create_sheet(tab_name)
        _write_overview(sheet, problem, schedule, volunteers)


def team_tab_name(team: str) -> str:
    """The name of a team's tab: "Team <team>", cut to MAX_TAB_NAME_LENGTH characters.

    Every character Excel forbids in a tab name (FORBIDDEN_IN_TAB_NAMES) becomes "-".
    """
    name = TEAM_TAB_PREFIX + team
    for character in FORBIDDEN_IN_TAB_NAMES:
        name = name.replace(character, "-")
    return name[:MAX_TAB_NAME_LENGTH]


def _write_overview(sheet: Worksheet, problem: Problem, schedule: Schedule,
                    volunteers: list[Volunteer]) -> None:
    """Fill an empty sheet with the overview of these volunteers (see
    create_full_overview_sheet for the layout). The columns follow the demand of the
    whole problem, so every overview tab has the same columns.
    """
    # 1. The columns: per day its blocks, one separator column between two days.
    column_of_block = {}      # block -> column number on the sheet
    separator_columns = []
    column = FIRST_BLOCK_COLUMN
    for day_index, (day, blocks) in enumerate(overview_days(problem)):
        if day_index > 0:
            separator_columns.append(column)
            column = column + 1
        for block in blocks:
            column_of_block[block] = column
            column = column + 1

    # 2. The volunteers A-Z, one row each from FIRST_ROW.
    volunteers = sorted(volunteers, key=lambda volunteer: volunteer.name)
    last_row = FIRST_ROW + len(volunteers) - 1

    # 3. The two header rows and the column widths.
    _write_header(sheet, problem.settings, column_of_block)
    for separator_column in separator_columns:
        _write_separator(sheet, separator_column, last_row)

    # 4. One row per volunteer: the name cell, the free cells, then the shifts on top.
    colour_of_post = post_colours(problem)
    colour_of_team = team_colours(problem)

    row = FIRST_ROW
    for volunteer in volunteers:
        sheet.row_dimensions[row].height = ROW_HEIGHT
        _write_name_cell(sheet, row, volunteer, colour_of_team)

        for block, block_column in column_of_block.items():
            cell = sheet.cell(row=row, column=block_column)
            if not block_is_white(volunteer, block, problem):
                cell.fill = _fill(GREY)
            if block % BLOCKS_PER_HOUR == 0:
                cell.border = Border(left=HOUR_SIDE)

        for post, first_block, block_after_last in schedule.shifts_of(volunteer.name):
            text = shift_text(post, first_block, block_after_last, problem.settings)
            for piece_start, piece_end in split_at_day_boundaries(first_block,
                                                                  block_after_last):
                _write_shift(sheet, row, column_of_block, piece_start, piece_end, text,
                             colour_of_post.get(post, ""))
        row = row + 1

    # 5. Keep the names and the header rows in view while scrolling.
    sheet.freeze_panes = "B3"


def overview_days(problem: Problem) -> list[tuple[str, list[int]]]:
    """Per day with demand, in day order: its name and the blocks that get a column.

    The blocks run from the whole hour at or before the day's first demand up to the end of
    the hour of its last demand (gaps in the demand included), so every day starts on a
    whole hour. A day without demand is left out.
    """
    # 1. The first and last block with demand on each convention day (by day number).
    first_block_of_day = {}
    last_block_of_day = {}
    for post, block in problem.demand:
        day_number = block // BLOCKS_PER_DAY
        if day_number not in first_block_of_day or block < first_block_of_day[day_number]:
            first_block_of_day[day_number] = block
        if day_number not in last_block_of_day or block > last_block_of_day[day_number]:
            last_block_of_day[day_number] = block

    # 2. Widen each day to whole hours. A day starts at 06:00, a whole hour, so rounding
    #    down to the hour or up to its end never leaves the day.
    days = []
    for day_number in sorted(first_block_of_day):
        first = first_block_of_day[day_number]
        last = last_block_of_day[day_number]
        first_of_hour = first - first % BLOCKS_PER_HOUR
        last_of_hour = last - last % BLOCKS_PER_HOUR + BLOCKS_PER_HOUR - 1
        blocks = list(range(first_of_hour, last_of_hour + 1))
        days.append((problem.settings.days[day_number], blocks))
    return days


def shift_text(post: str, first_block: int, block_after_last: int, settings: Settings) -> str:
    """The text of a shift: the post, then the times on a second line ("Tickets\\n14:00-16:00").

    A post named "post - detail" gets the detail on a line of its own (only the first " - "
    is broken), like UKPC's post / detail / times. A shift that runs to the very end of the
    convention ends at "06:00" (end_time_of).
    """
    _, start_time = day_and_time_of(first_block, settings)
    end_time = end_time_of(block_after_last, settings)
    # The 1 in replace: only the first " - " becomes a new line.
    post_lines = post.replace(" - ", "\n", 1)
    return f"{post_lines}\n{start_time}-{end_time}"


def block_is_white(volunteer: Volunteer, block: int, problem: Problem) -> bool:
    """Whether a free cell of this volunteer at this block is white (else grey).

    White when the volunteer is available at the block and some post (any post) has demand
    then; grey otherwise.
    """
    # Availability first: it is one set lookup, so most grey cells are found quickly.
    if block not in volunteer.available_blocks:
        return False

    # Some post has demand then (the convention is on). A lookup per post instead of a loop
    # over all of problem.demand, which is much bigger on real data.
    for post in problem.posts:
        if problem.demand.get((post.name, block), 0) > 0:
            return True
    return False


def post_colours(problem: Problem) -> dict[str, str]:
    """The colour of every post on this tab: its own colour, else one from PALETTE.

    A post without a colour gets the palette colour of its group, so a group's posts look
    alike; a post without a group counts as a group of its own. The groups that need a
    colour get the palette colours in the order of the Posts tab, starting again at the
    first colour after the last one.
    """
    # 1. The groups that need a palette colour, in the order of the Posts tab. A post without
    #    a group stands for itself (its name is its "group").
    groups_without_colour = []
    for post in problem.posts:
        group = _colour_group(post)
        if post.colour == "" and group not in groups_without_colour:
            groups_without_colour.append(group)

    # 2. Every post: its own colour, or the palette colour of its group. The % starts again
    #    at the first palette colour after the last one.
    colours = {}
    for post in problem.posts:
        if post.colour != "":
            colours[post.name] = post.colour
        else:
            index = groups_without_colour.index(_colour_group(post))
            colours[post.name] = PALETTE[index % len(PALETTE)]
    return colours


def team_colours(problem: Problem) -> dict[str, str]:
    """The colour of every team on this tab: its own colour, else one from PALETTE.

    The teams are those of problem.team_colours (in that order); the teams without a colour
    get the palette colours in turn, starting again after the last one.
    """
    colours = {}
    teams_given_a_palette_colour = 0
    for team, colour in problem.team_colours.items():
        if colour != "":
            colours[team] = colour
        else:
            colours[team] = PALETTE[teams_given_a_palette_colour % len(PALETTE)]
            teams_given_a_palette_colour = teams_given_a_palette_colour + 1
    return colours


def split_at_day_boundaries(first_block: int, block_after_last: int) -> list[tuple[int, int]]:
    """A shift as (first_block, block_after_last) pieces, one per convention day, in order.

    A shift within one day stays one piece; a shift across 06:00 becomes two pieces.
    """
    pieces = []
    start = first_block
    while start < block_after_last:
        # The first block of the next convention day: the piece may not run past it.
        start_of_next_day = (start // BLOCKS_PER_DAY + 1) * BLOCKS_PER_DAY
        end = min(block_after_last, start_of_next_day)
        pieces.append((start, end))
        start = end
    return pieces


def _write_header(sheet: Worksheet, settings: Settings, column_of_block: dict[int, int]) -> None:
    """Write rows 1 and 2 and set the column widths.

    Row 1: the day above every whole hour, white bold italic on black (borrowed from UKPC);
    row 2: "Name" in A2 and the time of every block column, whole hours bold on light
    orange with a thick line on their left.
    """
    sheet.cell(row=1, column=NAME_COLUMN).fill = _fill(BLACK)
    name_header = sheet.cell(row=2, column=NAME_COLUMN, value="Name")
    name_header.font = Font(b=True)
    sheet.column_dimensions[get_column_letter(NAME_COLUMN)].width = NAME_COLUMN_WIDTH

    for block, column in column_of_block.items():
        day, time = day_and_time_of(block, settings)
        whole_hour = block % BLOCKS_PER_HOUR == 0

        day_cell = sheet.cell(row=1, column=column)
        day_cell.fill = _fill(BLACK)
        if whole_hour:
            day_cell.value = day
            day_cell.font = Font(b=True, i=True, color=WHITE, sz=HEADER_FONT_SIZE)

        time_cell = sheet.cell(row=2, column=column, value=time)
        time_cell.alignment = Alignment(horizontal="center")
        if whole_hour:
            time_cell.font = Font(b=True, sz=HEADER_FONT_SIZE)
            time_cell.fill = _fill(HOUR_FILL)
            time_cell.border = Border(left=HOUR_SIDE)
        else:
            time_cell.font = Font(sz=HEADER_FONT_SIZE)

        sheet.column_dimensions[get_column_letter(column)].width = BLOCK_COLUMN_WIDTH


def _write_separator(sheet: Worksheet, column: int, last_row: int) -> None:
    """Make one narrow column black from row 1 down to the last volunteer: a day separator."""
    for row in range(1, last_row + 1):
        sheet.cell(row=row, column=column).fill = _fill(BLACK)
    sheet.column_dimensions[get_column_letter(column)].width = SEPARATOR_COLUMN_WIDTH


def _write_name_cell(sheet: Worksheet, row: int, volunteer: Volunteer,
                     colour_of_team: dict[str, str]) -> None:
    """The nickname in bold, the team in brackets on a second line, in the team's colour."""
    pieces = [TextBlock(InlineFont(b=True), volunteer.name)]
    if volunteer.team != "":
        pieces.append(f"\n({volunteer.team})")
    cell = sheet.cell(row=row, column=NAME_COLUMN, value=CellRichText(pieces))
    cell.alignment = Alignment(vertical="center", wrap_text=True)
    cell.font = Font(sz=FONT_SIZE)
    if volunteer.team != "":
        cell.fill = _fill(colour_of_team.get(volunteer.team, ""))


def _write_shift(sheet: Worksheet, row: int, column_of_block: dict[int, int], first_block: int,
                 block_after_last: int, text: str, colour: str) -> None:
    """Draw one shift (or one day's piece of it) as a run of cells on the volunteer's row.

    The text goes in the first cell only, centred across the whole run with
    "centerContinuous" (Excel's "Center Across Selection"; looks like a merged cell without
    merging). Every cell gets the post's colour and the top and bottom border; the first
    also the left one, the last the right one.
    """
    size = FONT_SIZE
    if block_after_last - first_block <= SHORT_SHIFT_BLOCKS:
        size = SMALL_FONT_SIZE

    for block in range(first_block, block_after_last):
        cell = sheet.cell(row=row, column=column_of_block[block])
        if block == first_block:
            cell.value = text
        cell.fill = _fill(colour)
        cell.font = Font(sz=size)
        cell.alignment = Alignment(horizontal="centerContinuous", vertical="center",
                                   wrap_text=True)

        left = None
        if block == first_block:
            left = THIN
        right = None
        if block == block_after_last - 1:
            right = THIN
        cell.border = Border(top=THIN, bottom=THIN, left=left, right=right)


def _colour_group(post: Post) -> str:
    """The group a post shares its palette colour with: its group, or its own name."""
    if post.group == "":
        return post.name
    return post.group


def _fill(colour: str) -> PatternFill:
    """A solid fill in this colour ("RRGGBB"); no fill at all for "" (no colour)."""
    if colour == "":
        return PatternFill(fill_type=None)
    # bgColor as well as fgColor: Excel needs both for some fills (see CLAUDE.md).
    return PatternFill(fill_type="solid", fgColor=colour, bgColor=colour)
