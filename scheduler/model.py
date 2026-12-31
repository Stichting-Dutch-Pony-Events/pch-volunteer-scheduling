"""The data the scheduler works with: volunteers, posts, settings, the problem to solve
and the schedule that comes out, plus small helpers for blocks of time.
"""
from dataclasses import dataclass, field

# Time is measured in blocks of 15 minutes. Block 0 is 06:00 on the first day; a day
# runs from 06:00 to 06:00 the next morning, so it has 24 * 4 = 96 blocks.
MINUTES_PER_BLOCK = 15
BLOCKS_PER_DAY = 96
DAY_STARTS_AT_HOUR = 6

# The names that may be used in Settings.soft_rules to switch a soft rule on (each one is
# a function in solving/soft_rules.py). Settings refuses any other name, so a typo can't
# silently switch nothing on. Add the name here when adding a soft rule.
SOFT_RULE_NAMES = {"event_wishes", "fair_spread", "fewer_stretches", "preferred_max_stretch",
                   "round_times", "skill_score"}

# How much a volunteer wants to attend an event (the levels of a wish).
LIKE_TO_ATTEND = 1
REALLY_WANT = 2


def runs_of_consecutive_blocks(blocks) -> list[tuple[int, int]]:
    """Split blocks into runs of consecutive blocks, as (first_block, block_after_last).

    The blocks may be in any order; duplicates count once.
    Example: {0, 1, 2, 5, 6} -> [(0, 3), (5, 7)]
    """
    runs = []
    start = None      # first block of the run we are building
    previous = None   # the block we looked at just before this one
    for block in sorted(set(blocks)):
        if start is None:
            start = block
        elif block != previous + 1:
            runs.append((start, previous + 1))  # gap: close this run
            start = block                       # ...and start a new one
        previous = block

    if start is not None:
        runs.append((start, previous + 1))      # the last run has no gap after it
    return runs


# frozen=True: settings cannot be changed after creation. That also lets Python
# accept Settings() as the default value in Problem below.
@dataclass(frozen=True)
class Settings:
    """Limits and options for one scheduling run, read from the Settings tab."""
    min_stretch_minutes: int = 60
    """The shortest work stretch (continuous work, also across posts), in minutes."""
    max_stretch_minutes: int = 180
    """The longest work stretch (continuous work, also across posts), in minutes."""
    min_break_minutes: int = 30
    """The shortest break between two work stretches, in minutes."""
    days: tuple[str, ...] = ("Friday", "Saturday", "Sunday")
    """The convention days in order. The first one starts at block 0."""
    meal_windows: tuple[tuple[str, int, int], ...] = ()
    """The meal windows from the Settings tab, in the order of the rows: (row name, first
    block, block after the last), e.g. ("Saturday lunch", 120, 128). Empty = no meals. A
    tuple because Settings is frozen (a list could be changed)."""
    min_break_breakfast_minutes: int = 30
    """The shortest break each volunteer gets inside a breakfast window, in minutes;
    0 = no meal break for breakfast."""
    min_break_lunch_minutes: int = 30
    """The shortest break each volunteer gets inside a lunch window, in minutes;
    0 = no meal break for lunch."""
    min_break_dinner_minutes: int = 30
    """The shortest break each volunteer gets inside a dinner window, in minutes;
    0 = no meal break for dinner."""
    default_max_minutes_per_day: int | None = None
    """The default hour limit per convention day in minutes (None = no limit), for
    volunteers who have no limit of their own on the Volunteers tab. Only the reader uses
    it: the solver looks at the limits on each Volunteer."""
    default_max_minutes_total: int | None = None
    """The default hour limit over the whole convention in minutes (None = no limit), for
    volunteers who have no limit of their own on the Volunteers tab. Only the reader uses
    it: the solver looks at the limits on each Volunteer."""
    soft_rules: frozenset[str] = frozenset()
    """The soft rules that are switched on, by name (see SOFT_RULE_NAMES above).
    Empty by default: Settings() means hard rules only, so a test switches on exactly the
    soft rule it tests. A frozenset because Settings is frozen (a set could be changed)."""
    weight_skill_score_1: int = 6
    """Penalty points per time block (15 minutes) worked at a post where the volunteer has
    skill score 1. Lower = preferred, so score 3 costs the least."""
    weight_skill_score_2: int = 2
    """Penalty points per time block (15 minutes) worked at a post where the volunteer has
    skill score 2."""
    weight_skill_score_3: int = 0
    """Penalty points per time block (15 minutes) worked at a post where the volunteer has
    skill score 3 (their main role)."""
    weight_off_round_time: int = 10
    """Penalty points for each work stretch that starts or ends off the half-hour grid
    (on :15 or :45). Per start or end, not per block."""
    weight_work_stretch: int = 20
    """Penalty points for each work stretch, so the solver prefers fewer, longer stretches.
    Per stretch, not per block."""
    preferred_max_stretch_minutes: int = 120
    """A work stretch longer than this costs weight_over_preferred_stretch for every time
    block (15 minutes) beyond it."""
    weight_over_preferred_stretch: int = 6
    """Penalty points for every time block (15 minutes) of a work stretch beyond
    preferred_max_stretch_minutes."""
    weight_over_fair_share: int = 20
    """Penalty points for every time block (15 minutes) a volunteer works above their fair
    share of the work (see fair_share_targets in solving/soft_rules.py)."""
    weight_miss_really_want: int = 100
    """Penalty points for every time block (15 minutes) a volunteer works during an event
    they REALLY want to attend (see Volunteer.wishes)."""
    weight_miss_like_to_attend: int = 20
    """Penalty points for every time block (15 minutes) a volunteer works during an event
    they would like to attend (see Volunteer.wishes)."""

    def __post_init__(self) -> None:
        """Check the settings right after initialisation."""
        for name in self.soft_rules:
            if name not in SOFT_RULE_NAMES:
                raise ValueError(f"Unknown soft rule {name!r}. Known: "
                                 + ", ".join(sorted(SOFT_RULE_NAMES)))


