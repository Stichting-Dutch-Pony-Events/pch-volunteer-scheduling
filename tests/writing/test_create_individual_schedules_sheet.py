import openpyxl
import pytest
from openpyxl.cell.cell import Cell
from openpyxl.cell.rich_text import CellRichText, TextBlock

from scheduler.model import Post, Problem, Schedule, Settings, Volunteer, all_blocks
from scheduler.writing.individual_schedules_sheet import GREY, create_individual_schedules_sheet


# Passed explicitly instead of relying on the defaults in model.py. Friday = blocks 0-95,
# Saturday = 96-191, Sunday = 192-287 (block 0 = Friday 06:00, block 32 = Friday 14:00).
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

ALL_DAYS = all_blocks(RULES)

# The layout of the tab: row 1 = nicknames, row 2 = their teams ("Team" in B2), the half-hour
# rows from row 3 on; columns A and B = Day and Time, the first volunteer in column C.
FIRST_ROW = 3
FIRST_VOLUNTEER_COLUMN = 3
TEAM_ROW = 2


def _volunteer(name: str, available_blocks: set[int], team: str = "") -> Volunteer:
    """A volunteer who can do every post in these tests; name, availability and team matter."""
    return Volunteer(name=name,
                     skills={"Tickets": 1, "Infobooth": 1},
                     available_blocks=available_blocks,
                     team=team)


def _problem(volunteers: list[Volunteer],
             demand: dict[tuple[str, int], int],
             settings: Settings = RULES,
             posts: list[Post] | None = None,
             team_colours: dict[str, str] | None = None) -> Problem:
    """A problem with these volunteers and this demand.

    The posts are Tickets and Infobooth without colours, unless other posts are given;
    there are no team colours unless they are given.
    """
    # None as the default instead of a list or dict: a default like [] would be one list
    # shared by every call (the same reason Problem uses field(default_factory=dict)).
    if posts is None:
        posts = [Post(name="Tickets", group="Ticketing", colour="C9DAF8"),
                 Post(name="Infobooth", group="Infobooth", colour="AABBCC")]
    if team_colours is None:
        team_colours = {}
    return Problem(volunteers=volunteers,
                   posts=posts,
                   demand=demand,
                   settings=settings,
                   team_colours=team_colours)


