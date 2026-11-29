"""Tests of create_full_overview_sheet: the tab "Full overview" written into a workbook."""
import openpyxl
import pytest
from openpyxl.cell.cell import Cell

from scheduler.model import Post, Problem, Schedule, Settings, Volunteer, all_blocks
from scheduler.writing.full_overview_sheet import (BLACK, GREY, create_full_overview_sheet)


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

def test_sheet_is_called_full_overview():
    """The function adds a tab called "Full overview" to the workbook."""
    # Idea: one volunteer, Tickets Friday 14:00-15:00; "Full overview" in sheetnames.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_existing_full_overview_tab_raises_value_error():
    """A workbook that already has the tab is refused (e.g. the function was called twice)."""
    # Idea: call it twice; the second call raises ValueError mentioning "Full overview".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_names_column_and_header_rows_are_frozen():
    """Panes are frozen at B3: the name column and the two header rows stay in view."""
    # Idea: sheet.freeze_panes == "B3".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# The header rows and columns

def test_second_row_has_name_and_the_time_of_every_column():
    """A2 says "Name", then row 2 has the time of every block column of the day."""
    # Idea: demand Friday 14:00-15:00 -> row 2 = ["Name", "14:00", "14:15", "14:30", "14:45"].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_first_row_has_the_day_above_every_whole_hour():
    """Row 1 has the day name above each whole hour, and nothing above the other quarters."""
    # Idea: demand Friday 14:00-16:00 -> row 1 from column B = ["Friday", None, None, None,
    # "Friday", None, None, None].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_days_are_separated_by_a_black_column():
    """Between two days there is one empty black column, then the next day starts."""
    # Idea: demand Friday 14:00-15:00 and Saturday 10:00-11:00 -> columns B-E Friday, F the
    # separator (no time in row 2, black fill in rows 1-3), G "10:00".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_whole_hours_have_a_thick_line_on_the_left():
    """A free cell at a whole hour has a thick left border; the other quarters have none."""
    # Idea: demand Friday 14:00-16:00, Mock Mane free: the 15:00 cell (column F) has a
    # "medium" left side, the 15:15 cell (column G) no left side.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# The name column

def test_volunteers_are_listed_a_to_z_with_their_team_below_the_name():
    """Column A lists the volunteers A-Z from row 3, each with "(team)" on a second line."""
    # Idea: Mock Mane (Ticketing), Dummy Dash (no team), Testy Hooves (Infobooth), given in
    # that order -> ["Dummy Dash", "Mock Mane\n(Ticketing)", "Testy Hooves\n(Infobooth)"]
    # (compare str() of the cell values: the name is bold, so they may be rich text).
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_name_cell_has_the_team_colour():
    """The name cell is filled with the team's colour; no team or no colour means no fill."""
    # Idea: Mock Mane (Ticketing, colour C9DAF8), Testy Hooves (Gopher, no colour), Dummy Dash
    # (no team) -> fills [None, "C9DAF8", None] in A-Z order.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# The shifts

def test_shift_text_is_in_its_first_cell_only():
    """The first cell of a shift holds the post and times; its other cells are empty."""
    # Idea: Mock Mane Tickets Friday 14:00-15:00 (blocks 32-35, columns B-E) ->
    # ["Tickets\n14:00-15:00", None, None, None].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_every_cell_of_a_shift_has_the_post_colour():
    """All cells of the shift are filled with the colour of its post."""
    # Idea: as above -> fills ["C9DAF8"] * 4.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_text_is_centred_across_the_shift_without_merging():
    """Every cell of the shift is aligned "centerContinuous" and no cells are merged."""
    # Idea: horizontal alignment of the 4 cells all "centerContinuous";
    # sheet.merged_cells.ranges is empty.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_has_an_outside_border():
    """First cell top/bottom/left, middle cells top/bottom, last cell top/bottom/right."""
    # Idea: Tickets 14:00-15:00 -> [{"top", "bottom", "left"}, {"top", "bottom"},
    # {"top", "bottom"}, {"top", "bottom", "right"}].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_one_block_shift_has_a_border_on_all_four_sides():
    """A shift of a single block has a border on every side of its one cell."""
    # Idea: Tickets Friday 14:00-14:15 (block 32) -> {"top", "bottom", "left", "right"}.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


@pytest.mark.parametrize("block_after_last, expected", [(36, 9), (35, 7)],
                         ids=["4 blocks", "3 blocks"])
def test_short_shifts_get_a_smaller_font(block_after_last: int, expected: int):
    """A shift of 4 blocks or more is written in font size 9, a shorter one in size 7."""
    # Idea: Tickets from block 32 to block_after_last -> font size of the first cell.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_shift_across_the_day_boundary_shows_in_both_days():
    """A shift across 06:00 is drawn in both days, each piece with the whole shift's times."""
    # Idea: demand Friday 05:00 to Saturday 07:00 (blocks 92-99); the first cell of each day's
    # piece says "Tickets\n05:00-07:00".
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


# Free cells

def test_free_cell_is_white_when_the_volunteer_could_work():
    """A free cell of a volunteer who is available while the convention is on has no fill."""
    # Idea: Testy Hooves (available all weekend) free while Mock Mane works -> fills [None].
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")


def test_free_cell_is_grey_when_the_volunteer_is_not_available():
    """A free cell of a volunteer who is not available then is grey."""
    # Idea: Testy Hooves available only on Saturday, Friday demand -> GREY.
    # Arrange

    # Act

    # Assert
    pytest.skip("not written yet")
