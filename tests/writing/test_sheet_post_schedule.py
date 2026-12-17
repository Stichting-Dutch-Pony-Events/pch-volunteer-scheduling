import openpyxl
import pytest
from openpyxl.cell.cell import Cell

from scheduler.model import Post, Problem, Schedule, Settings
from scheduler.writing.colours import MEAL_COLOUR, PALETTE
from scheduler.writing.sheet_post_schedule import create_post_schedule_sheet


RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))

# The same rules plus Friday lunch 12:00-13:00 (blocks 24-27), for the meal time tests.
MEAL_RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                      days=("Friday", "Saturday", "Sunday"),
                      meal_windows=(("Friday lunch", 24, 28),))


def _problem(post_names: list[str], demand: dict[tuple[str, int], int]) -> Problem:
    """A problem with these posts and this demand; volunteers don't matter for the output."""
    posts = []
    for name in post_names:
        posts.append(Post(name))
    return Problem(volunteers=[], posts=posts, demand=demand, settings=RULES)


def _works(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last.

    Uses the same convention as range(): block_after_last itself is not included.
    """
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


def _demand_and_schedule_for_the_greys() -> tuple[Problem, Schedule]:
    """The situation of most grey tests: Tickets needs 2, then 1; Infobooth opens later.

    Friday: Tickets needs 2 at 14:00 (block 32) and 1 at 14:15-15:00 (blocks 33-35);
    Infobooth needs 1 at 14:30-15:00 (blocks 34-35). Mock Mane works Tickets 14:00-15:00
    (slot 1), Testy Hooves Tickets 14:00-14:15 (slot 2), Dummy Dash Infobooth 14:30-15:00.
    With the margin of half an hour the rows are 13:30-15:15 (blocks 30-37): row 2 = 13:30,
    row 4 = 14:00, row 5 = 14:15, row 6 = 14:30, row 9 = 15:15. Columns: C = Tickets 1,
    D = Tickets 2, E = Infobooth.
    """
    demand = {("Tickets", 32): 2}
    for block in range(33, 36):
        demand[("Tickets", block)] = 1
    for block in range(34, 36):
        demand[("Infobooth", block)] = 1
    problem = _problem(["Tickets", "Infobooth"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36)
                        | _works("Testy Hooves", "Tickets", 32, 33)
                        | _works("Dummy Dash", "Infobooth", 34, 36))
    return problem, schedule


def _fill_colour(cell: Cell) -> str | None:
    """The fill colour of the cell as "RRGGBB", or None when the cell has no fill.

    openpyxl stores a colour as "AARRGGBB" (e.g. "C9DAF8" becomes "00C9DAF8"), so only the
    last six characters are kept. (The same as fill_colour in
    sheet_individual_schedules_test_tools.)
    """
    # Every cell has a fill object, also an untouched one: then its fill_type is None.
    if cell.fill.fill_type is None:
        return None
    return cell.fill.fgColor.rgb[-6:]


def test_sheet_is_called_schedule():
    """The function adds a tab called "Post schedule" to the workbook."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    assert "Post schedule" in workbook.sheetnames


def test_header_row_has_day_time_and_one_column_per_slot():
    """Row 1 holds Day, Time and a header per post slot, numbered only if a post has several."""
    # Arrange
    workbook = openpyxl.Workbook()
    # Friday 14:00-15:00: Tickets needs 2, Infobooth 1.
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
        demand[("Infobooth", block)] = 1
    problem = _problem(["Tickets", "Infobooth"], demand)
    # Who works doesn't matter for the headers.
    schedule = Schedule(assignments=set())

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    headers = []
    for column in range(1, 6):
        headers.append(sheet.cell(row=1, column=column).value)
    assert headers == ["Day", "Time", "Tickets 1", "Tickets 2", "Infobooth"]


def test_each_row_shows_the_day_and_time_of_its_block():
    """From row 2 on, columns A and B hold the day and the time (as text) of each block."""
    # Arrange
    workbook = openpyxl.Workbook()
    # Friday 14:00-15:00
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # The demand plus half an hour of margin before and after it: 13:30-15:15, rows 2-9.
    expected_result = []
    for time in ["13:30", "13:45", "14:00", "14:15", "14:30", "14:45", "15:00", "15:15"]:
        expected_result.append(("Friday", time))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(2, 10):
        result.append((sheet.cell(row=row, column=1).value, sheet.cell(row=row, column=2).value))
    assert result == expected_result


def test_night_rows_show_their_convention_day():
    """A block after midnight is shown under the convention day before it."""
    # Arrange
    workbook = openpyxl.Workbook()
    # Saturday night 01:00 (block 172), on the calendar early Sunday morning.
    demand = {("Tickets", 172): 1}
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 172, 173))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # Row 1 = header, rows 2-3 = the half-hour margin (00:30, 00:45), row 4 = 01:00.
    sheet = workbook["Post schedule"]
    result = (sheet.cell(row=4, column=1).value, sheet.cell(row=4, column=2).value)
    assert result == ("Saturday", "01:00")