def _works(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last.

    Uses the same convention as range(): block_after_last itself is not included.
    """
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


def _bold_parts(cell: Cell) -> list[str]:
    """The pieces of text in the cell that are bold, in order; [] for a plain text cell.

    A cell with bold parts holds a CellRichText (openpyxl.cell.rich_text): a list of plain
    str pieces and TextBlock pieces; a TextBlock has .text and .font (bold = font.b).
    """
    if not isinstance(cell.value, CellRichText):
        return []

    bold_pieces = []
    for piece in cell.value:
        if isinstance(piece, TextBlock):
            if piece.font.b:  # TextBlock is bold
                bold_pieces.append(piece.text)

    return bold_pieces


def _border_sides(cell: Cell) -> list[str]:
    """The sides of the cell that have a border, in the order top, bottom, left, right.

    A side without a border is either None or a Side with style None (openpyxl allows
    both); any other style (thin, thick, ...) counts.
    """
    sides = set()
    for name, side in [("top", cell.border.top), ("bottom", cell.border.bottom),
                       ("left", cell.border.left), ("right", cell.border.right)]:
        if side is not None and side.style is not None:
            sides.add(name)
    return sides


def _fill_colour(cell: Cell) -> str | None:
    """The fill colour of the cell as "RRGGBB", or None when the cell has no fill.

    openpyxl stores a colour as "AARRGGBB" (e.g. "D9D9D9" becomes "00D9D9D9"), so only the
    last six characters are kept.
    """
    # Every cell has a fill object, also an untouched one: then its fill_type is None.
    if cell.fill.fill_type is None:
        return None
    return cell.fill.fgColor.rgb[-6:]


# The tab

def test_sheet_is_called_individual_schedules():
    """The function adds a tab called "Individual schedules" to the workbook."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    assert "Individual schedules" in workbook.sheetnames


def test_existing_individual_schedules_sheet_raises_value_error():
    """A workbook that already has an "Individual schedules" tab is an error."""
    # Arrange
    workbook = openpyxl.Workbook()
    workbook.create_sheet("Individual schedules")
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Individual schedules"):
        create_individual_schedules_sheet(workbook, problem, schedule)


def test_header_rows_and_day_time_columns_are_frozen():
    """The nickname and group rows and the Day and Time columns stay in view when scrolling."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    assert workbook["Individual schedules"].freeze_panes == "C3"


# Header and rows

def test_header_row_has_day_time_and_the_volunteers_in_alphabetical_order():
    """Row 1 holds Day, Time and one nickname per volunteer, sorted by nickname."""
    # Arrange
    # volunteers given as Mock Mane, Testy Hooves, Dummy Dash.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 3
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", ALL_DAYS),
                                   _volunteer("Dummy Dash", ALL_DAYS)],
                       demand=demand)
    assignments = (_works("Mock Mane", "Tickets", 32, 36)
                   | _works("Testy Hooves", "Tickets", 32, 36)
                   | _works("Dummy Dash", "Tickets", 32, 36))
    schedule = Schedule(assignments=assignments)

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    headers = []
    for column in range(1, sheet.max_column + 1):
        headers.append(sheet.cell(row=1, column=column).value)
    assert headers == ["Day", "Time", "Dummy Dash", "Mock Mane", "Testy Hooves"]


def test_volunteer_without_shifts_still_gets_a_column():
    """A volunteer who works nowhere still has a column, so nobody silently disappears."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", ALL_DAYS),
                                   _volunteer("Dummy Dash", ALL_DAYS)],
                       demand=demand)
    assignments = (_works("Mock Mane", "Tickets", 32, 36)
                   | _works("Testy Hooves", "Tickets", 32, 36))  # No assignments for Dummy Dash
    schedule = Schedule(assignments=assignments)

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    headers = []
    for column in range(1, sheet.max_column + 1):
        headers.append(sheet.cell(row=1, column=column).value)
    assert "Dummy Dash" in headers


def test_each_row_shows_the_day_and_time_of_its_half_hour():
    """From row 3 on, columns A and B hold the day and time of each half-hour row."""
    # Arrange
    # Tickets Friday 14:00-15:00 (blocks 32-35).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = []
    for time in ["13:30", "14:00", "14:30", "15:00"]:
        expected.append(("Friday", time))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW, sheet.max_row + 1):
        result.append((sheet.cell(row=row, column=1).value,
                       sheet.cell(row=row, column=2).value))
    assert result == expected


def test_night_rows_show_their_convention_day():
    """A half hour after midnight is shown under the convention day before it."""
    # Arrange
    # Saturday night 01:00 = block 172.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(172, 176):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 172, 176))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = (sheet.cell(row=FIRST_ROW + 1, column=1).value,
              sheet.cell(row=FIRST_ROW + 1, column=2).value)
    assert result == ("Saturday", "01:00")


# Boxes

def test_post_is_in_the_top_cell_and_the_times_in_the_bottom_cell():
    """A shift shows its post in its first row and its times in its last row, between empty."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15), so the leading zeros are checked too.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_texts = []
    for row in range(4, 8):
        cell_value = sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN).value
        if cell_value is not None:
            box_texts.append(str(cell_value))
        else:
            box_texts.append(None)

    assert box_texts == ["Tickets", None, None, "08:00-10:00"]


def test_one_row_box_has_the_post_and_times_in_one_cell():
    """A shift of one half hour shows post and times together in its only cell."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_text = str(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN).value)

    # Between post and times a non-breaking space (\u00a0): Excel drops a plain one there.
    assert box_text == "Tickets\u00a014:00-14:30"


