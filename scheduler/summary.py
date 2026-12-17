"""A short summary of a schedule: hours, fairness, event wishes, stretches, post switches,
the penalty per soft rule.

summary_lines gives the lines; the command line prints them after a run and the Summary
tab of the output shows them too. hours_histogram, team_averages, fair_share_differences and
penalties_by_rule give the numbers behind the charts on the Summary tab. Plain data, no
openpyxl, so it is easy to test. summary_lines first, then one helper per line in the same
order, then the chart data, then small helpers.
"""
from scheduler.model import MINUTES_PER_BLOCK, REALLY_WANT, Problem, Schedule
from scheduler.solving.soft_rules import fair_share_targets, minimum_work_stretches

# An hour in blocks: the fair share line counts who is more than this above or below.
BLOCKS_PER_HOUR = 60 // MINUTES_PER_BLOCK

# A readable name per soft rule (see SOFT_RULE_NAMES), after its weight row on Settings.
RULE_LABELS = {"skill_score": "skill score",
               "round_times": "start or end off the half hour",
               "fewer_stretches": "number of work stretches",
               "preferred_max_stretch": "work stretches longer than preferred",
               "fair_spread": "work above fair share",
               "event_wishes": "work during wished events"}


def summary_lines(problem: Problem, schedule: Schedule) -> list[str]:
    """The summary of this schedule, one line per subject, always in the same order.

    1. volunteers and hours of work in total; 2. hours per volunteer (lowest, highest,
    average; volunteers without work count as 0); 3. fair share (fair_share_targets): how
    many are within an hour of their share, how many more than an hour above or below, and
    who is furthest off; 4. who got no shift at all; 5. hours worked during wished events
    (a block in two wished events counts once, at the highest level); 6. work stretches
    (how many, shortest, longest, average, how many of exactly the minimum, how many longer
    than the preferred maximum); 7. post switches inside a work stretch; 8. the penalty of
    each soft rule that was on (penalties_by_rule), with its share of the total and the
    part no schedule can avoid.
    """
    blocks_of = _blocks_of(problem, schedule)   # once for all lines
    return [_totals_line(blocks_of),
            _hours_line(blocks_of),
            _fair_share_line(problem, blocks_of),
            _no_shift_line(blocks_of),
            _event_wishes_line(problem, blocks_of),
            _work_stretches_line(problem, schedule),
            _post_switches_line(problem, schedule),
            _penalty_line(problem, schedule)]


def _blocks_of(problem: Problem, schedule: Schedule) -> dict[str, set[int]]:
    """The blocks each volunteer works: {name: {block, ...}}. Everyone is in it, also
    without work (an empty set).
    """
    blocks_of = {}
    for volunteer in problem.volunteers:
        blocks_of[volunteer.name] = set()
    for name, post, block in schedule.assignments:
        blocks_of[name].add(block)
    return blocks_of


def _totals_line(blocks_of: dict[str, set[int]]) -> str:
    """"45 volunteers, 364 hours of work." """
    total_blocks = 0
    for blocks in blocks_of.values():
        total_blocks = total_blocks + len(blocks)

    hours = "hour" if total_blocks == BLOCKS_PER_HOUR else "hours"
    return (f"{_count_of(len(blocks_of), 'volunteer')}, "
            f"{_hours_text(total_blocks)} {hours} of work.")


def _hours_line(blocks_of: dict[str, set[int]]) -> str:
    """"Hours per volunteer: 2 to 12.5 h, average 8.1 h." (no work counts as 0)"""
    numbers = []
    for blocks in blocks_of.values():
        numbers.append(len(blocks))

    if not numbers:
        return "Hours per volunteer: no volunteers."

    average_hours = sum(numbers) / len(numbers) / BLOCKS_PER_HOUR
    return (f"Hours per volunteer: {_hours_text(min(numbers))} to "
            f"{_hours_text(max(numbers))} h, average {average_hours:.1f} h.")