def test_nickname_is_in_the_column_of_their_slot():
    """Each volunteer's nickname appears in the column of their slot, in every row they work."""
    # Arrange
    workbook = openpyxl.Workbook()
    # Friday 14:00-15:00, Tickets needs 2.
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36)
                        | _works("Testy Hooves", "Tickets", 32, 36))

    # Row 1 = header, rows 2-3 = the half-hour margin, rows 4-7 = 14:00-15:00.
    expected_result = []
    for row in range(4, 8):
        expected_result.append(("Mock Mane", "Testy Hooves"))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(4, 8):
        result.append((sheet.cell(row=row, column=3).value, sheet.cell(row=row, column=4).value))
    assert result == expected_result


def test_cell_without_anyone_is_empty():
    """A slot that nobody sits in during a block gives an empty cell."""
    # Arrange
    workbook = openpyxl.Workbook()
    # Friday 14:00-15:00: Tickets needs 2 in the first half hour, then 1.
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 2
    for block in range(34, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36)
                        | _works("Testy Hooves", "Tickets", 32, 34))

    # Row 1 = header, rows 2-3 = the half-hour margin, rows 4-5 = 14:00-14:30 (Testy Hooves),
    # rows 6-7 = 14:30-15:00 (nobody in slot 2).
    expected_result = []
    for row in range(4, 6):
        expected_result.append("Testy Hooves")
    for row in range(6, 8):
        expected_result.append(None)

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(4, 8):
        result.append(sheet.cell(row=row, column=4).value)
    assert result == expected_result


def test_header_row_and_day_time_columns_are_frozen():
    """The header row and the Day and Time columns stay in view when scrolling."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # "C2" is the first cell that scrolls: everything above and to the left of it is frozen.
    assert workbook["Post schedule"].freeze_panes == "C2"


def test_existing_schedule_sheet_raises_value_error():
    """A workbook that already has a "Post schedule" tab is an error, e.g. when called twice."""
    # Arrange
    workbook = openpyxl.Workbook()
    workbook.create_sheet("Post schedule")
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(ValueError, match="Post schedule"):
        create_post_schedule_sheet(workbook, problem, schedule)


# Column widths. Read with sheet.column_dimensions["C"].width (columns by letter: A = Day,
# B = Time, C = the first slot column). The widths of this tab are Day 10, Time 7, and for a
# slot column 12 at least, 25 at most, the longest text + 2 in between. How that is computed
# is tested in test_layout.py; these tests check that this tab uses it on the right columns.

def test_day_and_time_columns_have_their_fixed_widths():
    """The Day column is 10 wide and the Time column 7, whatever is in them."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    assert sheet.column_dimensions["A"].width == 10
    assert sheet.column_dimensions["B"].width == 7