def test_time_off_the_half_hour_is_bold():
    """A start on :15 or :45 is written in bold; the end on the half hour is not."""
    # Arrange
    # Tickets 14:15-15:00 (blocks 33-35): a box in the rows 14:00 and 14:30.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(33, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 33, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The times are in the bottom cell, the 14:30 row (row FIRST_ROW is the margin row 13:30).
    sheet = workbook["Individual schedules"]
    times_cell = sheet.cell(row=FIRST_ROW + 2, column=FIRST_VOLUNTEER_COLUMN)

    assert str(times_cell.value) == "14:15-15:00"
    assert _bold_parts(times_cell) == ["14:15"]


def test_times_on_the_half_hour_are_not_bold():
    """A shift that starts and ends on the half hour has no bold text."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    box_cell = sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN)

    assert _bold_parts(box_cell) == []


def test_pushed_box_starts_one_row_lower_with_its_start_in_bold():
    """After a post switch on :45 the next box starts in the row below, its start time bold."""
    # Arrange
    # Tickets 14:00-14:45 (blocks 32-34), then Infobooth 14:45-16:00 (blocks 35-39).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 35):
        demand[("Tickets", block)] = 1
    for block in range(35, 40):
        demand[("Infobooth", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=(_works("Mock Mane", "Tickets", 32, 35)
                                     | _works("Mock Mane", "Infobooth", 35, 40)))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Rows: 13:30 (margin), 14:00 and 14:30 (Tickets), 15:00 and 15:30 (Infobooth, pushed
    # down from the 14:30 row where its first block 14:45 falls).
    sheet = workbook["Individual schedules"]
    post_cell = sheet.cell(row=FIRST_ROW + 3, column=FIRST_VOLUNTEER_COLUMN)
    times_cell = sheet.cell(row=FIRST_ROW + 4, column=FIRST_VOLUNTEER_COLUMN)
    assert str(post_cell.value) == "Infobooth"
    assert str(times_cell.value) == "14:45-16:00"
    assert _bold_parts(times_cell) == ["14:45"]


def test_box_has_an_outside_border():
    """The cells of a box have a border on its outside edges and none inside the box."""
    # Arrange
    # Tickets 14:00-15:30 (blocks 32-37): a box of three rows (14:00, 14:30, 15:00).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 38):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 38))

    # The top cell has no bottom border and the bottom cell no top one: inside the box no
    # lines at all, only on its outside edges.
    expected = [set(["top", "left", "right"]),      # 14:00, the top cell
                set(["left", "right"]),             # 14:30, the middle cell
                set(["left", "right", "bottom"])]   # 15:00, the bottom cell

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Row FIRST_ROW is the margin row 13:30, so the box starts one row lower.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 4):
        result.append(_border_sides(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_one_row_box_has_a_border_on_all_four_sides():
    """A box of one row has a border at the top, bottom, left and right of its cell."""
    # Arrange
    # Tickets 14:00-14:30 (blocks 32-33): a box of one row (14:00).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 34))

    expected = set(["top", "left", "right", "bottom"])  # all sides, in the order of _border_sides

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = _border_sides(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN))
    assert result == expected


def test_box_pushed_past_the_end_of_its_day_still_gets_its_row():
    """A box pushed into the first row of the next day gets that row, so no shift is hidden."""
    # Arrange
    # Friday night: Tickets 05:00-05:45 (blocks 92-94), then Infobooth 05:45-06:00 (block 95),
    # the last quarter of Friday. Mock Mane works both.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(92, 95):
        demand[("Tickets", block)] = 1
    demand[("Infobooth", 95)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 92, 95)
                        | _works("Mock Mane", "Infobooth", 95, 96))

    # The Tickets box fills the rows 05:00 and 05:30, so the Infobooth box is pushed to the
    # next row: block 96 = Saturday 06:00. Saturday has no demand and the margin stays
    # within Friday, so without the box that row would not be on the tab at all.
    expected = (("Saturday", "06:00"), "Infobooth\u00a005:45-06:00")  # \u00a0: no-break space

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The last row of the tab. The text has bold times (rich text), so compare it as str.
    sheet = workbook["Individual schedules"]
    last_row = sheet.max_row
    result = ((sheet.cell(row=last_row, column=1).value,
               sheet.cell(row=last_row, column=2).value),
              str(sheet.cell(row=last_row, column=FIRST_VOLUNTEER_COLUMN).value))
    assert result == expected


def test_shift_until_the_end_of_the_convention_ends_at_06_00():
    """A shift that runs until the very end of the last day shows "06:00" as its end time."""
    # Arrange
    # Sunday night: Tickets 05:00-06:00 (blocks 284-287), the last hour of the convention.
    # The block after it (288) is outside the convention days.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(284, 288):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 284, 288))

    expected = (("Sunday", "05:30"), "05:00-06:00")

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The last row of the tab (05:30) is the bottom cell of the box: the margin stays within
    # Sunday, so there is no row after it.
    sheet = workbook["Individual schedules"]
    last_row = sheet.max_row
    result = ((sheet.cell(row=last_row, column=1).value,
               sheet.cell(row=last_row, column=2).value),
              str(sheet.cell(row=last_row, column=FIRST_VOLUNTEER_COLUMN).value))
    assert result == expected


# Free cells

def test_free_cell_is_white_when_the_volunteer_could_work():
    """A free cell during convention hours of an available volunteer has no fill."""
    # Arrange
    # Tickets 14:00-15:00. Mock Mane works, Testy Hooves (column D, alphabetical) is free
    # but available all weekend.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [None, None]  # 14:00 and 14:30: no fill

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Only the rows with demand (14:00, 14:30), not the margin rows 13:30 and 15:00.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 3):
        result.append(_fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN + 1)))
    assert result == expected


def test_free_cell_is_grey_when_the_volunteer_is_not_available():
    """A free cell of a volunteer who is not available then is filled grey."""
    # Arrange
    # Tickets Friday 14:00-15:00. Mock Mane works, Testy Hooves (column D, alphabetical) is
    # only there on Saturday morning (blocks 96-105), so not on Friday.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS),
                                   _volunteer("Testy Hooves", set(range(96, 106)))],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [GREY, GREY]  # 14:00 and 14:30

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Only the rows with demand (14:00, 14:30), like the white test.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 3):
        result.append(_fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN + 1)))
    assert result == expected


def test_margin_rows_are_grey():
    """The margin rows have no demand, so they are grey even for someone available all weekend."""
    # Arrange
    # Tickets Friday 14:00-15:00, so the margin rows are 13:30 and 15:00. Mock Mane is
    # available all weekend and works the whole demand.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [GREY, GREY]  # 13:30 and 15:00

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The first row (13:30) and the last row (15:00) of the tab.
    sheet = workbook["Individual schedules"]
    result = [_fill_colour(sheet.cell(row=FIRST_ROW, column=FIRST_VOLUNTEER_COLUMN)),
              _fill_colour(sheet.cell(row=sheet.max_row, column=FIRST_VOLUNTEER_COLUMN))]
    assert result == expected


# Colours


def test_every_cell_of_a_box_has_its_posts_colour():
    """The top, middle and bottom cells of a box are filled with the colour of its post."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15): a box of four rows (08:00, 08:30, 09:00, 09:30).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand,
                       posts=[Post("Tickets", colour="C9DAF8"), Post("Infobooth")])
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    expected = []
    for _ in range(4):            # top, two middle cells, bottom
        expected.append("C9DAF8")

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (07:30), so the box is in the four rows below it.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 5):
        result.append(_fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_one_row_box_has_its_posts_colour():
    """The single cell of a one-row box is filled with the colour of its post."""
    # Arrange
    # Tickets Friday 14:00-14:30 (blocks 32-33): a box of one row.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand,
                       posts=[Post(name="Tickets", colour="C9DAF8")])
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (13:30), so the box is the row below it.
    sheet = workbook["Individual schedules"]
    box_colour = _fill_colour(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN))
    assert box_colour == "C9DAF8"


