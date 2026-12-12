"""Tests of create_ukpc_individual_schedules_sheet: the tab "Individual schedules (UKPC)"."""
import openpyxl
import pytest
from openpyxl.cell.cell import Cell
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import Post, Problem, Schedule, Settings, Volunteer, all_blocks
from scheduler.writing.colours import PALETTE
from scheduler.writing.sheet_ukpc_individual_schedules import (
    BLACK, GREY, create_ukpc_individual_schedules_sheet)


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 32 = Friday 14:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# The layout of the tab: row 1 = the day above every whole hour, row 2 = "Name" and the
# times, the volunteers from row 3; column A = names, the first day's blocks from column B.
FIRST_ROW = 3
FIRST_BLOCK_COLUMN = 2


def _volunteer(name: str, available_blocks: set[int], team: str = "") -> Volunteer:
    """A volunteer who can do every post in these tests; name, availability and team matter."""
    return Volunteer(name=name,
                     skills={"Tickets": 1, "Infobooth": 1},
                     available_blocks=available_blocks,
                     team=team)


def _problem(volunteers: list[Volunteer],
             demand: dict[tuple[str, int], int],
             team_colours: dict[str, str] | None = None) -> Problem:
    """A problem with these volunteers and demand; Tickets is C9DAF8, Infobooth D9EAD3."""
    if team_colours is None:
        team_colours = {}
    return Problem(volunteers=volunteers,
                   posts=[Post(name="Tickets", group="Ticketing", colour="C9DAF8"),
                          Post(name="Infobooth", group="Infobooth", colour="D9EAD3")],
                   demand=demand,
                   settings=RULES,
                   team_colours=team_colours)


def _works(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last."""
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


def _one_shift_sheet(first_block: int, block_after_last: int) -> Worksheet:
    """The tab for Mock Mane (available all weekend) working Tickets for these blocks only.

    The demand is exactly that shift, so the tab shows only the day of the shift.
    """
    demand = {}
    for block in range(first_block, block_after_last):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", first_block, block_after_last))
    workbook = openpyxl.Workbook()
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)
    return workbook["Individual schedules (UKPC)"]


def _border_sides(cell: Cell) -> set[str]:
    """The sides of the cell that have a border: a subset of top, bottom, left and right."""
    sides = set()
    for name, side in [("top", cell.border.top), ("bottom", cell.border.bottom),
                       ("left", cell.border.left), ("right", cell.border.right)]:
        if side is not None and side.style is not None:
            sides.add(name)
    return sides


def _fill_colour(cell: Cell) -> str | None:
    """The fill colour of the cell as "RRGGBB", or None when the cell has no fill."""
    if cell.fill.fill_type is None:
        return None
    return cell.fill.fgColor.rgb[-6:]


# The tab

def test_sheet_is_called_ukpc_individual_schedules():
    """The function adds a tab called "Individual schedules (UKPC)" to the workbook."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand={("Tickets", 32): 1})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 33))

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    assert "Individual schedules (UKPC)" in workbook.sheetnames


def test_existing_ukpc_individual_schedules_tab_raises_value_error():
    """A workbook that already has the tab is refused (e.g. the function was called twice)."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand={("Tickets", 32): 1})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 33))
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Act
    # (Act and Assert are combined: pytest.raises checks the exception while the call runs.)

    # Assert
    # match is a regular expression, where ( ) group; \( and \) are the brackets themselves.
    with pytest.raises(ValueError, match=r"Individual schedules \(UKPC\)"):
        create_ukpc_individual_schedules_sheet(workbook, problem, schedule)


def test_names_column_and_header_rows_are_frozen():
    """Panes are frozen at B3: the name column and the two header rows stay in view."""
    # Arrange
    # (The arranging happens in _one_shift_sheet: Tickets Friday 14:00-15:00.)

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    assert sheet.freeze_panes == "B3"


# The header rows and columns

def test_second_row_has_name_and_the_time_of_every_column():
    """A2 says "Name", then row 2 has the time of every block column of the day."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35): one day of four columns, B to E.
    expected = ["Name", "14:00", "14:15", "14:30", "14:45"]

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    result = []
    for column in range(1, sheet.max_column + 1):
        result.append(sheet.cell(row=2, column=column).value)
    assert result == expected


def test_first_row_has_the_day_above_every_whole_hour():
    """Row 1 has the day name above each whole hour, and nothing above the other quarters."""
    # Arrange
    # Tickets Friday 14:00-16:00 (blocks 32-39, columns B to I): whole hours in B and F.
    expected = ["Friday", None, None, None, "Friday", None, None, None]

    # Act
    sheet = _one_shift_sheet(32, 40)

    # Assert
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 8):
        result.append(sheet.cell(row=1, column=column).value)
    assert result == expected