@dataclass(kw_only=True)
class Volunteer:
    """A volunteer and the posts they may work."""
    name: str
    """The nickname used in the schedule."""
    team: str = ""
    """The team this volunteer belongs to, e.g. "Ticketing" (only for the output; "" = none)."""
    available_blocks: set[int]
    """The blocks this volunteer can work (empty = never). For the whole weekend use
    all_blocks(settings)."""
    max_minutes_per_day: int | None = None
    """The most this volunteer may work per convention day, in minutes (None = no limit).
    The workbook gives whole hours."""
    max_minutes_total: int | None = None
    """The most this volunteer may work over the whole convention, in minutes (None = no
    limit). The workbook gives whole hours."""
    skills: dict[str, int]
    """post -> skill level: 1 can, 2 good at it / likes it, 3 main role (missing = never)."""
    wishes: dict[str, int] = field(default_factory=dict)
    """event code -> how much they want to attend it: LIKE_TO_ATTEND or REALLY_WANT
    (an event that is not here = no wish)."""


@dataclass
class Post:
    """A place or task that needs volunteers, e.g. Tickets or Infobooth."""
    name: str
    """The name of the post, as on the Posts tab."""
    group: str = ""
    """The group this post belongs to, e.g. "Ticketing" ("" = none)."""
    colour: str = ""
    """The colour of the post in the output as six hex digits in capitals, e.g. "C9DAF8"
    ("" = no colour, white)."""


@dataclass(kw_only=True)
class Event:
    """An event of the convention (a panel, a workshop, the music night), from the Events tab."""
    code: str
    """Links the wishes to the event, e.g. "OPN" or "DR1": at least three characters,
    capital letters and digits, the first a letter; unique."""
    name: str
    """The name in the form ("" = the event was not on the form)."""
    room: str = ""
    """Where it takes place ("" = not given)."""
    first_block: int
    """The first block of the event (from Day and Start)."""
    block_after_last: int
    """The block just after the event (from Day and End): the event takes up first_block up
    to, not including, this block."""


@dataclass(kw_only=True)
class FixedShift:
    """A shift placed by hand on the Fixed tab: the solver must keep it."""
    volunteer_name: str
    """The nickname of the volunteer who works this shift."""
    post: str
    """The post of the shift."""
    first_block: int
    """The first block of the shift (from Day and Start)."""
    block_after_last: int
    """The block just after the shift (from Day and End): the shift takes up first_block up
    to, not including, this block."""


@dataclass(kw_only=True)
class Problem:
    """Everything the solver needs: who can work, where, and how many people when."""
    settings: Settings = Settings()
    """The limits and options of this run (the Settings tab)."""
    volunteers: list[Volunteer]
    """The volunteers, in the order of the Volunteers tab."""
    # field(default_factory=dict): every Problem gets its own new, empty dict. A plain
    # "= {}" would be one dict shared by all Problems, so dataclasses refuse it.
    team_colours: dict[str, str] = field(default_factory=dict)
    """team -> colour in the output as six hex digits in capitals ("" = no colour, white)."""
    posts: list[Post]
    """The posts, in the order of the Posts tab."""
    events: list[Event] = field(default_factory=list)
    """The events of the convention, in the order of the Events tab (codes are unique)."""
    demand: dict[tuple[str, int], int]
    """(post, block) -> number of volunteers needed (missing = closed)."""
    fixed_shifts: list[FixedShift] = field(default_factory=list)
    """The shifts placed by hand on the Fixed tab, in the order of the tab."""