def test_boxes_at_different_posts_each_get_their_own_colour():
    """Tickets then Infobooth: each box has the colour of its own post, not one for all."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15), then straight on Infobooth 10:00-12:00 (16-23).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    for block in range(16, 24):
        demand[("Infobooth", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand,
                       posts=[Post("Tickets", colour="C9DAF8"),
                              Post("Infobooth", colour="AABBCC")])
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16)
                        | _works("Mock Mane", "Infobooth", 16, 24))

    expected = []
    for _ in range(4):            # the Tickets box: 08:00-09:30
        expected.append("C9DAF8")
    for _ in range(4):            # the Infobooth box: 10:00-11:30
        expected.append("AABBCC")

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (07:30), so the boxes are in the eight rows below it.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 9):
        result.append(_fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_box_at_a_post_without_a_colour_has_no_fill():
    """A box at a post with colour "" (no colour) is white: its cells have no fill."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15) at a post without a colour: a box of four rows.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand,
                       posts=[Post("Tickets")])
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    expected = [None, None, None, None]   # no fill in any of the four cells

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 5):
        result.append(_fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_team_label_is_in_column_b_of_the_team_row():
    """Cell B2 says "Team", so row 2 explains itself."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.cell(row=TEAM_ROW, column=2).value == "Team"   # column 2 = B, the Time column


def test_team_row_shows_each_volunteers_team():
    """Row 2 shows the team of the volunteer above it."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane",
                                              available_blocks=ALL_DAYS,
                                              team="Ticketing"),
                                   _volunteer(name="Testy Hooves",
                                              available_blocks=ALL_DAYS,
                                              team="Infobooth")],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    expected = {"Mock Mane": "Ticketing",
                "Testy Hooves": "Infobooth"}

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Every volunteer column, up to and including the last one (max_column).
    sheet = workbook["Individual schedules"]
    result = {}
    for column in range(FIRST_VOLUNTEER_COLUMN, sheet.max_column + 1):
        volunteer_name = sheet.cell(row=1, column=column).value
        volunteer_team = sheet.cell(row=TEAM_ROW, column=column).value
        result[volunteer_name] = volunteer_team
    assert result == expected