def test_days_are_separated_by_a_black_column():
    """Between two days there is one empty black column, then the next day starts."""
    # Arrange
    # Friday 14:00-15:00 (blocks 32-35, columns B-E), Saturday 10:00-11:00 (blocks 112-115):
    # column F is the separator, Saturday starts in column G.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in [*range(32, 36), *range(112, 116)]:   # * unpacks both ranges into one list
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=(_works("Mock Mane", "Tickets", 32, 36)
                                     | _works("Mock Mane", "Tickets", 112, 116)))

    # No time above the separator, black from the top down to the volunteer, then Saturday.
    expected = [None, BLACK, BLACK, BLACK, "10:00"]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = [sheet.cell(row=2, column=6).value,
              _fill_colour(sheet.cell(row=1, column=6)),
              _fill_colour(sheet.cell(row=2, column=6)),
              _fill_colour(sheet.cell(row=FIRST_ROW, column=6)),
              sheet.cell(row=2, column=7).value]
    assert result == expected


def test_whole_hours_have_a_thick_line_on_the_left():
    """A free cell at a whole hour has a thick left border; the other quarters have none."""
    # Arrange
    # Tickets Friday 14:00-16:00 (blocks 32-39, columns B-I); nobody works, so every cell of
    # Mock Mane's row is free. 15:00 is column F, 15:15 column G.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=set())

    expected = ["medium", None]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = [sheet.cell(row=FIRST_ROW, column=6).border.left.style,
              sheet.cell(row=FIRST_ROW, column=7).border.left.style]
    assert result == expected


# The name column

def test_volunteers_are_listed_a_to_z_with_their_team_below_the_name():
    """Column A lists the volunteers A-Z from row 3, each with "(team)" on a second line."""
    # Arrange
    # Given in a mixed order, Dummy Dash without a team.
    workbook = openpyxl.Workbook()
    volunteers = [_volunteer("Mock Mane", ALL_DAYS, team="Ticketing"),
                  _volunteer("Dummy Dash", ALL_DAYS),
                  _volunteer("Testy Hooves", ALL_DAYS, team="Infobooth")]
    problem = _problem(volunteers=volunteers, demand={("Tickets", 32): 1})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 33))

    expected = ["Dummy Dash", "Mock Mane\n(Ticketing)", "Testy Hooves\n(Infobooth)"]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The nickname is bold, so the value may be rich text: compare it as plain text (str).
    sheet = workbook["Individual schedules (UKPC)"]
    result = []
    for row in range(FIRST_ROW, FIRST_ROW + 3):
        result.append(str(sheet.cell(row=row, column=1).value))
    assert result == expected


def test_name_cell_has_the_team_colour():
    """The name cell has the team's colour (a palette one if it has none); no team: no fill."""
    # Arrange
    # A-Z: Dummy Dash (no team), Mock Mane (Ticketing, C9DAF8), Testy Hooves (Gopher, a team
    # without a colour: the first palette colour, decision D13).
    workbook = openpyxl.Workbook()
    volunteers = [_volunteer("Mock Mane", ALL_DAYS, team="Ticketing"),
                  _volunteer("Dummy Dash", ALL_DAYS),
                  _volunteer("Testy Hooves", ALL_DAYS, team="Gopher")]
    problem = _problem(volunteers=volunteers, demand={("Tickets", 32): 1},
                       team_colours={"Ticketing": "C9DAF8", "Gopher": ""})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 33))

    expected = [None, "C9DAF8", PALETTE[0]]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = []
    for row in range(FIRST_ROW, FIRST_ROW + 3):
        result.append(_fill_colour(sheet.cell(row=row, column=1)))
    assert result == expected


