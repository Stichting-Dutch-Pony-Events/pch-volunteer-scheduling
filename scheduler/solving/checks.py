"""Quick checks before solving: find clear reasons why no schedule is possible.

If a check finds something, it raises a child of NoScheduleFound with a message that says
where (post, day, time) and why. If no check finds anything, the solver runs as usual; if
it still finds no schedule, the cause is the combination of rules (plain NoScheduleFound).

All problems of one kind are reported at once: the message is a list, at most
MAX_LINES lines, then "and N more".

find_warnings (at the bottom) is different: it finds things that don't stop a run but
are probably a mistake in the input, and only returns them as lines of text.
"""
from scheduler.debug import debug_print
from scheduler.errors import (FixedShiftImpossible, ForcedWorkBreaksARule, MealBreakDoesNotFit,
                              NotEnoughHours, NotEnoughQualified, NotEnoughVolunteers)
from scheduler.model import (BLOCKS_PER_DAY, MINUTES_PER_BLOCK, Problem, Volunteer, block_of,
                             day_and_time_of, day_of, end_time_of, meal_break_blocks,
                             runs_of_consecutive_blocks)

# At most this many problem lines in one message; the rest is counted ("and 12 more").
MAX_LINES = 10


def check_problem(problem: Problem) -> None:
    """Raise FixedShiftImpossible, MealBreakDoesNotFit, NotEnoughQualified,
    NotEnoughVolunteers, ForcedWorkBreaksARule or NotEnoughHours if a check finds a clear
    cause.

    Each check only runs when the ones before it found nothing. The fixed shifts come first:
    a shift placed by hand that can't be worked is a mistake on the Fixed tab, and its
    message points straight at the row to fix. Then the meal check: a meal break that
    doesn't fit its window (or leaves no room to work in its middle) is a mistake in the
    Settings or the demand, and its message is the clearest. Then check 1 (per post): its
    message is the most precise. Then check 2 (all posts together). Then the
    forced work checks (they rely on check 1: no post needs more people than are qualified
    and available): at two posts at once, too long a stretch, no room for a meal break.
    Then the room for meal breaks (MealBreakDoesNotFit again): after the forced work checks,
    whose messages name the volunteer. Then the hours checks (per post, then all posts
    together). Last, forced work above a volunteer's hour limit (ForcedWorkBreaksARule
    again): when only one volunteer can do a post, the hours check per post already says
    so, and its message about the post is clearer; what is left is mostly fixed shifts.
    """
    lines = _fixed_shift_impossible_lines(problem=problem)
    if lines:
        raise FixedShiftImpossible(_message_from_lines(lines=lines))

    lines = _meal_break_does_not_fit_lines(problem=problem)
    if lines:
        raise MealBreakDoesNotFit(_message_from_lines(lines=lines))

    lines = _not_enough_qualified_lines(problem=problem)
    if lines:
        raise NotEnoughQualified(_message_from_lines(lines=lines))

    lines = _not_enough_volunteers_lines(problem=problem)
    if lines:
        raise NotEnoughVolunteers(_message_from_lines(lines=lines))

    # The forced work checks in one message: each line says which rule is broken.
    forced = forced_work(problem=problem)
    lines = _forced_at_two_posts_lines(problem=problem, forced=forced)
    lines += _forced_work_too_long_lines(problem=problem, forced=forced)
    lines += _forced_work_without_meal_break_lines(problem=problem, forced=forced)
    if lines:
        raise ForcedWorkBreaksARule(_message_from_lines(lines=lines))

    lines = _too_little_room_for_meal_breaks_lines(problem=problem)
    if lines:
        raise MealBreakDoesNotFit(_message_from_lines(lines=lines))

    lines = _not_enough_hours_at_post_lines(problem=problem)
    if lines:
        raise NotEnoughHours(_message_from_lines(lines=lines))

    lines = _not_enough_hours_in_total_lines(problem=problem)
    if lines:
        raise NotEnoughHours(_message_from_lines(lines=lines))

    lines = _forced_hours_above_limit_lines(problem=problem, forced=forced)
    if lines:
        raise ForcedWorkBreaksARule(_message_from_lines(lines=lines))