def _fair_share_line(problem: Problem, blocks_of: dict[str, set[int]]) -> str:
    """"Fair share: 30 within an hour of their share (67%); 8 more than an hour above (18%,
    most: Mock Mane +2.5 h); 7 more than an hour below (16%, most: Testy Hooves -2 h)."

    Exactly an hour off still counts as within. Each percentage is that group's share of all
    volunteers, rounded to a whole number (so together they can make 99% or 101%). The
    furthest off is named; between two equally far off, the first in name order.
    """
    targets = fair_share_targets(problem)

    within = 0
    above = []   # (blocks above the share, name)
    below = []   # (blocks below the share, name)
    for name, blocks in blocks_of.items():
        difference = len(blocks) - targets[name]
        if difference > BLOCKS_PER_HOUR:
            above.append((difference, name))
        elif difference < -BLOCKS_PER_HOUR:
            below.append((-difference, name))
        else:
            within = within + 1

    total = len(blocks_of)
    return (f"Fair share: {within} within an hour of their share "
            f"({_percentage(within, total)}); "
            f"{_furthest_off(above, total, 'above', '+')}; "
            f"{_furthest_off(below, total, 'below', '-')}.")


def _furthest_off(off: list[tuple[int, str]], total: int, direction: str, sign: str) -> str:
    """"8 more than an hour above (18%, most: Mock Mane +2.5 h)", or "nobody more than an
    hour above" when off is empty. off holds (blocks off the share, name); total is the
    number of volunteers (for the percentage).
    """
    if not off:
        return f"nobody more than an hour {direction}"

    # Furthest off first; between equals, name order.
    off.sort(key=lambda entry: (-entry[0], entry[1]))
    blocks, name = off[0]
    return (f"{len(off)} more than an hour {direction} "
            f"({_percentage(len(off), total)}, most: {name} {sign}{_hours_text(blocks)} h)")


def _percentage(count: int, total: int) -> str:
    """count as a whole percentage of total, e.g. "62%"."""
    return f"{round(100 * count / total)}%"


def _no_shift_line(blocks_of: dict[str, set[int]]) -> str:
    """"No shift at all: Dummy Dash, Mock Mane." (name order) or "No shift at all: nobody." """
    names = []
    for name, blocks in blocks_of.items():
        if not blocks:
            names.append(name)

    if not names:
        return "No shift at all: nobody."
    return f"No shift at all: {', '.join(sorted(names))}."


def _event_wishes_line(problem: Problem, blocks_of: dict[str, set[int]]) -> str:
    """"Event wishes: 1 h worked during REALLY-wishes (1 volunteer), 0.5 h during
    like-wishes (1 volunteer)." or "Event wishes: none in the input."

    A block in two wished events counts once, at the highest level (like the soft rule).
    """
    events = {}
    for event in problem.events:
        events[event.code] = event

    anyone_has_wishes = False
    really_blocks = 0     # blocks worked during a REALLY-wish, all volunteers together
    like_blocks = 0       # the same for like-wishes (blocks not already in a REALLY-wish)
    really_volunteers = 0
    like_volunteers = 0
    for volunteer in problem.volunteers:
        if volunteer.wishes:
            anyone_has_wishes = True

        # The blocks of their wished events, per level.
        really = set()
        like = set()
        for code, level in volunteer.wishes.items():
            event = events[code]
            event_blocks = set(range(event.first_block, event.block_after_last))
            if level == REALLY_WANT:
                really = really | event_blocks
            else:
                like = like | event_blocks
        like = like - really   # a block in both counts once, as REALLY

        worked = blocks_of[volunteer.name]
        if worked & really:
            really_blocks = really_blocks + len(worked & really)
            really_volunteers = really_volunteers + 1
        if worked & like:
            like_blocks = like_blocks + len(worked & like)
            like_volunteers = like_volunteers + 1

    if not anyone_has_wishes:
        return "Event wishes: none in the input."
    return (f"Event wishes: {_hours_text(really_blocks)} h worked during REALLY-wishes "
            f"({_count_of(really_volunteers, 'volunteer')}), {_hours_text(like_blocks)} h "
            f"during like-wishes ({_count_of(like_volunteers, 'volunteer')}).")