# The shifts

def test_shift_text_is_in_its_first_cell_only():
    """The first cell of a shift holds the post and times; its other cells are empty."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35, columns B-E).
    expected = ["Tickets\n14:00-15:00", None, None, None]

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        result.append(sheet.cell(row=FIRST_ROW, column=column).value)
    assert result == expected


def test_every_cell_of_a_shift_has_the_post_colour():
    """All cells of the shift are filled with the colour of its post."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35, columns B-E); Tickets is C9DAF8.
    expected = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        expected.append("C9DAF8")

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        result.append(_fill_colour(sheet.cell(row=FIRST_ROW, column=column)))
    assert result == expected


def test_shift_text_is_centred_across_the_shift_without_merging():
    """Every cell of the shift is aligned "centerContinuous" and no cells are merged."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35, columns B-E).
    expected = (["centerContinuous", "centerContinuous", "centerContinuous", "centerContinuous"],
                0)

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    alignments = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        alignments.append(sheet.cell(row=FIRST_ROW, column=column).alignment.horizontal)
    result = (alignments, len(sheet.merged_cells.ranges))
    assert result == expected


def test_shift_has_an_outside_border():
    """First cell top/bottom/left, middle cells top/bottom, last cell top/bottom/right."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35, columns B-E).
    expected = [{"top", "bottom", "left"},
                {"top", "bottom"},
                {"top", "bottom"},
                {"top", "bottom", "right"}]

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        result.append(_border_sides(sheet.cell(row=FIRST_ROW, column=column)))
    assert result == expected


def test_one_block_shift_has_a_border_on_all_four_sides():
    """A shift of a single block has a border on every side of its one cell."""
    # Arrange
    # Tickets Friday 14:00-14:15 (block 32, column B).
    expected = {"top", "bottom", "left", "right"}

    # Act
    sheet = _one_shift_sheet(32, 33)

    # Assert
    result = _border_sides(sheet.cell(row=FIRST_ROW, column=FIRST_BLOCK_COLUMN))
    assert result == expected


# Hour lines along the shifts: a shift's edge on a whole hour keeps the thick hour line
# (medium); an edge on :15, :30 or :45 is thin; a whole hour inside a shift has no line.
# The day's columns start at the whole hour at or before the shift (column B).

def test_shift_that_starts_on_a_whole_hour_keeps_the_hour_line_on_its_left():
    """The first cell of a shift starting on a whole hour has the thick hour line on the left."""
    # Arrange
    # Tickets Friday 14:00-14:45 (blocks 32-34): 14:00 is column B.

    # Act
    sheet = _one_shift_sheet(32, 35)

    # Assert
    result = sheet.cell(row=FIRST_ROW, column=FIRST_BLOCK_COLUMN).border.left.style
    assert result == "medium"


def test_shift_that_ends_on_a_whole_hour_has_the_hour_line_on_its_right():
    """The last cell of a shift ending on a whole hour has the thick hour line on the right."""
    # Arrange
    # Tickets Friday 13:15-14:00 (blocks 53-55): the day starts at 13:00 (column B), so
    # 13:45, the last block, is column E.

    # Act
    sheet = _one_shift_sheet(53, 56)

    # Assert
    result = sheet.cell(row=FIRST_ROW, column=5).border.right.style
    assert result == "medium"


def test_shift_edges_off_the_whole_hour_are_thin():
    """A shift from :15 to :45 has a thin line on the left and on the right."""
    # Arrange
    # Tickets Friday 14:15-14:45 (blocks 57-58): the day starts at 14:00 (column B), so
    # 14:15 is column C and 14:30 column D.
    expected = ["thin", "thin"]

    # Act
    sheet = _one_shift_sheet(57, 59)

    # Assert
    result = [sheet.cell(row=FIRST_ROW, column=3).border.left.style,
              sheet.cell(row=FIRST_ROW, column=4).border.right.style]
    assert result == expected