def _message_from_lines(lines: list[str]) -> str:
    """Join the lines into one message: at most MAX_LINES lines, then "and N more"."""
    error_text = "\n".join(lines[:MAX_LINES])
    if len(lines) > MAX_LINES:
        error_text = error_text + f"\nand {len(lines) - MAX_LINES} more"

    return error_text


def _fixed_shift_impossible_lines(problem: Problem) -> list[str]:
    """One line per fixed shift that can't be worked, and one per post and time range with
    more people fixed than it needs; empty list = fine.

    A fixed shift can't be worked when the volunteer is not qualified for the post, not
    available for all of it, or the post is closed during part of it, e.g. "Fixed shift
    Mock Mane at Tickets, Friday 14:00-15:00: Mock Mane is not available Friday
    14:30-15:00." Each shift gets one line, for the first of these reasons found. Only the
    shifts that can be worked count for "too many", e.g. "Tickets, Friday 14:00-15:00: 2
    people fixed (Mock Mane, Testy Hooves), but it needs only 1." Consecutive blocks with
    the same people and the same need make one line.
    """
    debug_print("_fixed_shift_impossible_lines: Checking before solving")

    lines = []
    fixed_supply = {}  # (post, block) -> list[nicknames]

    volunteer_dict = {}
    for volunteer in problem.volunteers:
        volunteer_dict[volunteer.name] = volunteer

    for fixed_shift in problem.fixed_shifts:
        volunteer: Volunteer = volunteer_dict[fixed_shift.volunteer_name]
        fixed_blocks = [*range(fixed_shift.first_block, fixed_shift.block_after_last)]

        day, start_time = day_and_time_of(fixed_shift.first_block, problem.settings)
        end_time = end_time_of(fixed_shift.block_after_last, problem.settings)

        preline = (f"Fixed shift {volunteer.name} at {fixed_shift.post}, "
                   f"{day} {start_time}-{end_time}: ")

        # Check 1: is the volunteer qualified?
        if fixed_shift.post not in volunteer.skills:
            line = f"{volunteer.name} is not qualified for {fixed_shift.post}."
            lines.append(preline + line)
            continue

        # Find the blocks of the shift where the volunteer is not available or the post is
        # closed. Checks 1 to 3 each end with continue: one reason per shift is enough.
        unavailable_blocks = []
        closed_blocks = []
        for block in fixed_blocks:
            if block not in volunteer.available_blocks:
                unavailable_blocks.append(block)

            if (fixed_shift.post, block) not in problem.demand:
                closed_blocks.append(block)

        # Check 2: is the volunteer available for the whole length of the fixed shift?
        if unavailable_blocks:
            unavailable_runs = runs_of_consecutive_blocks(unavailable_blocks)
            times = []
            for start_block, block_after_last in unavailable_runs:
                day, start_time = day_and_time_of(start_block, problem.settings)
                end_time = end_time_of(block_after_last, problem.settings)

                times.append(start_time + "-" + end_time)

            line = f"{volunteer.name} is not available {day} {" and ".join(times)}."
            lines.append(preline + line)
            continue

        # Check 3: is the post open for the whole length of the fixed shift?
        if closed_blocks:
            closed_runs = runs_of_consecutive_blocks(closed_blocks)
            times = []
            for start_block, block_after_last in closed_runs:
                day, start_time = day_and_time_of(start_block, problem.settings)
                end_time = end_time_of(block_after_last, problem.settings)

                times.append(start_time + "-" + end_time)

            line = f"{fixed_shift.post} is closed {day} {" and ".join(times)}."
            lines.append(preline + line)
            continue

        # The shift can be worked: count who is fixed at this post in each of its blocks.
        for block in fixed_blocks:
            if (fixed_shift.post, block) not in fixed_supply:
                fixed_supply[(fixed_shift.post, block)] = []

            fixed_supply[(fixed_shift.post, block)].append(volunteer.name)

    # Check 4: are more people fixed at a post than it needs? Only shifts that passed
    # checks 1 to 3 are in fixed_supply, so the post is open in each of these blocks.
    # The blocks are collected per post and text (the part of the line after the time), so
    # only blocks with the same people and the same need are merged into one time range.
    too_many = {}  # (post, text) -> list of blocks
    for (post, block), names in fixed_supply.items():
        needed = problem.demand[(post, block)]
        if len(names) > needed:
            text = (f": {len(names)} people fixed ({', '.join(sorted(names))}), "
                    f"but it needs only {needed}.")
            if (post, text) not in too_many:
                too_many[(post, text)] = []
            too_many[(post, text)].append(block)

    for (post, text), blocks in too_many.items():
        runs = runs_of_consecutive_blocks(blocks)

        for start_block, block_after_last in runs:
            day, start = day_and_time_of(start_block, problem.settings)
            end = end_time_of(block_after_last, problem.settings)

            line = f"{post}, {day} {start}-{end}" + text
            lines.append(line)

    return lines