def test_slot_column_fits_a_long_post_name_in_its_header():
    """The header "Event setup - Panel 2" (21 characters) gives its column a width of 23."""
    # Arrange
    # Event setup - Panel needs 2 on Friday 14:00-15:00, so its columns are C ("... Panel 1")
    # and D ("... Panel 2"). Short nicknames, so only the header can make D this wide.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Event setup - Panel", block)] = 2
    problem = _problem(["Event setup - Panel"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Event setup - Panel", 32, 36)
                        | _works("Testy Hooves", "Event setup - Panel", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    assert sheet.column_dimensions["D"].width == 23


def test_slot_column_fits_a_long_nickname():
    """A nickname of 15 characters ("Placeholder Pip") under "Tickets" gives a width of 17."""
    # Arrange
    # Tickets needs 1 on Friday 14:00-15:00: one column C with the short header "Tickets", so
    # only the nickname below it can make the column this wide.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Placeholder Pip", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    assert sheet.column_dimensions["C"].width == 17


def test_slot_column_with_only_short_texts_gets_the_minimum():
    """"Tickets" and "Mock Mane" (9 + 2 = 11) still give the minimum width of 12."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    assert sheet.column_dimensions["C"].width == 12


# Header: row 1 (Day, Time, the slot headers) bold; the slot headers centred and in their
# post's colour (its own, else one from the palette, like on the other tabs); Day and Time
# without fill and left-aligned. Only the header has colours. Read with cell.font.b,
# cell.alignment.horizontal and _fill_colour(cell).
# In each test the demand is Friday 14:00-15:00 (blocks 32-35); with the margin of half an
# hour, row 2 is 13:30 and row 4 is 14:00, the first row with a nickname.

def test_header_row_is_bold():
    """Day, Time and every slot header in row 1 are bold."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
        demand[("Infobooth", block)] = 1
    problem = _problem(["Tickets", "Infobooth"], demand)
    schedule = Schedule(assignments=set())

    expected = []
    for _ in range(5):            # Day, Time, Tickets 1, Tickets 2, Infobooth
        expected.append(True)

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for column in range(1, 6):
        result.append(sheet.cell(row=1, column=column).font.b)
    assert result == expected


def test_rows_below_the_header_are_not_bold():
    """The day, the time and the nickname in a row below the header are not bold."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    expected = [False, False, False]    # Day, Time, Tickets

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # Row 4 = Friday 14:00, with Mock Mane in column C.
    sheet = workbook["Post schedule"]
    result = []
    for column in range(1, 4):
        result.append(sheet.cell(row=4, column=column).font.b)
    assert result == expected


def test_slot_headers_are_centred():
    """Every slot header in row 1 is centred."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
        demand[("Infobooth", block)] = 1
    problem = _problem(["Tickets", "Infobooth"], demand)
    schedule = Schedule(assignments=set())

    expected = []
    for _ in range(3):            # Tickets 1, Tickets 2, Infobooth (columns C-E)
        expected.append("center")

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for column in range(3, 6):
        result.append(sheet.cell(row=1, column=column).alignment.horizontal)
    assert result == expected


def test_day_and_time_headers_keep_the_default_alignment():
    """Day and Time in row 1 are not centred: they keep the default alignment (left)."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=set())

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # The default alignment has no horizontal value at all (None), so text is on the left.
    sheet = workbook["Post schedule"]
    assert sheet["A1"].alignment.horizontal is None
    assert sheet["B1"].alignment.horizontal is None


def test_each_slot_header_has_its_posts_colour():
    """Every slot header has its post's colour: both Tickets slots the same, Infobooth its own."""
    # Arrange
    # Tickets needs 2 (columns C and D), Infobooth 1 (column E). The posts are made here
    # instead of with _problem, because they need a group and a colour.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 2
        demand[("Infobooth", block)] = 1
    posts = [Post("Tickets", group="Ticketing", colour="C9DAF8"),
             Post("Infobooth", group="Infobooth", colour="D9EAD3")]
    problem = Problem(volunteers=[], posts=posts, demand=demand, settings=RULES)
    schedule = Schedule(assignments=set())

    expected = ["C9DAF8", "C9DAF8", "D9EAD3"]    # Tickets 1, Tickets 2, Infobooth

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for column in range(3, 6):
        result.append(_fill_colour(sheet.cell(row=1, column=column)))
    assert result == expected


def test_slot_header_of_a_post_without_a_colour_gets_a_palette_colour():
    """A post without a colour gets the first palette colour, the same as on the other tabs."""
    # Arrange
    # Tickets has no group and no colour, and it is the only post, so it gets PALETTE[0].
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=set())

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    header_colour = _fill_colour(sheet["C1"])
    assert header_colour == PALETTE[0]


def test_day_and_time_headers_have_no_fill():
    """Day and Time in row 1 have no colour."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=set())

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    assert _fill_colour(sheet["A1"]) is None
    assert _fill_colour(sheet["B1"]) is None


def test_nickname_cell_has_no_fill():
    """The post colour stays in the header: a cell with a nickname below it has no fill."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    posts = [Post("Tickets", group="Ticketing", colour="C9DAF8")]
    problem = Problem(volunteers=[], posts=posts, demand=demand, settings=RULES)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # Row 4 = Friday 14:00, with Mock Mane in column C.
    sheet = workbook["Post schedule"]
    nickname_colour = _fill_colour(sheet["C4"])
    assert nickname_colour is None


# Greys: a slot cell is dark grey (A6A6A6) where its post is closed, light grey (D9D9D9)
# where the post is open but needs fewer people than this slot, and white where the slot is
# needed (see test_nickname_cell_has_no_fill). Which colour is slot_colour's job (tested in
# test_write_helpers.py); these tests check that the tab uses it on the right cells.
# Most use _demand_and_schedule_for_the_greys (rows and columns: see its docstring).

def test_cell_of_a_closed_post_is_dark_grey():
    """Infobooth at 14:00, before it opens, is dark grey."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem, schedule = _demand_and_schedule_for_the_greys()

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # E4 = Infobooth at 14:00.
    sheet = workbook["Post schedule"]
    colour = _fill_colour(sheet["E4"])
    assert colour == "A6A6A6"


def test_cell_of_a_slot_not_needed_then_is_light_grey():
    """Tickets 2 at 14:30, when Tickets needs only 1 person, is light grey."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem, schedule = _demand_and_schedule_for_the_greys()

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # D6 = Tickets 2 at 14:30.
    sheet = workbook["Post schedule"]
    colour = _fill_colour(sheet["D6"])
    assert colour == "D9D9D9"


def test_margin_row_is_dark_grey_in_every_slot_column():
    """In the margin row before the demand (13:30) every slot column is dark grey."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem, schedule = _demand_and_schedule_for_the_greys()

    expected = []
    for _ in range(3):            # Tickets 1, Tickets 2, Infobooth (columns C-E)
        expected.append("A6A6A6")

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    # Row 2 = 13:30, the margin row.
    sheet = workbook["Post schedule"]
    result = []
    for column in range(3, 6):
        result.append(_fill_colour(sheet.cell(row=2, column=column)))
    assert result == expected


def test_gap_in_a_days_demand_is_dark_grey():
    """When a post closes for an hour and opens again, the rows in between are dark grey."""
    # Arrange
    # Tickets needs 1 at 14:00-15:00 (blocks 32-35) and 16:00-17:00 (blocks 40-43), closed
    # 15:00-16:00 (blocks 36-39). The rows start at 13:30 (block 30, row 2), so block 36 is
    # row 8 and block 39 is row 11.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    for block in range(40, 44):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36)
                        | _works("Mock Mane", "Tickets", 40, 44))

    expected = []
    for _ in range(8, 12):        # the four rows of the gap, 15:00-15:45
        expected.append("A6A6A6")

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(8, 12):
        result.append(_fill_colour(sheet.cell(row=row, column=3)))
    assert result == expected


def test_day_and_time_cells_have_no_fill():
    """Without meal windows, Day and Time stay white in every row (also margins, greys)."""
    # Arrange
    workbook = openpyxl.Workbook()
    problem, schedule = _demand_and_schedule_for_the_greys()

    expected = []
    for _ in range(2, 10):        # rows 2-9 (13:30-15:15), each with Day and Time
        expected.append((None, None))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(2, 10):
        result.append((_fill_colour(sheet.cell(row=row, column=1)),
                       _fill_colour(sheet.cell(row=row, column=2))))
    assert result == expected


# Day lines: a medium line above the first row of each day except the first, across the whole
# width. How it is drawn is add_day_lines' job (tested in test_layout.py); this test checks
# that the tab uses it.

def test_first_row_of_a_new_day_has_a_medium_line_across_the_tab():
    """The first Saturday row has a medium line on top in every column: Day, Time, Tickets."""
    # Arrange
    # Tickets needs 1 on Friday and on Saturday 14:00-15:00 (blocks 32-35 and 128-131). With
    # the margin of half an hour, Friday has rows 2-9 (13:30-15:15) and Saturday starts in
    # row 10 (13:30).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    for block in range(128, 132):
        demand[("Tickets", block)] = 1
    problem = _problem(["Tickets"], demand)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 32, 36)
                        | _works("Mock Mane", "Tickets", 128, 132))

    expected = []
    for _ in range(1, 4):         # columns A-C
        expected.append("medium")

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for column in range(1, 4):
        result.append(sheet.cell(row=10, column=column).border.top.style)
    assert result == expected


# Meal times: Day and Time are light orange (MEAL_COLOUR) in a row whose block is in a meal
# window. Whether a block is meal time is is_meal_time's job (tested in test_time_blocks.py);
# these tests check that the tab asks it per row of one block, and colours only Day and Time.
# Without meal windows: see test_day_and_time_cells_have_no_fill.

def test_day_and_time_are_light_orange_during_a_meal_window():
    """With Friday lunch 12:00-13:00, Day and Time are light orange from 12:00 to 12:45."""
    # Arrange
    # Tickets needs 1 on Friday 11:30-13:30 (blocks 22-29). With the margin of half an hour
    # the rows are 11:00-14:00 (blocks 20-31): row 2 = 11:00, row 6 = 12:00, row 13 = 13:45.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(22, 30):
        demand[("Tickets", block)] = 1
    problem = Problem(volunteers=[], posts=[Post("Tickets")], demand=demand,
                      settings=MEAL_RULES)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 22, 30))

    expected = []
    for block in range(20, 24):   # 11:00-11:45: before lunch
        expected.append((None, None))
    for block in range(24, 28):   # 12:00-12:45: lunch
        expected.append((MEAL_COLOUR, MEAL_COLOUR))
    for block in range(28, 32):   # 13:00-13:45: after lunch (13:00 is the window's end)
        expected.append((None, None))

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = []
    for row in range(2, 14):
        result.append((_fill_colour(sheet.cell(row=row, column=1)),
                       _fill_colour(sheet.cell(row=row, column=2))))
    assert result == expected


def test_slot_cells_of_a_meal_row_keep_their_own_colour():
    """In meal rows, a closed slot stays dark grey and a nickname cell stays white."""
    # Arrange
    # Tickets needs 1 on Friday 12:30-13:00 (blocks 26-27), Mock Mane works it. With the
    # margin the rows are 12:00-13:15 (blocks 24-29): row 2 = 12:00 (closed, in the lunch
    # window), row 4 = 12:30 (Mock Mane, in the lunch window).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(26, 28):
        demand[("Tickets", block)] = 1
    problem = Problem(volunteers=[], posts=[Post("Tickets")], demand=demand,
                      settings=MEAL_RULES)
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 26, 28))

    expected = ["A6A6A6", None]   # C2 closed, C4 Mock Mane

    # Act
    create_post_schedule_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Post schedule"]
    result = [_fill_colour(sheet["C2"]), _fill_colour(sheet["C4"])]
    assert result == expected