def test_whole_hour_inside_a_shift_has_no_line():
    """A whole hour in the middle of a shift has no line: the shift reads as one piece."""
    # Arrange
    # Tickets Friday 13:30-14:30 (blocks 54-57): the day starts at 13:00 (column B), so
    # 14:00 is column F.

    # Act
    sheet = _one_shift_sheet(54, 58)

    # Assert
    result = _border_sides(sheet.cell(row=FIRST_ROW, column=6))
    assert "left" not in result


@pytest.mark.parametrize("block_after_last, expected", [(36, 9), (35, 7)],
                         ids=["4 blocks", "3 blocks"])
def test_short_shifts_get_a_smaller_font(block_after_last: int, expected: int):
    """A shift of 4 blocks or more is written in font size 9, a shorter one in size 7."""
    # Arrange
    # (The arranging happens in _one_shift_sheet: Tickets from 14:00, block 32.)

    # Act
    sheet = _one_shift_sheet(32, block_after_last)

    # Assert
    result = sheet.cell(row=FIRST_ROW, column=FIRST_BLOCK_COLUMN).font.sz
    assert result == expected


def test_shift_across_the_day_boundary_shows_in_both_days():
    """A shift across 06:00 is drawn in both days, each piece with the whole shift's times."""
    # Arrange
    # Tickets Friday 05:00 to Saturday 07:00 (blocks 92-99): Friday's columns are B-E (92-95),
    # F is the separator, Saturday's columns are G-J (96-99).
    expected = ["Tickets\n05:00-07:00", "Tickets\n05:00-07:00"]

    # Act
    sheet = _one_shift_sheet(92, 100)

    # Assert
    result = [sheet.cell(row=FIRST_ROW, column=2).value,
              sheet.cell(row=FIRST_ROW, column=7).value]
    assert result == expected


# Free cells

def test_free_cell_is_white_when_the_volunteer_could_work():
    """A free cell of a volunteer who is available while the convention is on has no fill."""
    # Arrange
    # Mock Mane works Tickets Friday 14:00-15:00 (columns B-E); Testy Hooves (row 4, A-Z) is
    # available all weekend and free then.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [None, None, None, None]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        result.append(_fill_colour(sheet.cell(row=FIRST_ROW + 1, column=column)))
    assert result == expected


def test_free_cell_is_grey_when_the_volunteer_is_not_available():
    """A free cell of a volunteer who is not available then is grey."""
    # Arrange
    # As above, but Testy Hooves is only there on Saturday (blocks 96-191).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", set(range(96, 192)))],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [GREY, GREY, GREY, GREY]

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = []
    for column in range(FIRST_BLOCK_COLUMN, FIRST_BLOCK_COLUMN + 4):
        result.append(_fill_colour(sheet.cell(row=FIRST_ROW + 1, column=column)))
    assert result == expected


def test_shift_of_a_post_without_a_colour_gets_a_palette_colour():
    """A shift at a post without its own colour is filled with a palette colour."""
    # Arrange
    # Security has no group and no colour: the only post that needs a palette colour, so it
    # gets the first one. Mock Mane works it Friday 14:00-15:00 (columns B-E).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Security", block)] = 1
    problem = Problem(volunteers=[Volunteer(name="Mock Mane", skills={"Security": 1},
                                            available_blocks=ALL_DAYS)],
                      posts=[Post(name="Tickets", colour="C9DAF8"), Post(name="Security")],
                      demand=demand,
                      settings=RULES)
    schedule = Schedule(assignments=_works("Mock Mane", "Security", 32, 36))

    # Act
    create_ukpc_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules (UKPC)"]
    result = _fill_colour(sheet.cell(row=FIRST_ROW, column=FIRST_BLOCK_COLUMN))
    assert result == PALETTE[0]


def test_volunteer_rows_are_45_points_high():
    """Every volunteer row is 45 points high, so four lines of text fit."""
    # Arrange
    # (The arranging happens in _one_shift_sheet: Tickets Friday 14:00-15:00.)

    # Act
    sheet = _one_shift_sheet(32, 36)

    # Assert
    assert sheet.row_dimensions[FIRST_ROW].height == 45