def _meal_break_does_not_fit_lines(problem: Problem) -> list[str]:
    """One line per meal window that is shorter than its meal break, and one per post with
    demand in the middle part of a window shorter than twice its break; empty list = fine.

    A break exactly as long as its window fits, and a break of 0 always fits. The break
    length comes from the meal in the window's name (see meal_break_blocks).

    The middle part: whoever works at a block in the window needs their whole break before
    or after it, inside the window. In a window shorter than twice the break, the blocks in
    the middle have too little room on both sides, so nobody can work there. E.g. 12:00-13:15
    with a break of 60 minutes: nobody can work 12:15-13:00.
    """
    debug_print("_meal_break_does_not_fit_lines: Checking before solving")

    lines = []

    for window_name, first_block, block_after_last in problem.settings.meal_windows:
        length = block_after_last - first_block
        break_blocks = meal_break_blocks(window_name, problem.settings)
        break_minutes = break_blocks * MINUTES_PER_BLOCK

        # 1. The break doesn't fit at all. Then the whole window is a "middle part", but this
        #    line already says it all, so the window gets no other lines.
        if length < break_blocks:
            line = (f"{window_name!r}: a break of {break_minutes} minutes "
                    f"does not fit the window ({length * MINUTES_PER_BLOCK} minutes).")

            lines.append(line)
            continue

        # 2. A window shorter than twice the break has a middle part where nobody can work:
        #    from the first block with less than a whole break after it (in the window) up to
        #    the last block with less than a whole break before it. At exactly twice the break
        #    this range is empty.
        if length < 2 * break_blocks:
            middle_first = first_block + length - break_blocks
            middle_after = first_block + break_blocks

            _, start = day_and_time_of(block=middle_first, settings=problem.settings)
            end = end_time_of(block_after_last=middle_after, settings=problem.settings)

            # One line per post that needs someone at some block of the middle part, in the
            # order of the Posts tab.
            for post in problem.posts:
                needs_someone = False
                for block in range(middle_first, middle_after):
                    if (post.name, block) in problem.demand:
                        needs_someone = True

                if needs_someone:
                    line = (f"{window_name!r}: with a break of {break_minutes} minutes nobody "
                            f"can work {start}-{end}, but {post.name} needs someone then.")

                    lines.append(line)

    return lines


def _not_enough_qualified_lines(problem: Problem) -> list[str]:
    """One line per post and time range where the post needs more people than are
    qualified and available, e.g. "Tickets, Saturday 14:00-15:30: needs 3, only 2
    qualified and available (Mock Mane, Testy Hooves); qualified but not available:
    Dummy Dash". Consecutive blocks with the same problem make one line. Empty list = fine.
    """
    debug_print("_not_enough_qualified_lines: Checking before solving")

    # 1. For every demand, check who is qualified and available.
    unmet_demands = {}
    for (post, block) in problem.demand:
        available = []
        unavailable = []
        for volunteer in problem.volunteers:
            if post in volunteer.skills:
                if block in volunteer.available_blocks:
                    available.append(volunteer.name)
                else:
                    unavailable.append(volunteer.name)

        # 2. Fewer qualified and available than needed: describe the shortage (the part of
        #    the line after the time).
        needed = problem.demand[(post, block)]
        if len(available) < needed:
            end_line = f": needs {needed}, only {len(available)} "
            end_line = end_line + f"qualified and available ({', '.join(available)})"
            if unavailable:
                end_line = end_line + f"; qualified but not available: {', '.join(unavailable)}"

            # Collect the blocks per post and description, so only blocks with exactly the
            # same shortage are merged into one time range below.
            if (post, end_line) not in unmet_demands:
                unmet_demands[(post, end_line)] = []
            unmet_demands[(post, end_line)].append(block)

    # 3. One line per run of consecutive blocks with the same shortage.
    lines = []
    for post, end_line in unmet_demands:
        runs = runs_of_consecutive_blocks(unmet_demands[(post, end_line)])

        for block, block_after_last in runs:
            day, start = day_and_time_of(block=block, settings=problem.settings)
            end = end_time_of(block_after_last=block_after_last, settings=problem.settings)

            line = f"{post}, {day} {start}-{end}" + end_line

            lines.append(line)

    return lines