@dataclass(frozen=True)
class SearchPoint:
    """One moment in CP-SAT's search, for the progress graph on the Summary tab."""
    seconds: float
    """How long CP-SAT had been searching."""
    penalty: int
    """The penalty of the best schedule found so far."""
    lowest_possible_penalty: int
    """No schedule can do better than this (CP-SAT's best bound at that moment)."""


@dataclass
class Schedule:
    """The solver's answer: who works where in which block."""
    assignments: set[tuple[str, str, int]]
    """(volunteer_name, post, block): this volunteer works at this post in this block."""
    proven_optimal: bool = False
    """Filled in by the solver: True when CP-SAT proved no schedule has a lower penalty."""
    penalty: int | None = None
    """The total penalty of this schedule (None = not made by the solver)."""
    lowest_possible_penalty: int | None = None
    """No schedule can have a lower penalty than this (CP-SAT's best bound)."""
    progress: list[SearchPoint] = field(default_factory=list)
    """How the search went: one point for every schedule CP-SAT found, in time order, plus
    one when the search ended (empty = not made by the solver)."""
    penalty_per_rule: dict[str, int] = field(default_factory=dict)
    """The penalty of this schedule per soft rule that is switched on, by rule name (see
    SOFT_RULE_NAMES), also when it is 0; together they make up penalty (empty = not made
    by the solver)."""

    def people_at(self, post: str, block: int) -> set[str]:
        """Names of the volunteers working at this post during this block."""
        assigned_people = set()
        for assigned_volunteer_name, assigned_post, assigned_block in self.assignments:
            if assigned_post == post and assigned_block == block:
                assigned_people.add(assigned_volunteer_name)

        return assigned_people

    def work_stretches_of(self, volunteer_name: str) -> list[tuple[int, int]]:
        """Periods of continuous work for this volunteer, regardless of post.

        Each stretch is (first_block, block_after_last), sorted by time.
        """
        # Collect the blocks this volunteer works (a set, so no block can count twice).
        blocks = set()
        for assigned_volunteer_name, assigned_post, assigned_block in self.assignments:
            if assigned_volunteer_name == volunteer_name:
                blocks.add(assigned_block)

        return runs_of_consecutive_blocks(blocks)

    def shifts_of(self, volunteer_name: str) -> list[tuple[str, int, int]]:
        """Shifts of this volunteer: runs of consecutive blocks at one post.

        Each shift is (post, first_block, block_after_last), sorted by time. Unlike a work
        stretch, moving straight on to another post starts a new shift.
        Example: Tickets 0-3, then Infobooth 4-6 -> [("Tickets", 0, 4), ("Infobooth", 4, 7)]
        """
        # Isolate what posts the volunteer is assigned, and what blocks
        blocks_per_post = {}  # dict(postname) -> set() blocks assigned
        for assigned_volunteer_name, assigned_post, assigned_block in self.assignments:
            if assigned_volunteer_name == volunteer_name:
                if assigned_post not in blocks_per_post:
                    blocks_per_post[assigned_post] = set()

                blocks_per_post[assigned_post].add(assigned_block)

        # Generate the shifts from those
        shifts = []  # [(post, first_block, block_after_last), ...]
        for post, blocks in blocks_per_post.items():
            for first_block, block_after_last in runs_of_consecutive_blocks(blocks):
                shifts.append((post, first_block, block_after_last))

        # Sort by the first block (time order), then by post name when two start together.
        shifts.sort(key=lambda shift: (shift[1], shift[0]))
        return shifts