def _work_stretches_line(problem: Problem, schedule: Schedule) -> str:
    """"Work stretches: 290, from 1 to 3 h, average 1.6 h; 40 of exactly the minimum (1 h),
    12 longer than the preferred maximum (2 h)." or "Work stretches: none."
    """
    lengths = []   # in blocks, every stretch of every volunteer
    for volunteer in problem.volunteers:
        for first_block, block_after_last in schedule.work_stretches_of(volunteer.name):
            lengths.append(block_after_last - first_block)

    if not lengths:
        return "Work stretches: none."

    minimum = problem.settings.min_stretch_minutes // MINUTES_PER_BLOCK
    preferred_maximum = problem.settings.preferred_max_stretch_minutes // MINUTES_PER_BLOCK
    exactly_the_minimum = 0
    longer_than_preferred = 0
    for length in lengths:
        if length == minimum:
            exactly_the_minimum = exactly_the_minimum + 1
        if length > preferred_maximum:
            longer_than_preferred = longer_than_preferred + 1

    average_hours = sum(lengths) / len(lengths) / BLOCKS_PER_HOUR
    return (f"Work stretches: {len(lengths)}, from {_hours_text(min(lengths))} to "
            f"{_hours_text(max(lengths))} h, average {average_hours:.1f} h; "
            f"{exactly_the_minimum} of exactly the minimum ({_hours_text(minimum)} h), "
            f"{longer_than_preferred} longer than the preferred maximum "
            f"({_hours_text(preferred_maximum)} h).")


def _post_switches_line(problem: Problem, schedule: Schedule) -> str:
    """"Post switches inside a work stretch: 12, by 9 volunteers." or "...: none."

    A stretch spent at k posts in a row has k - 1 switches, so a volunteer's switches are
    their shifts (runs at one post) minus their stretches.
    """
    switches = 0
    volunteers = 0
    for volunteer in problem.volunteers:
        their_switches = (len(schedule.shifts_of(volunteer.name))
                          - len(schedule.work_stretches_of(volunteer.name)))
        if their_switches > 0:
            switches = switches + their_switches
            volunteers = volunteers + 1

    if switches == 0:
        return "Post switches inside a work stretch: none."
    return (f"Post switches inside a work stretch: {switches}, "
            f"by {_count_of(volunteers, 'volunteer')}.")


def _penalty_line(problem: Problem, schedule: Schedule) -> str:
    """"Penalty per rule: number of work stretches 4,680 (78%; at least 2,440 unavoidable),
    skill score 696 (12%), ..." Without shares when the rules together cost nothing
    (nothing to divide); the unavoidable part only when there is one.
    """
    penalties = penalties_by_rule(problem, schedule)
    if not penalties:
        return "Penalty per rule: none."

    total = 0
    for label, penalty, unavoidable in penalties:
        total = total + penalty
    parts = []
    for label, penalty, unavoidable in penalties:
        # What goes between the brackets: the share and/or the unavoidable part.
        notes = []
        if total > 0:
            notes.append(_percentage(penalty, total))
        if unavoidable > 0:
            notes.append(f"at least {unavoidable:,} unavoidable")
        if notes:
            parts.append(f"{label} {penalty:,} ({'; '.join(notes)})")
        else:
            parts.append(f"{label} {penalty:,}")
    return f"Penalty per rule: {', '.join(parts)}."


# --- the numbers behind the charts on the Summary tab ---


def penalties_by_rule(problem: Problem, schedule: Schedule) -> list[tuple[str, int, int]]:
    """Per soft rule that was on: (label, penalty, unavoidable part), the largest penalty
    first; between two equal penalties, label order. Empty for a schedule without soft
    rules.

    The unavoidable part is what every schedule costs anyway: for the number of work
    stretches the minimum number of stretches (minimum_work_stretches) times the weight;
    0 for the other rules (no such minimum known).
    """
    # Sort on (penalty, highest first; then the label).
    rows = []
    for rule, penalty in schedule.penalty_per_rule.items():
        unavoidable = 0
        if rule == "fewer_stretches":
            unavoidable = minimum_work_stretches(problem) * problem.settings.weight_work_stretch
        rows.append((-penalty, RULE_LABELS[rule], unavoidable))
    rows.sort()

    penalties = []
    for minus_penalty, label, unavoidable in rows:
        penalties.append((label, -minus_penalty, unavoidable))
    return penalties


