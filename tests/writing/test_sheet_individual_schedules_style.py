"""Tests of the tab "Individual schedules": colours, column widths, text alignment, header style."""
import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.model import Post, Problem, Schedule, Settings
from scheduler.writing.colours import MEAL_COLOUR, PALETTE
from scheduler.writing.sheet_individual_schedules import create_individual_schedules_sheet
from tests.writing.sheet_individual_schedules_test_tools import (ALL_DAYS, FIRST_ROW,
                                                                 FIRST_VOLUNTEER_COLUMN, RULES,
                                                                 TEAM_ROW,
                                                                 border_sides, fill_colour,
                                                                 make_assignments, make_problem,
                                                                 make_volunteer)

# Friday lunch 12:15-13:00 (blocks 25-27), for the meal time tests. It starts on :15, so the
# 12:00 row is meal time only through its second block (25).
MEAL_RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                      days=("Friday", "Saturday", "Sunday"),
                      meal_windows=(("Friday lunch", 25, 28),))


# Colours

def test_every_cell_of_a_box_has_its_posts_colour():
    """The top, middle and bottom cells of a box are filled with the colour of its post."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15): a box of four rows (08:00, 08:30, 09:00, 09:30).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           posts=[Post("Tickets", colour="C9DAF8"), Post("Infobooth")])
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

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
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_one_row_box_has_its_posts_colour():
    """The single cell of a one-row box is filled with the colour of its post."""
    # Arrange
    # Tickets Friday 14:00-14:30 (blocks 32-33): a box of one row.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 34):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           posts=[Post(name="Tickets", colour="C9DAF8")])
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 34))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (13:30), so the box is the row below it.
    sheet = workbook["Individual schedules"]
    box_colour = fill_colour(sheet.cell(row=FIRST_ROW + 1, column=FIRST_VOLUNTEER_COLUMN))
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
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           posts=[Post("Tickets", colour="C9DAF8"),
                                  Post("Infobooth", colour="AABBCC")])
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16)
                        | make_assignments("Mock Mane", "Infobooth", 16, 24))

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
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_box_at_a_post_without_a_colour_gets_a_palette_colour():
    """A box at a post without a colour gets a palette colour, the same as on the UKPC tab."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15) at a post without a colour: a box of four rows. It is
    # the only post, so its colour is the first one of the palette.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           posts=[Post("Tickets")])
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    expected = []
    for _ in range(4):            # top, two middle cells, bottom
        expected.append(PALETTE[0])

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (07:30), so the box is in the four rows below it.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 5):
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_boxes_at_two_posts_without_a_colour_get_different_palette_colours():
    """Two posts without a group or colour each get their own palette colour, in post order."""
    # Arrange
    # Tickets 08:00-10:00 (blocks 8-15), then straight on Infobooth 10:00-12:00 (16-23). Both
    # posts have no group and no colour, so each is a group of its own: Tickets gets the
    # first palette colour, Infobooth the second.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    for block in range(16, 24):
        demand[("Infobooth", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           posts=[Post("Tickets"), Post("Infobooth")])
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16)
                        | make_assignments("Mock Mane", "Infobooth", 16, 24))

    expected = []
    for _ in range(4):            # the Tickets box: 08:00-09:30
        expected.append(PALETTE[0])
    for _ in range(4):            # the Infobooth box: 10:00-11:30
        expected.append(PALETTE[1])

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # FIRST_ROW is the margin row (07:30), so the boxes are in the eight rows below it.
    sheet = workbook["Individual schedules"]
    result = []
    for row in range(FIRST_ROW + 1, FIRST_ROW + 9):
        result.append(fill_colour(sheet.cell(row=row, column=FIRST_VOLUNTEER_COLUMN)))
    assert result == expected


def test_team_label_is_in_column_b_of_the_team_row():
    """Cell B2 says "Team", so row 2 explains itself."""
    # Arrange
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS,
                                                      team="Ticketing"),
                                       make_volunteer(name="Testy Hooves",
                                                      available_blocks=ALL_DAYS,
                                                      team="Infobooth")],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS,
                                                      team="Ticketing")],
                           demand=demand,
                           team_colours={"Ticketing": "C9DAF8"})
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    team_colour = fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN))
    assert team_colour == "C9DAF8"


def test_team_without_a_colour_gets_a_palette_colour():
    """A team without a colour on the Teams tab gets a palette colour in its team cell."""
    # Arrange
    # Ticketing is on the Teams tab, but without a colour. It is the only team, so its
    # colour is the first one of the palette.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS,
                                                      team="Ticketing")],
                           demand=demand,
                           team_colours={"Ticketing": ""})
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    team_colour = fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN))
    assert team_colour == PALETTE[0]


