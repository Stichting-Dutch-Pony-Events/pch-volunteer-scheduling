"""The tab "Post schedule" of the output workbook: one row per block, one column per post slot.

create_post_schedule_sheet first, then the helpers it uses. The public helpers are plain
functions without openpyxl, so they can be tested without writing a file; _style_header
styles the sheet itself.
"""
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.debug import debug_print
from scheduler.model import BLOCKS_PER_DAY, Problem, Schedule, day_and_time_of, is_meal_time
from scheduler.writing.colours import MEAL_COLOUR, fill, post_colours
from scheduler.writing.layout import add_day_lines, fit_column_width

# Empty rows before and after each day's demand, in blocks (2 = half an hour), so the days
# are clearly separated.
MARGIN_BLOCKS = 2

# The first row below the header.
FIRST_ROW = 2

# Column widths, in Excel's unit (about one character of the default font).
DAY_COLUMN_WIDTH = 10
TIME_COLUMN_WIDTH = 7
MIN_COLUMN_WIDTH = 12   # a short slot header such as "Tickets 1" always fits
MAX_COLUMN_WIDTH = 25   # a longer text is cut off; widen the column by hand if needed
COLUMN_PADDING = 2      # a little room on both sides of the longest text

# The header: row 1 (Day, Time, the slot headers) bold; the slot headers centred above
# their column (Day and Time stay left, like the days and times below them).
HEADER_FONT = Font(bold=True)
HEADER_ALIGNMENT = Alignment(horizontal="center")

# The body: a slot cell is dark grey where its post is closed, light grey where the post
# is open but needs fewer people than this slot number, and white (no fill) where the
# slot is needed (then it always has a nickname: the demand is met exactly).
CLOSED_GREY = "A6A6A6"
NOT_NEEDED_GREY = "D9D9D9"

# The fills of the body, made once and shared by every cell: a new fill per cell would make
# openpyxl compare it with all fills it already knows, every time (slow on a large tab).
# SLOT_FILLS has a fill for every colour slot_colour can give.
MEAL_FILL = fill(MEAL_COLOUR)
SLOT_FILLS = {CLOSED_GREY: fill(CLOSED_GREY),
              NOT_NEEDED_GREY: fill(NOT_NEEDED_GREY),
              "": fill("")}


def create_post_schedule_sheet(workbook: Workbook, problem: Problem, schedule: Schedule) -> None:
    """Add the tab "Post schedule" to the workbook: one row per block, one column per post slot.

    Row 1 is the header: Day, Time, then one column per (post, slot) from slot_columns.
    Below it one row per block from rows_to_show (with MARGIN_BLOCKS empty rows before and
    after each day's demand), with the day and time as text (night rows under their
    convention day) and the nickname of whoever sits in that slot, or an empty cell. Slot
    cells are dark grey where the post is closed and light grey where the slot is not needed
    then (slot_colour); a needed slot stays white.

    The header row is bold, each slot header centred and in its post's colour
    (_style_header). The header row and the Day and Time columns are frozen. Day and Time
    have fixed widths, each slot column fits its longest text (fit_column_width). A medium
    line runs above the first row of each day except the first (add_day_lines). Day and
    Time are light orange in a row whose block is in a meal window (is_meal_time). A workbook
    that already has a "Post schedule" tab is a ValueError (e.g. the function was called twice).
    """
    debug_print("create_post_schedule_sheet: creating tab Post schedule")
    # 1. Guard against duplicate sheets
    if "Post schedule" in workbook.sheetnames:
        raise ValueError("The workbook already has a 'Post schedule' tab.")
    sheet: Worksheet = workbook.create_sheet("Post schedule")

    # 2. Collect columns and names before the loops
    columns = slot_columns(problem)      # [("Tickets", 1), ("Tickets", 2), ("Infobooth", 1)]
    names = assign_slots(schedule)       # {("Tickets", 1, 32): "Mock Mane", ...}
    slot_count_per_post = {}             # {"Tickets": 2, "Infobooth": 1}
    for post, slot in columns:
        if post not in slot_count_per_post:
            slot_count_per_post[post] = 0
        slot_count_per_post[post] = slot_count_per_post[post] + 1

    # 3. The header row: Day, Time, then one header per column.
    header = ["Day", "Time"]
    for post, slot in columns:
        header.append(column_header(post, slot, slot_count_per_post[post]))
    sheet.append(header)

    # 3a. Header style: row 1 bold, posts centred, posts in their colour,
    _style_header(sheet, problem, columns)

    # 4. One row per block, Day and Time light orange at meal times, its slot cells grey or
    #    white. The cells follow the same columns list as the header, so each nickname lands
    #    under the right header. .get gives None (an empty cell) when nobody sits in that
    #    slot during this block. row_number counts along with the rows appended: asking
    #    openpyxl for sheet.max_row instead would search every cell written so far, each time
    #    (very slow on a large tab).
    for row_number, block in enumerate(rows_to_show(problem, margin=MARGIN_BLOCKS),
                                       start=FIRST_ROW):
        day, time = day_and_time_of(block, problem.settings)
        values = [day, time]
        for post, slot in columns:
            values.append(names.get((post, slot, block)))
        sheet.append(values)

        # Day and Time light orange when this block is in a meal window.
        if is_meal_time(first_block=block, block_after_last=block + 1,
                        settings=problem.settings):
            sheet.cell(row=row_number, column=1).fill = MEAL_FILL
            sheet.cell(row=row_number, column=2).fill = MEAL_FILL

        # The slot cells in their grey (closed / not needed) or white (needed): slot_colour
        # decides.
        for column, (post, slot) in enumerate(columns, start=3):
            colour = slot_colour(problem, post, slot, block)
            sheet.cell(row=row_number, column=column).fill = SLOT_FILLS[colour]

    # 5. Keep the header row and the Day and Time columns in view when scrolling.
    sheet.freeze_panes = "C2"

    # 6. Add column widths
    sheet.column_dimensions["A"].width = DAY_COLUMN_WIDTH
    sheet.column_dimensions["B"].width = TIME_COLUMN_WIDTH
    for column in range(3, sheet.max_column + 1):
        fit_column_width(sheet, column,
                         MIN_COLUMN_WIDTH, MAX_COLUMN_WIDTH, COLUMN_PADDING)

    # 7. A medium line above the first row of each day; last, so nothing overwrites it.
    add_day_lines(sheet, FIRST_ROW)