def hours_histogram(problem: Problem, schedule: Schedule) -> list[tuple[str, int]]:
    """How many volunteers worked how many hours, per whole hour: [("0-1", 3), ("1-2", 0),
    ("2-3", 5), ...], from 0 up to the range of the volunteer who worked longest.

    A range includes its lower end, not its upper end: exactly 2 hours is in "2-3".
    Volunteers without work are in "0-1".
    """
    # 1. How many volunteers worked each number of whole hours: {whole hours: count}.
    blocks_of = _blocks_of(problem, schedule)
    count_of = {}
    for blocks in blocks_of.values():
        whole_hours = len(blocks) // BLOCKS_PER_HOUR
        count_of[whole_hours] = count_of.get(whole_hours, 0) + 1

    # 2. One range per whole hour from 0 to the highest, also the ranges nobody is in.
    histogram = []
    for hours in range(0, max(count_of) + 1):
        histogram.append((f"{hours}-{hours + 1}", count_of.get(hours, 0)))
    return histogram


def team_averages(problem: Problem,
                  schedule: Schedule) -> list[tuple[str, int, float, float]]:
    """Per team: (team, number of volunteers, average hours worked, average fair share in
    hours), in the order of the Teams tab (problem.team_colours); a team without volunteers
    is left out. Volunteers without a team come last, as "No team".
    """
    blocks_of = _blocks_of(problem, schedule)
    targets = fair_share_targets(problem)

    # 1. The volunteers of each team: the teams of the Teams tab first, in that order.
    names_in = {}
    for team in problem.team_colours:
        names_in[team] = []
    names_in["No team"] = []
    for volunteer in problem.volunteers:
        team = volunteer.team if volunteer.team else "No team"
        names_in[team].append(volunteer.name)

    # 2. The averages of every team with volunteers, in hours.
    averages = []
    for team, names in names_in.items():
        if not names:
            continue
        worked = 0
        share = 0
        for name in names:
            worked = worked + len(blocks_of[name])
            share = share + targets[name]
        averages.append((team, len(names), worked / len(names) / BLOCKS_PER_HOUR,
                         share / len(names) / BLOCKS_PER_HOUR))
    return averages


def fair_share_differences(problem: Problem,
                           schedule: Schedule) -> list[tuple[str, float, float]]:
    """Per volunteer: (name, hours worked, fair share in hours), from the one furthest above
    their share to the one furthest below; between two equally far off, name order.
    """
    blocks_of = _blocks_of(problem, schedule)
    targets = fair_share_targets(problem)

    # Sort on (blocks above the share, highest first; then the name).
    rows = []
    for name, blocks in blocks_of.items():
        rows.append((-(len(blocks) - targets[name]), name))
    rows.sort()

    differences = []
    for minus_difference, name in rows:
        differences.append((name, len(blocks_of[name]) / BLOCKS_PER_HOUR,
                            targets[name] / BLOCKS_PER_HOUR))
    return differences


def _hours_text(blocks: int) -> str:
    """A number of blocks as hours, exact to the quarter: 8 -> "2", 9 -> "2.25", 2 -> "0.5"."""
    hours = blocks / BLOCKS_PER_HOUR
    # Two decimals, then drop trailing zeros and a trailing point: "2.50" -> "2.5", "2.00" -> "2".
    return f"{hours:.2f}".rstrip("0").rstrip(".")


def _count_of(count: int, word: str) -> str:
    """"1 volunteer", "2 volunteers", "0 volunteers"."""
    if count == 1:
        return f"1 {word}"
    return f"{count} {word}s"