def test_teams_without_a_colour_get_palette_colours_in_the_order_of_the_teams_tab():
    """Teams without a colour get the palette colours in the order of the Teams tab."""
    # Arrange
    # Ticketing comes first on the Teams tab, so it gets the first palette colour and
    # Infobooth the second. The columns are in alphabetical order, so Mock Mane (Infobooth)
    # comes first: colours given in column order would be the other way round.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS,
                                                      team="Infobooth"),
                                       make_volunteer(name="Testy Hooves",
                                                      available_blocks=ALL_DAYS,
                                                      team="Ticketing")],
                           demand=demand,
                           team_colours={"Ticketing": "", "Infobooth": ""})
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    expected = {"Mock Mane": PALETTE[1],
                "Testy Hooves": PALETTE[0]}

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # Every volunteer column, up to and including the last one (max_column).
    sheet = workbook["Individual schedules"]
    result = {}
    for column in range(FIRST_VOLUNTEER_COLUMN, sheet.max_column + 1):
        volunteer_name = sheet.cell(row=1, column=column).value
        team_colour = fill_colour(sheet.cell(row=TEAM_ROW, column=column))
        result[volunteer_name] = team_colour
    assert result == expected


def test_volunteer_without_a_team_has_an_empty_team_cell():
    """A volunteer without a team gets an empty team cell without fill."""
    # Arrange
    # Mock Mane has no team; the team colours are there, but none belongs to Mock Mane.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(8, 16):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS)],
                           demand=demand,
                           team_colours={"Ticketing": "C9DAF8",
                                         "Infobooth": "AABBCC"})
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 8, 16))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # An empty cell has the value None (str(None) would be "None", so no str() here).
    sheet = workbook["Individual schedules"]
    assert sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN).value is None
    assert fill_colour(sheet.cell(row=TEAM_ROW, column=FIRST_VOLUNTEER_COLUMN)) is None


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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane", available_blocks=ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))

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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS),
                                       make_volunteer(name="Testy Hooves",
                                                      available_blocks=ALL_DAYS)],
                           demand=demand,
                           posts=[Post(name="Tickets"), Post(name="Event setup - Panel")])
    schedule = Schedule(assignments=(make_assignments("Mock Mane", "Event setup - Panel", 32, 40)
                                     | make_assignments("Testy Hooves", "Tickets", 32, 40)))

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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane", available_blocks=ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Infobooth", 32, 34))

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
    problem = make_problem(volunteers=[make_volunteer(name="Placeholder Pip",
                                                      available_blocks=ALL_DAYS)],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Placeholder Pip", "Tickets", 32, 40))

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
    problem = make_problem(volunteers=[make_volunteer(name="Mock Mane",
                                                      available_blocks=ALL_DAYS,
                                                      team="Event assistance")],
                           demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 40))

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
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 40))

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
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 40))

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
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Infobooth", 32, 34))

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
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 40))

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
# cell.alignment.horizontal and border_sides(cell).

def _header_test_input() -> tuple[openpyxl.Workbook, Problem, Schedule]:
    """The input of every header test: an empty workbook, a problem and a schedule.

    Mock Mane (team Ticketing) works Tickets 14:00-15:00 (blocks 32-35), so the tab has a
    nickname in C1, a team in C2 and rows from FIRST_ROW (the margin row, 13:30) on.
    """
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS, team="Ticketing")],
                           demand=demand,
                           team_colours={"Ticketing": "C9DAF8"})
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36))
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


