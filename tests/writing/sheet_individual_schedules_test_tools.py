"""Shared test tools for the tests of the tab "Individual schedules".

Not a test file itself (no test_ prefix, so pytest does not collect it): the settings,
layout constants, builders of test input (make_...) and readers of cell formatting that
the test_individual_schedules_sheet_*.py files share.
"""
from openpyxl.cell.cell import Cell
from openpyxl.cell.rich_text import CellRichText, TextBlock

from scheduler.model import Post, Problem, Settings, Volunteer, all_blocks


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


def make_volunteer(name: str, available_blocks: set[int], team: str = "") -> Volunteer:
    """A volunteer who can do every post in these tests; name, availability and team matter."""
    return Volunteer(name=name,
                     skills={"Tickets": 1, "Infobooth": 1},
                     available_blocks=available_blocks,
                     team=team)


def make_problem(volunteers: list[Volunteer],
                 demand: dict[tuple[str, int], int],
                 settings: Settings = RULES,
                 posts: list[Post] | None = None,
                 team_colours: dict[str, str] | None = None) -> Problem:
    """A problem with these volunteers and this demand.

    The posts are Tickets (group Ticketing, colour C9DAF8) and Infobooth (group Infobooth,
    colour AABBCC), unless other posts are given; there are no team colours unless they
    are given.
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


def make_assignments(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last.

    Uses the same convention as range(): block_after_last itself is not included.
    """
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


def bold_parts(cell: Cell) -> list[str]:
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


def border_sides(cell: Cell) -> set[str]:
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


def fill_colour(cell: Cell) -> str | None:
    """The fill colour of the cell as "RRGGBB", or None when the cell has no fill.

    openpyxl stores a colour as "AARRGGBB" (e.g. "D9D9D9" becomes "00D9D9D9"), so only the
    last six characters are kept.
    """
    # Every cell has a fill object, also an untouched one: then its fill_type is None.
    if cell.fill.fill_type is None:
        return None
    return cell.fill.fgColor.rgb[-6:]