def _not_enough_volunteers_lines(problem: Problem) -> list[str]:
    """One line per time range where all posts together need more people than there are
    volunteers available, e.g. "Saturday 14:00-15:00: the posts need 30 people in total,
    only 28 volunteers available". Consecutive blocks with the same numbers make one line.
    Empty list = fine.
    """
    debug_print("_not_enough_volunteers_lines: Checking before solving")

    # 1. Add up how many people all posts together need, per block (only blocks with demand).
    total_needed = {}
    for (post, block) in problem.demand:
        if block not in total_needed:
            total_needed[block] = 0
        total_needed[block] += problem.demand[(post, block)]

    # 2. Count how many volunteers are available in each of those blocks.
    unmet_demands = {}
    for block in total_needed:
        available = 0
        for volunteer in problem.volunteers:
            if block in volunteer.available_blocks:
                available += 1

        # 3. More needed than available: describe the shortage (the part after the time) and
        #    collect the blocks per description, as in _not_enough_qualified_lines.
        if total_needed[block] > available:
            end_line = f": the posts need {total_needed[block]} people in total"
            end_line = end_line + f", only {available} volunteers available"

            if end_line not in unmet_demands:
                unmet_demands[end_line] = []
            unmet_demands[end_line].append(block)

    # 4. One line per run of consecutive blocks with the same shortage.
    lines = []
    for end_line in unmet_demands:
        runs = runs_of_consecutive_blocks(unmet_demands[end_line])

        for block, block_after_last in runs:
            day, start = day_and_time_of(block=block, settings=problem.settings)
            end = end_time_of(block_after_last=block_after_last, settings=problem.settings)

            line = f"{day} {start}-{end}" + end_line

            lines.append(line)

    return lines


def forced_work(problem: Problem) -> dict[str, set[tuple[str, int]]]:
    """The work volunteers can't avoid: per volunteer name, the (post, block) pairs they
    must work. That is every block of their fixed shifts, and every block where a post needs
    exactly as many people as there are qualified and available volunteers, so all of them
    must work there then. Only volunteers with forced work appear.

    Runs after check 1, so a post never needs more people than are qualified and available;
    "exactly as many" is then the only case without a choice.
    """
    debug_print("forced_work: finding work nobody else can do")

    forced = {}
    for (post, block), needed in problem.demand.items():
        # Who could work this post at this block?
        candidates = []
        for volunteer in problem.volunteers:
            if post in volunteer.skills and block in volunteer.available_blocks:
                candidates.append(volunteer.name)

        # Exactly as many as needed: every one of them must work here.
        if len(candidates) == needed:
            for name in candidates:
                if name not in forced:
                    forced[name] = set()
                forced[name].add((post, block))

    # Every block of a fixed shift is forced too, even when others could do the post.
    for fixed_shift in problem.fixed_shifts:
        name = fixed_shift.volunteer_name
        if name not in forced:
            forced[name] = set()
        for block in range(fixed_shift.first_block, fixed_shift.block_after_last):
            forced[name].add((fixed_shift.post, block))

    return forced