def slot_columns(problem: Problem) -> list[tuple[str, int]]:
    """The columns of the Post schedule tab after Day and Time: [(post, slot), ...], slots from 1.

    Posts in the order of problem.posts; each post gets as many columns as its highest
    demand at any block. A post without any demand gets no columns.
    Example: Tickets needs at most 2, Infobooth 1 -> [("Tickets", 1), ("Tickets", 2),
    ("Infobooth", 1)]
    """
    # 1. Check what the maximum demand per post is.
    max_demand_per_post = {}
    for post in problem.posts:
        for post_and_block, demand in problem.demand.items():
            if post.name == post_and_block[0] and demand > 0:
                if post.name not in max_demand_per_post:
                    max_demand_per_post[post.name] = demand
                elif max_demand_per_post[post.name] < demand:
                    max_demand_per_post[post.name] = demand

    # 2. Generate the required output
    slot_columns = []
    for post, max_demand in max_demand_per_post.items():
        for slot in range(1, max_demand + 1):
            slot_columns.append((post, slot))

    return slot_columns


def column_header(post: str, slot: int, slot_count: int) -> str:
    """The header text of one column: "Tickets 2", or just "Infobooth" if it has one slot."""
    # 1. Various checks
    if slot_count < 1:
        raise ValueError(f"Slotcount {slot_count} invalid. Needs to be at least 1.")
    if slot < 1:
        raise ValueError(f"Slot {slot} invalid. Needs to be at least 1.")
    if slot > slot_count:
        raise ValueError(f"Slot {slot} greater than slot_count {slot_count}.")
    if post == "":
        raise ValueError("Post can't be an empty string")

    # 2. return the header text
    if slot_count == 1:
        return post
    else:
        return post + " " + str(slot)


def _style_header(sheet: Worksheet, problem: Problem, columns: list[tuple[str, int]]) -> None:
    """Style the header row: all of it bold, the slot headers centred and each in its post's
    colour (its own, else one from the palette: post_colours).

    columns is the list of (post, slot) from slot_columns, in the order of the slot headers,
    which start in column C. The post comes from this list, not from the header text:
    "GoH Security 1" could be a post's name or slot 1 of "GoH Security".
    """
    # Row 1 bold: sheet[1] is every cell of row 1, so Day, Time and all slot headers.
    for cell in sheet[1]:
        cell.font = HEADER_FONT

    # Each slot header centred and in its post's colour; Day and Time keep the default.
    colour_of_post = post_colours(problem)
    for column, (post, slot) in enumerate(columns, start=3):   # the first slot is column C
        cell = sheet.cell(row=1, column=column)
        cell.alignment = HEADER_ALIGNMENT
        cell.fill = fill(colour_of_post[post])