def test_day_time_and_team_labels_keep_the_default_alignment():
    """A1 (Day), B1 (Time) and B2 (Team) are not centred: they keep the default, on the left."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    # The default alignment has horizontal None ("general": Excel puts text on the left).
    sheet = workbook["Individual schedules"]
    assert sheet["A1"].alignment.horizontal is None
    assert sheet["B1"].alignment.horizontal is None
    assert sheet["B2"].alignment.horizontal is None


def test_team_row_has_a_line_below_it():
    """B2 and C2 have a border at the bottom, separating the header from the schedule."""
    # Arrange
    workbook, problem, schedule = _header_test_input()

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    assert "bottom" in border_sides(sheet["B2"])
    assert "bottom" in border_sides(sheet["C2"])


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


# Day lines: a medium line above the first row of each day except the first, across the whole
# width, drawn after the boxes. How it is drawn is add_day_lines' job (tested in
# test_layout.py); this test checks that the tab uses it, and after the boxes.

def test_first_row_of_a_new_day_has_a_medium_line_across_the_tab_also_over_a_box():
    """The first Saturday row has a medium line on top in every column, also over a box."""
    # Arrange
    # Tickets needs 1 on Friday 14:00-15:00 (blocks 32-35) and Saturday 06:00-07:00 (blocks
    # 96-99). Friday has rows 3-6 (13:30-15:00, with the margin row on each side). Saturday
    # starts at 06:00 itself (no margin before the start of the day), so its first row is
    # row 7, and Mock Mane's Saturday box starts there with its own thin top line: drawn
    # after the day line, it would replace it.
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(32, 36):
        demand[("Tickets", block)] = 1
    for block in range(96, 100):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)], demand=demand)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 32, 36)
                        | make_assignments("Mock Mane", "Tickets", 96, 100))

    expected = []
    for _ in range(1, 4):         # columns A-C: Day, Time, Mock Mane
        expected.append("medium")

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = []
    for column in range(1, 4):
        result.append(sheet.cell(row=7, column=column).border.top.style)
    assert result == expected


# Meal times: Day and Time are light orange (MEAL_COLOUR) in a half-hour row with either of its
# two blocks in a meal window. Whether that is meal time is is_meal_time's job (tested in
# test_time_blocks.py); these tests check that the tab asks it for both blocks of a row, and
# colours only Day and Time. Most use _meal_test_input.

def _meal_test_input(settings: Settings) -> tuple[openpyxl.Workbook, Problem, Schedule]:
    """An empty workbook, and Tickets on Friday 11:30-13:30 worked by Mock Mane.

    Demand at Tickets 11:30-13:30 (blocks 22-29). With the margin of one row, the rows are
    11:00-13:30 (blocks 20, 22, ..., 30): FIRST_ROW = 11:00, FIRST_ROW + 2 = 12:00,
    FIRST_ROW + 5 = 13:30.
    """
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(22, 30):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Mock Mane", ALL_DAYS)],
                           demand=demand,
                           settings=settings)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 22, 30))
    return workbook, problem, schedule


def _day_and_time_colours(sheet: Worksheet) -> list[tuple[str | None, str | None]]:
    """The fill colours of Day and Time in the six rows of _meal_test_input, top to bottom."""
    colours = []
    for row in range(FIRST_ROW, FIRST_ROW + 6):
        colours.append((fill_colour(sheet.cell(row=row, column=1)),
                        fill_colour(sheet.cell(row=row, column=2))))
    return colours


def test_day_and_time_are_light_orange_during_a_meal_window():
    """With Friday lunch 12:15-13:00, Day and Time are light orange in the rows 12:00, 12:30."""
    # Arrange
    workbook, problem, schedule = _meal_test_input(MEAL_RULES)

    expected = []
    for row in range(20, 24, 2):  # 11:00, 11:30: before lunch
        expected.append((None, None))
    for row in range(24, 28, 2):  # 12:00 (only its 12:15 block is lunch), 12:30
        expected.append((MEAL_COLOUR, MEAL_COLOUR))
    for row in range(28, 32, 2):  # 13:00 (the window's end), 13:30: after lunch
        expected.append((None, None))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    result = _day_and_time_colours(workbook["Individual schedules"])
    assert result == expected


def test_day_and_time_have_no_fill_without_meal_windows():
    """Without meal windows, Day and Time have no fill in any row."""
    # Arrange
    # RULES (from the test tools) has no meal windows.
    workbook, problem, schedule = _meal_test_input(RULES)

    expected = []
    for row in range(20, 32, 2):  # 11:00-13:30
        expected.append((None, None))

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    result = _day_and_time_colours(workbook["Individual schedules"])
    assert result == expected


def test_free_cell_of_a_meal_row_keeps_its_colour():
    """In a meal row a free cell stays white or grey and a box keeps its post's colour."""
    # Arrange
    # Tickets needs 1 on Friday 11:30-13:30 (rows 11:00-13:30 with the margin; 12:30 =
    # FIRST_ROW + 3, a meal row). Columns in alphabetical order: Dummy Dash (never
    # available: grey), Mock Mane (works Tickets 12:00-13:00: a box in Tickets' C9DAF8),
    # Testy Hooves (available, not working: white).
    workbook = openpyxl.Workbook()
    demand = {}
    for block in range(22, 30):
        demand[("Tickets", block)] = 1
    problem = make_problem(volunteers=[make_volunteer("Dummy Dash", set()),
                                       make_volunteer("Mock Mane", ALL_DAYS),
                                       make_volunteer("Testy Hooves", ALL_DAYS)],
                           demand=demand,
                           settings=MEAL_RULES)
    schedule = Schedule(assignments=make_assignments("Mock Mane", "Tickets", 24, 28))

    expected = ["D9D9D9", "C9DAF8", None]

    # Act
    create_individual_schedules_sheet(workbook, problem, schedule)

    # Assert
    sheet = workbook["Individual schedules"]
    result = []
    for column in range(FIRST_VOLUNTEER_COLUMN, FIRST_VOLUNTEER_COLUMN + 3):
        result.append(fill_colour(sheet.cell(row=FIRST_ROW + 3, column=column)))
    assert result == expected