def _forced_at_two_posts_lines(problem: Problem,
                               forced: dict[str, set[tuple[str, int]]]) -> list[str]:
    """One line per volunteer and time range where their forced work is at two (or more)
    posts at the same time, e.g. "Mock Mane must work at Tickets and Infobooth at the same
    time, Friday 14:00-15:00." Empty list = fine.

    This happens with two overlapping fixed shifts at different posts, or when a volunteer
    is the only one who can do two posts that are open at the same time. Consecutive blocks
    with the same posts make one line.
    """
    debug_print("_forced_at_two_posts_lines: Checking before solving")

    settings = problem.settings

    lines = []
    for volunteer in problem.volunteers:  # in the order of the Volunteers tab
        if volunteer.name not in forced:
            continue

        # 1. Per block, the posts this volunteer must work then, in the order of the Posts tab.
        posts_per_block = {}
        for post in problem.posts:
            for forced_post, block in forced[volunteer.name]:
                if forced_post == post.name:
                    if block not in posts_per_block:
                        posts_per_block[block] = []
                    posts_per_block[block].append(post.name)

        # 2. The blocks with two or more posts, collected per text of the posts (e.g.
        #    "Tickets and Infobooth"), so only blocks with the same posts are merged into one
        #    time range below. Sorted, so the lines come in time order.
        clashes = {}  # posts text -> list of blocks
        for block in sorted(posts_per_block):
            names = posts_per_block[block]
            if len(names) > 1:
                posts_text = ", ".join(names[:-1]) + " and " + names[-1]
                if posts_text not in clashes:
                    clashes[posts_text] = []
                clashes[posts_text].append(block)

        # 3. One line per run of consecutive blocks with the same posts.
        for posts_text, blocks in clashes.items():
            for first, block_after_last in runs_of_consecutive_blocks(blocks):
                day, start = day_and_time_of(block=first, settings=settings)
                end = end_time_of(block_after_last=block_after_last, settings=settings)

                lines.append(f"{volunteer.name} must work at {posts_text} at the same time, "
                             f"{day} {start}-{end}.")

    return lines


def _forced_work_too_long_lines(problem: Problem,
                                forced: dict[str, set[tuple[str, int]]]) -> list[str]:
    """One line per volunteer and stretch of forced work longer than the maximum work
    stretch, e.g. "Mock Mane must work Friday 06:00-09:15 (Driving), longer than the maximum
    work stretch of 3 hours." Empty list = fine.

    A stretch counts across posts, as in the rules. A gap shorter than the minimum break
    joins the forced work on both sides: such a short break isn't allowed, so the volunteer
    has to work through it.
    """
    debug_print("_forced_work_too_long_lines: Checking before solving")

    settings = problem.settings
    max_stretch_blocks = settings.max_stretch_minutes // MINUTES_PER_BLOCK
    min_break_blocks = settings.min_break_minutes // MINUTES_PER_BLOCK

    lines = []
    for volunteer in problem.volunteers:  # in the order of the Volunteers tab
        if volunteer.name not in forced:
            continue

        # 1. The forced blocks of this volunteer, at any post.
        blocks = set()
        for _, block in forced[volunteer.name]:
            blocks.add(block)

        # 2. Runs of consecutive blocks, then join runs with a gap shorter than the minimum
        #    break between them.
        stretches = []  # [first_block, block_after_last], as lists so the end can grow
        for first, block_after_last in runs_of_consecutive_blocks(sorted(blocks)):
            if stretches and first - stretches[-1][1] < min_break_blocks:
                stretches[-1][1] = block_after_last
            else:
                stretches.append([first, block_after_last])

        # 3. One line per stretch longer than the maximum.
        for first, block_after_last in stretches:
            if block_after_last - first > max_stretch_blocks:
                posts = _forced_posts_text(problem, forced[volunteer.name], first,
                                           block_after_last)
                day, start = day_and_time_of(block=first, settings=settings)
                end = end_time_of(block_after_last=block_after_last, settings=settings)
                maximum = _minutes_as_hours_text(settings.max_stretch_minutes)

                lines.append(f"{volunteer.name} must work {day} {start}-{end} ({posts}), "
                             f"longer than the maximum work stretch of {maximum}.")

    return lines


def _forced_work_without_meal_break_lines(problem: Problem,
                                          forced: dict[str, set[tuple[str, int]]]
                                          ) -> list[str]:
    """One line per volunteer and meal window where their forced work leaves no free run as
    long as the meal break, e.g. "Mock Mane must work Driving during 'Saturday lunch' and has
    no room for a break of 30 minutes." Empty list = fine.
    """
    debug_print("_forced_work_without_meal_break_lines: Checking before solving")

    settings = problem.settings

    lines = []
    for volunteer in problem.volunteers:  # in the order of the Volunteers tab
        if volunteer.name not in forced:
            continue

        blocks = set()
        for _, block in forced[volunteer.name]:
            blocks.add(block)

        for window_name, first_block, block_after_last in settings.meal_windows:
            break_blocks = meal_break_blocks(window_name, settings)
            if break_blocks == 0:
                continue  # no break needed, so nothing to check

            # The longest run of blocks in the window without forced work.
            longest_free = 0
            free = 0
            for block in range(first_block, block_after_last):
                if block in blocks:
                    free = 0
                else:
                    free += 1
                    longest_free = max(longest_free, free)

            if longest_free < break_blocks:
                posts = _forced_posts_text(problem, forced[volunteer.name], first_block,
                                           block_after_last)
                lines.append(f"{volunteer.name} must work {posts} during {window_name!r} and "
                             f"has no room for a break of {break_blocks * MINUTES_PER_BLOCK} "
                             "minutes.")

    return lines