def rows_to_show(problem: Problem, margin: int = 0) -> list[int]:
    """The blocks that get a row on the Post schedule tab, in time order.

    Per convention day: every block from the first to the last block with demand that day,
    gaps included, plus `margin` blocks before the first and after the last demand of that
    day, but never outside that day (so the margins of two days cannot overlap). A day
    without any demand gets no rows.
    """

    min_max_per_day = {}  # day: str -> (min_block: int, max_block: int)

    for post, block in problem.demand:
        day_number = block // BLOCKS_PER_DAY
        day = problem.settings.days[day_number]

        if day not in min_max_per_day:
            min_max_per_day[day] = (block, block)
            continue

        min_block, max_block = min_max_per_day[day]
        if block < min_block:
            min_max_per_day[day] = (block, max_block)
        elif block > max_block:
            min_max_per_day[day] = (min_block, block)

    # Add the margins, but stay within the day itself. A margin of 0 changes nothing.
    for day in min_max_per_day:
        old_min, old_max = min_max_per_day[day]
        day_number = problem.settings.days.index(day)

        minimum = max(old_min - margin, day_number * BLOCKS_PER_DAY)
        maximum = min(old_max + margin, (day_number + 1) * BLOCKS_PER_DAY - 1)

        min_max_per_day[day] = (minimum, maximum)

    blocks_to_show = []
    for day in problem.settings.days:          # Friday, Saturday, Sunday: time order
        if day in min_max_per_day:             # a day without demand gets no rows
            min_to_show, max_to_show = min_max_per_day[day]
            blocks_to_show.extend(range(min_to_show, max_to_show + 1))

    return blocks_to_show


def slot_colour(problem: Problem, post: str, slot: int, block: int) -> str:
    """The colour of the cell of this post's slot at this block, as "RRGGBB" or "" (white).

    CLOSED_GREY when the post needs nobody at this block (also in a margin row or a gap in
    the day's demand), NOT_NEEDED_GREY when it is open but needs fewer people than this
    slot number, "" when the slot is needed.
    """
    needed = problem.demand.get((post, block), 0)

    if needed == 0:
        return CLOSED_GREY
    elif slot > needed:
        return NOT_NEEDED_GREY
    else:
        return ""


def assign_slots(schedule: Schedule) -> dict[tuple[str, int, int], str]:
    """Who sits in which column of a post: {(post, slot, block): nickname}, slots from 1.

    Per post, block by block in time order: someone who also worked at this post in the
    previous block keeps their slot; everyone else is a newcomer and gets the lowest slot
    that is still free in this block (newcomers in the same block in name order). So a
    volunteer stays in one column for their whole shift at that post, with one exception:
    when the post needs fewer people, a stayer in a slot above the new number moves down
    to the lowest free slot (at that block only, never back in time).
    """
    # 1. Per post, per block: who works there. {"Tickets": {0: ["Mock Mane", ...], ...}}
    people = {}
    for name, post, block in schedule.assignments:
        if post not in people:
            people[post] = {}
        if block not in people[post]:
            people[post][block] = []
        people[post][block].append(name)

    slots = {}
    for post, people_per_block in people.items():
        previous_slots = {}   # name -> slot, in the block just before this one
        previous_block = None
        for block in sorted(people_per_block):
            # Only the block directly before counts: after a gap everyone is new.
            if previous_block != block - 1:
                previous_slots = {}

            names = sorted(people_per_block[block])   # name order for the newcomers
            current_slots = {}

            # 2. Who was here in the previous block keeps their slot.
            for name in names:
                if name in previous_slots:
                    current_slots[name] = previous_slots[name]

            # 3. A stayer in a slot above the number of people now working moves down to the
            #    lowest free slot, so no needed slot stays empty while a name sits in a slot
            #    that is no longer needed (light grey on the tab). This only happens when the
            #    post needs fewer people than in the block before (demand is always met
            #    exactly). Stayers move in the order of their old slots, before newcomers.
            stayers_above = []
            for name, slot in current_slots.items():
                if slot > len(names):
                    stayers_above.append(name)
            stayers_above.sort(key=lambda name: current_slots[name])
            for name in stayers_above:
                del current_slots[name]
            for name in stayers_above:
                slot = 1
                while slot in current_slots.values():
                    slot = slot + 1
                current_slots[name] = slot

            # 4. Everyone else gets the lowest slot that is still free in this block.
            for name in names:
                if name not in current_slots:
                    slot = 1
                    while slot in current_slots.values():
                        slot = slot + 1
                    current_slots[name] = slot

            for name, slot in current_slots.items():
                slots[(post, slot, block)] = name
            previous_slots = current_slots
            previous_block = block

    return slots