def block_of(day: str, time: str, settings: Settings) -> int:
    """The block that starts at this time on this convention day, e.g. ("Saturday", "13:30").

    Times before 06:00 belong to the night after that day: ("Saturday", "01:00") is
    the Saturday night, in the early hours of Sunday.
    """
    # 1. The day must be one of the convention days.
    if day not in settings.days:
        raise ValueError(f"Unknown day {day!r}, expected one of {settings.days}.")
    day_number = settings.days.index(day)

    # 2. The time must look like "HH:MM", with valid hours and minutes.
    try:
        hours_text, minutes_text = time.split(":")
        hours = int(hours_text)
        minutes = int(minutes_text)
    except ValueError:
        raise ValueError(f"Time {time!r} is not in the format 'HH:MM'.") from None
    if not 0 <= hours < 24:
        raise ValueError(f"Time {time!r} has an invalid hour (expected 0-23).")
    if not 0 <= minutes < 60:
        raise ValueError(f"Time {time!r} has invalid minutes (expected 0-59).")

    # 3. The time must fall exactly on the start of a block.
    if minutes % MINUTES_PER_BLOCK != 0:
        raise ValueError(f"Time {time!r} is not on a {MINUTES_PER_BLOCK}-minute step.")

    # Minutes since the start of the convention day. % 24 wraps the night around:
    # 01:00 gives (1 - 6) % 24 = 19 hours after 06:00.
    hours_since_day_start = (hours - DAY_STARTS_AT_HOUR) % 24
    minutes_since_day_start = hours_since_day_start * 60 + minutes

    return day_number * BLOCKS_PER_DAY + minutes_since_day_start // MINUTES_PER_BLOCK


def day_and_time_of(block: int, settings: Settings) -> tuple[str, str]:
    """The convention day and start time of a block, e.g. 172 -> ("Saturday", "01:00")."""
    day = day_of(block, settings)   # also checks that the block is within the convention days

    # Minutes since the start of this convention day (06:00).
    block_in_day = block % BLOCKS_PER_DAY
    minutes_since_day_start = block_in_day * MINUTES_PER_BLOCK

    # Back to the clock: add the 6 hours and wrap around midnight.
    # Block 172 is 76 blocks into Saturday = 19 hours after 06:00, so (19 + 6) % 24 = 01:00.
    hours = (minutes_since_day_start // 60 + DAY_STARTS_AT_HOUR) % 24
    minutes = minutes_since_day_start % 60

    return (day, f"{hours:02d}:{minutes:02d}")


def end_time_of(block_after_last: int, settings: Settings) -> str:
    """The end time ("HH:MM") of a time range that stops just before block_after_last.

    Usually that is simply the time of block_after_last. But a range that runs until the
    very end of the convention has a block_after_last that no longer exists, so day_and_time_of
    would raise; that range ends at the day boundary (06:00).
    """
    final_block = (len(settings.days) * BLOCKS_PER_DAY) - 1

    if block_after_last > final_block:
        # The convention ends at 06:00, the same time of day as block 0.
        _, end = day_and_time_of(block=0, settings=settings)
    else:
        _, end = day_and_time_of(block=block_after_last, settings=settings)

    return end


def day_of(block: int, settings: Settings) -> str:
    """The convention day a block belongs to, e.g. 172 -> "Saturday"."""
    if block < 0 or block >= len(settings.days) * BLOCKS_PER_DAY:
        raise ValueError(f"Block {block} is out of convention days {settings.days}.")

    return settings.days[block // BLOCKS_PER_DAY]


def all_blocks(settings: Settings) -> set[int]:
    """Every block of the convention days, e.g. to make someone available all weekend."""
    # Same range as day_of accepts: block 0 up to (not including) the block after the last day.
    return set(range(len(settings.days) * BLOCKS_PER_DAY))


def is_meal_time(first_block: int, block_after_last: int, settings: Settings) -> bool:
    """True when any block from first_block up to block_after_last is in a meal window.

    The meal windows are settings.meal_windows (name, first block, block after the last);
    like range(), block_after_last itself is not included. A tab asks this per row: the
    Post schedule tab one block (block, block + 1), the Individual schedules tab a half hour
    (row, row + 2).
    """
    own_blocks = set(range(first_block, block_after_last))

    # The name of the window (e.g. "Saturday lunch") doesn't matter here, hence _.
    for _, meal_first_block, meal_block_after_last in settings.meal_windows:
        meal_blocks = set(range(meal_first_block, meal_block_after_last))

        # & = the blocks in both sets; an empty set counts as False, any block as True.
        if own_blocks & meal_blocks:
            return True

    return False


def meal_break_blocks(window_name: str, settings: Settings) -> int:
    """The length of the meal break in a meal window, in blocks; 0 = no break.

    The meal is the last word of the window's name ("Saturday lunch" -> lunch), its length
    the matching setting (min_break_lunch_minutes), divided by MINUTES_PER_BLOCK.
    """
    meal = window_name.split(" ")[-1]

    match meal:
        case "breakfast":
            return settings.min_break_breakfast_minutes // MINUTES_PER_BLOCK

        case "lunch":
            return settings.min_break_lunch_minutes // MINUTES_PER_BLOCK

        case "dinner":
            return settings.min_break_dinner_minutes // MINUTES_PER_BLOCK

        case _:
            raise ValueError(f"{window_name!r}: the meal must be breakfast, lunch or dinner.")