def _forced_posts_text(problem: Problem, forced_pairs: set[tuple[str, int]], first_block: int,
                       block_after_last: int) -> str:
    """The posts of the forced (post, block) pairs in the given blocks, in the order of the
    Posts tab, e.g. "Driving, Tech"."""
    names = []
    for post in problem.posts:
        for block in range(first_block, block_after_last):
            if (post.name, block) in forced_pairs and post.name not in names:
                names.append(post.name)

    return ", ".join(names)


def _too_little_room_for_meal_breaks_lines(problem: Problem) -> list[str]:
    """One line per meal window and post where the qualified volunteers can't cover the
    post's demand inside the window and still all take their break, e.g. "'Friday lunch':
    Driving needs 2 hours, but with a break of 30 minutes the qualified volunteers can work
    at most 1.5 hours (Mock Mane, Dummy Dash, Sample Sparkle)." Empty list = fine.

    Inside a window, a volunteer can work at most the window minus the break, and at most
    the blocks of the window they are available. Only the demand inside the window counts.
    The check never gives a false alarm, but it doesn't catch everything: a volunteer
    qualified for two posts counts in full for each of them.
    """
    debug_print("_too_little_room_for_meal_breaks_lines: Checking before solving")

    settings = problem.settings

    lines = []
    for window_name, first_block, block_after_last in settings.meal_windows:
        break_blocks = meal_break_blocks(window_name, settings)
        if break_blocks == 0:
            continue  # no break needed, so the whole window is room to work

        room_per_volunteer = block_after_last - first_block - break_blocks

        for post in problem.posts:  # in the order of the Posts tab
            # 1. How much work the post needs inside the window, in person-blocks.
            needed = 0
            for block in range(first_block, block_after_last):
                needed += problem.demand.get((post.name, block), 0)

            if needed == 0:
                continue

            # 2. How much the qualified volunteers can work inside the window: each at most
            #    the room left by the break, and at most the blocks they are available.
            room = 0
            names = []
            for volunteer in problem.volunteers:  # in the order of the Volunteers tab
                if post.name not in volunteer.skills:
                    continue

                available = 0
                for block in range(first_block, block_after_last):
                    if block in volunteer.available_blocks:
                        available += 1

                if available > 0:
                    room += min(room_per_volunteer, available)
                    names.append(volunteer.name)

            # 3. Not enough room: one line for this window and post.
            if needed > room:
                needed_text = _minutes_as_hours_text(needed * MINUTES_PER_BLOCK)
                room_text = _minutes_as_hours_text(room * MINUTES_PER_BLOCK)
                break_minutes = break_blocks * MINUTES_PER_BLOCK

                lines.append(f"{window_name!r}: {post.name} needs {needed_text}, but with a "
                             f"break of {break_minutes} minutes the qualified volunteers can "
                             f"work at most {room_text} ({', '.join(names)}).")

    return lines


def _not_enough_hours_at_post_lines(problem: Problem) -> list[str]:
    """One line per post and day where the post needs more hours than its qualified
    volunteers can work that day, plus one line per post that is short over the whole
    convention. What a volunteer can work: on one day the lowest of their hours available
    that day, their limit per day and their limit in total; over the whole convention the
    lowest of their limit in total and the sum of their days. Empty list = fine.
    """
    debug_print("_not_enough_hours_at_post_lines: Checking before solving")

    lines = []
    for post in problem.posts:
        # Only the volunteers qualified for this post count.
        qualified = []
        for volunteer in problem.volunteers:
            if post.name in volunteer.skills:
                qualified.append(volunteer)

        lines += _hours_shortage_lines(problem=problem, label=post.name, posts={post.name},
                                       volunteers=qualified, who="the qualified volunteers",
                                       show_names=True)

    return lines