def test_team_cell_has_the_teams_colour():
    """The team cell in row 2 is filled with the team's colour from team_colours."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane",
                                              available_blocks=ALL_DAYS,
                                              team="Ticketing")],
                       demand=demand,
                       team_colours={"Ticketing": "C9DAF8"})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    team_colour = _fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN))
    assert team_colour == "C9DAF8"


def test_team_without_a_colour_has_no_fill():
    """A team with colour "" on the Teams tab gives a team cell without fill (white)."""
    # Arrange
    # Ticketing is on the Teams tab, but without a colour.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane",
                                              available_blocks=ALL_DAYS,
                                              team="Ticketing")],
                       demand=demand,
                       team_colours={"Ticketing": ""})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN).value == "Ticketing"
    assert _fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN)) is None


def test_volunteer_without_a_team_has_an_empty_team_cell():
    """A volunteer without a team gets an empty team cell without fill."""
    # Arrange
    # Mock Mane has no team; the team colours are there, but none belongs to Mock Mane.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane",
                                              available_blocks=ALL_DAYS)],
                       demand=demand,
                       team_colours={"Ticketing": "C9DAF8",
                                     "Infobooth": "AABBCC"})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # An empty cell has the value None (str(None) would be "None", so no str() here).
    sheet = workbook["Individual schedules"]
    assert sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN).value is None
    assert _fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN)) is None


# Column widths. Read with sheet.column_dimensions["C"].width (columns by letter: A = Day,
# B = Time, C = the first volunteer in alphabetical order, D = the second). The widths of
# this tab are 12 at least, 25 at most, the longest text + 2 in between.

def test_day_and_time_columns_have_their_fixed_widths():
    """Column A (Day) is 10 wide and column B (Time) 7."""
    # Arrange
    # Mock Mane works Tickets 14:00-15:00 (blocks 32-35); any schedule will do here.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane", available_blocks=ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.column_dimensions["A"].width == 10
    assert sheet.column_dimensions["B"].width == 7


def test_volunteer_column_fits_a_long_post_name():
    """A volunteer at a post with a long name gets a wider column than one at Tickets."""
    # Arrange
    # Both work 14:00-16:00 (blocks 32-39), so post and times are in separate cells.
    # Mock Mane (column C) at "Event setup - Panel": 19 + 2 = 21.
    # Testy Hooves (column D) at Tickets: the longest text is the nickname, 12 + 2 = 14.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Event setup - Panel", block)] = 1
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane", available_blocks=ALL_DAYS),
                                   _volunteer(name="Testy Hooves", available_blocks=ALL_DAYS)],
                       demand=demand,
                       posts=[Post(name="Tickets"), Post(name="Event setup - Panel")])
    schedule = Schedule(assignments=(_works("Mock Mane", "Event setup - Panel", 32, 40)
                                     | _works("Testy Hooves", "Tickets", 32, 40)))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.column_dimensions["C"].width == 21
    assert sheet.column_dimensions["D"].width == 14


def test_volunteer_column_fits_the_text_of_a_one_row_box():
    """A one-row box counts as one text: "Infobooth 14:00-14:30" (21) gives a width of 23."""
    # Arrange
    # Mock Mane works Infobooth 14:00-14:30 (blocks 32-33): one row, post and times together.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Infobooth", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane", available_blocks=ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Infobooth", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.column_dimensions["C"].width == 23


def test_volunteer_column_fits_a_long_nickname():
    """A long nickname in row 1 widens the column ("Placeholder Pip": 15 + 2 = 17)."""
    # Arrange
    # Placeholder Pip works Tickets 14:00-16:00 (blocks 32-39): "Tickets" and "14:00-16:00"
    # are shorter than the nickname.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Placeholder Pip",
                                              available_blocks=ALL_DAYS)],
                       demand=demand)
    schedule = Schedule(assignments=_works("Placeholder Pip", "Tickets", 32, 40))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.column_dimensions["C"].width == 17


def test_volunteer_column_fits_a_long_team_name():
    """A long team name in row 2 widens the column ("Event assistance": 16 + 2 = 18)."""
    # Arrange
    # Mock Mane (9) works Tickets 14:00-16:00 (blocks 32-39); every text is shorter than
    # the team name.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer(name="Mock Mane",
                                              available_blocks=ALL_DAYS,
                                              team="Event assistance")],
                       demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 40))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet.column_dimensions["C"].width == 18


# Text alignment: the text of a box is centred and shrunk to fit (Excel makes a text that
# is too long for the column smaller; no wrapping, which made Excel grow those rows).
# Read with cell.alignment.horizontal / .vertical / .shrink_to_fit.
# In each test FIRST_ROW is the margin row (13:30), so a box from 14:00 starts one row
# below it.

def test_post_name_in_the_top_cell_is_centred_and_shrunk_to_fit():
    """The top cell of a box (the post) is centred both ways and shrinks to fit."""
    # Arrange
    # Mock Mane at Tickets 14:00-16:00 (blocks 32-39): a box of four rows, 14:00 to 15:30.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 40))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The top cell is the 14:00 row, one below the margin row.
    sheet = workbook["Individual schedules"]
    alignment = sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN).alignment
    assert alignment.horizontal == "center"
    assert alignment.vertical == "center"
    assert alignment.shrink_to_fit is True


def test_times_in_the_bottom_cell_are_centred_and_shrunk_to_fit():
    """The bottom cell of a box (the times) is centred both ways and shrinks to fit."""
    # Arrange
    # Mock Mane at Tickets 14:00-16:00 (blocks 32-39): a box of four rows, 14:00 to 15:30.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 40))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The bottom cell is the 15:30 row, four below the margin row.
    sheet = workbook["Individual schedules"]
    alignment = sheet.cell(row=FIRST_ROW + 4, column=FIRST_VOLUNTEER_COLUMN).alignment
    assert alignment.horizontal == "center"
    assert alignment.vertical == "center"
    assert alignment.shrink_to_fit is True


def test_text_of_a_one_row_box_is_centred_and_shrunk_to_fit():
    """The only cell of a one-row box (post and times) is centred and shrinks to fit."""
    # Arrange
    # Mock Mane at Infobooth 14:00-14:30 (blocks 32-33): one row.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Infobooth", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Infobooth", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    alignment = sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN).alignment
    assert alignment.horizontal == "center"
    assert alignment.vertical == "center"
    assert alignment.shrink_to_fit is True


def test_free_cell_keeps_the_default_alignment():
    """A free cell gets no alignment of its own (horizontal None, no shrink to fit)."""
    # Arrange
    # Mock Mane at Tickets 14:00-16:00 (blocks 32-39); the margin row (13:30) is free.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 40):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 40))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # openpyxl's default: horizontal None and shrink_to_fit None or False (not True).
    sheet = workbook["Individual schedules"]
    alignment = sheet.cell(row=FIRST_ROW, column=FIRST_VOLUNTEER_COLUMN).alignment
    assert alignment.horizontal is None
    assert not alignment.shrink_to_fit


# Header: row 1 (Day, Time, the nicknames) bold; row 2 (Team, the team names) not bold;
# nicknames and team names centred; a thin line under row 2. Read with cell.font.b,
# cell.alignment.horizontal and _border_sides(cell).

def _header_test_input() -> tuple[openpyxl.Workbook, Problem, Schedule]:
    """The input of every header test: an empty workbook, a problem and a schedule.

    Mock Mane (team Ticketing) works Tickets 14:00-15:00 (blocks 32-35), so the tab has a
    nickname in C1, a team in C2 and rows from FIRST_ROW (the margin row, 13:30) on.
    """
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(volunteers=[_volunteer("Mock Mane", ALL_DAYS, team="Ticketing")],
                       demand=demand,
                       team_colours={"Ticketing": "C9DAF8"})
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))
    return workbook, problem, schedule


def test_day_time_and_nicknames_in_the_header_are_bold():
    """A1 (Day), B1 (Time) and C1 (the first nickname) are bold."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet["A1"].font.b is True
    assert sheet["B1"].font.b is True
    assert sheet["C1"].font.b is True


def test_team_row_is_not_bold():
    """B2 ("Team") and C2 (the first volunteer's team) are not bold."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Not bold is font.b False or None (openpyxl's default), so "not" instead of "is False".
    sheet = workbook["Individual schedules"]
    assert not sheet["B2"].font.b
    assert not sheet["C2"].font.b


def test_nicknames_and_team_names_are_centred():
    """C1 (the nickname) and C2 (their team) are centred."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert sheet["C1"].alignment.horizontal == "center"
    assert sheet["C2"].alignment.horizontal == "center"


def test_team_row_has_a_line_below_it():
    """B2 and C2 have a border at the bottom, separating the header from the schedule."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert "bottom" in _border_sides(sheet["B2"])
    assert "bottom" in _border_sides(sheet["C2"])


def test_day_and_time_below_the_header_are_not_bold():
    """A3 and B3 (the first day and time) are not bold: bold stops at the header."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Row 3 is the margin row (Friday 13:30); it shows a day and time like every other row.
    sheet = workbook["Individual schedules"]
    assert sheet["A3"].value == "Friday"
    assert not sheet["A3"].font.b
    assert not sheet["B3"].font.b