def _not_enough_hours_in_total_lines(problem: Problem) -> list[str]:
    """Like _not_enough_hours_at_post_lines, but for all posts together and all
    volunteers: one line per day where the posts need more hours than everyone can work
    that day, plus one line if they are short over the whole convention. Empty list = fine.
    """
    debug_print("_not_enough_hours_in_total_lines: Checking before solving")

    # All posts that need someone at some time; every volunteer counts (no names in the
    # line: that would list everybody).
    all_posts = set()
    for (post, block) in problem.demand:
        all_posts.add(post)

    return _hours_shortage_lines(problem=problem, label="All posts", posts=all_posts,
                                 volunteers=problem.volunteers, who="the volunteers",
                                 show_names=False)


def _hours_shortage_lines(problem: Problem, label: str, posts: set[str],
                          volunteers: list[Volunteer], who: str, show_names: bool) -> list[str]:
    """The lines of both hours checks: compare the hours the given posts need with the
    hours the given volunteers can work, per day and over all days.

    label starts each line ("Tickets" or "All posts"), who names the volunteers in it
    ("the qualified volunteers"), show_names adds their names in brackets. Everything is
    counted in minutes; only the text of a line shows hours.
    """
    settings = problem.settings
    lines = []

    # 1. What each volunteer can work per day (the same for every day loop below).
    minutes_per_day = {}  # (volunteer name, day) -> minutes they can work that day
    for day in settings.days:
        start_block = block_of(day, "06:00", settings)
        blocks_of_day = set(range(start_block, start_block + BLOCKS_PER_DAY))
        for volunteer in volunteers:
            minutes_per_day[(volunteer.name, day)] = _minutes_can_work_on_day(volunteer,
                                                                              blocks_of_day)

    # 2. Per day: what the posts need against what the volunteers can work that day.
    for day in settings.days:
        needed = 0
        for (post, block), people in problem.demand.items():
            if post in posts and day_of(block, settings) == day:
                needed += people * MINUTES_PER_BLOCK

        can_work = 0
        names = []
        for volunteer in volunteers:
            minutes = minutes_per_day[(volunteer.name, day)]
            if minutes > 0:
                can_work += minutes
                names.append(volunteer.name)

        if needed > can_work:
            lines.append(_format_hours_line(f"{label}, {day}", needed, who, can_work, names,
                                            show_names))

    # 3. Over all days: the sum of a volunteer's days, but their total limit counts only
    #    once (each day above used it as a cap, so the sum of the days can be higher).
    needed = 0
    for (post, block), people in problem.demand.items():
        if post in posts:
            needed += people * MINUTES_PER_BLOCK

    can_work = 0
    names = []
    for volunteer in volunteers:
        minutes = 0
        for day in settings.days:
            minutes += minutes_per_day[(volunteer.name, day)]
        if volunteer.max_minutes_total is not None:
            minutes = min(minutes, volunteer.max_minutes_total)
        if minutes > 0:
            can_work += minutes
            names.append(volunteer.name)

    if needed > can_work:
        lines.append(_format_hours_line(f"{label}, over all days", needed, who, can_work,
                                        names, show_names))

    return lines


def _minutes_can_work_on_day(volunteer: Volunteer, blocks_of_day: set[int]) -> int:
    """The minutes a volunteer can work on one day: the lowest of the time they are
    available that day, their limit per day and their limit in total (None = no limit).
    """
    minutes = len(volunteer.available_blocks & blocks_of_day) * MINUTES_PER_BLOCK
    if volunteer.max_minutes_per_day is not None:
        minutes = min(minutes, volunteer.max_minutes_per_day)
    if volunteer.max_minutes_total is not None:
        minutes = min(minutes, volunteer.max_minutes_total)

    return minutes


def _format_hours_line(start: str, needed: int, who: str, can_work: int, names: list[str],
                       show_names: bool) -> str:
    """One line of an hours check, e.g. "Tickets, Friday: needs 3 hours, the qualified
    volunteers can work 2 hours (Mock Mane)". needed and can_work are in minutes.
    """
    line = (f"{start}: needs {_minutes_as_hours_text(needed)}, "
            f"{who} can work {_minutes_as_hours_text(can_work)}")
    if show_names:
        line += " (" + ", ".join(names) + ")"

    return line


def _minutes_as_hours_text(minutes: int) -> str:
    """Minutes as hours for a message: 180 -> "3 hours", 150 -> "2.5 hours"."""
    if minutes % 60 == 0:
        return f"{minutes // 60} hours"

    return f"{minutes / 60:g} hours"


def _forced_hours_above_limit_lines(problem: Problem,
                                    forced: dict[str, set[tuple[str, int]]]) -> list[str]:
    """One line per volunteer and convention day where their forced work is more than their
    limit per day, e.g. "Mock Mane must work 5 hours on Friday (Tickets), more than their
    limit of 4 hours per day.", and one per volunteer whose forced work is more than their
    total limit, e.g. "Mock Mane must work 6 hours in total (Tickets), more than their limit
    of 5 hours." Empty list = fine.

    A convention day runs from 06:00 to 06:00, as in the rules, so night work counts for
    the day it belongs to. No limit (None) = nothing to check.
    """
    debug_print("_forced_hours_above_limit_lines: Checking before solving")

    settings = problem.settings

    lines = []
    for volunteer in problem.volunteers:  # in the order of the Volunteers tab
        if volunteer.name not in forced:
            continue

        # 1. The forced blocks of this volunteer, at any post.
        blocks = set()
        for _, block in forced[volunteer.name]:
            blocks.add(block)

        # 2. Per convention day: from its 06:00 up to the next day's 06:00 (not included).
        if volunteer.max_minutes_per_day is not None:
            for day in settings.days:
                first_block = block_of(day, "06:00", settings)
                block_after_last = first_block + BLOCKS_PER_DAY

                minutes = 0
                for block in blocks:
                    if first_block <= block < block_after_last:
                        minutes += MINUTES_PER_BLOCK

                if minutes > volunteer.max_minutes_per_day:
                    posts = _forced_posts_text(problem, forced[volunteer.name], first_block,
                                               block_after_last)
                    must_work = _minutes_as_hours_text(minutes)
                    limit = _minutes_as_hours_text(volunteer.max_minutes_per_day)
                    lines.append(f"{volunteer.name} must work {must_work} on {day} ({posts}), "
                                 f"more than their limit of {limit} per day.")

        # 3. Over the whole convention.
        if volunteer.max_minutes_total is not None:
            minutes = len(blocks) * MINUTES_PER_BLOCK

            if minutes > volunteer.max_minutes_total:
                block_after_last = BLOCKS_PER_DAY * len(settings.days)
                posts = _forced_posts_text(problem, forced[volunteer.name], 0, block_after_last)
                must_work = _minutes_as_hours_text(minutes)
                limit = _minutes_as_hours_text(volunteer.max_minutes_total)
                lines.append(f"{volunteer.name} must work {must_work} in total ({posts}), "
                             f"more than their limit of {limit}.")

    return lines


# --- Warnings: probably a mistake in the input, but no reason to stop ---

def find_warnings(problem: Problem) -> list[str]:
    """Lines about things in the input that are probably a mistake but don't stop a run.

    For now one kind: a volunteer who can never be scheduled, because no post they are
    qualified for is open while they are available, e.g. "Mock Mane can never be
    scheduled: no post they are qualified for is open while they are available". One line
    per volunteer, in the order of the volunteers. Empty list = nothing to warn about.
    The command line prints them (with "Warning: " in front) and carries on.
    """
    debug_print("find_warnings: looking for likely mistakes in the input")

    lines = []
    for volunteer in problem.volunteers:
        if not _can_ever_be_scheduled(volunteer=volunteer, problem=problem):
            lines.append(f"{volunteer.name} can never be scheduled: no post they are "
                         "qualified for is open while they are available")

    return lines


def _can_ever_be_scheduled(volunteer: Volunteer, problem: Problem) -> bool:
    """True if at some block a post the volunteer is qualified for is open (has demand)
    while they are available. That is exactly when the solver makes a variable for them.
    """
    for (post, block) in problem.demand:
        if post in volunteer.skills and block in volunteer.available_blocks:
            return True  # one such block is enough, no need to look further

    return False
