"""The error types of the scheduler, all in one place.

WorkbookError: a mistake in the input workbook (a typo, a missing column, ...).
NoScheduleFound: the input is fine, but no schedule can meet all the hard rules. Its
children (FixedShiftImpossible, NotEnoughQualified, NotEnoughVolunteers, NotEnoughHours,
MealBreakDoesNotFit, ForcedWorkBreaksARule) say where, when a check before solving finds a
clear cause.
TimeLimitReached: the solver found no schedule within the time limit (one may still exist).
NotATimeRange: a cell text that is not shaped like one time range "start-end".

Always import them from here, in the code and in the tests:
`from scheduler.errors import NoScheduleFound`.
"""


class WorkbookError(Exception):
    """Raised when the input workbook has a mistake, e.g. a missing column or a typo.

    The message starts with the tab, so the user knows where to look.
    """


class NoScheduleFound(Exception):
    """Raised when no schedule can satisfy all the hard rules."""


# The children below are raised by the checks before solving (checks.py), when they find a
# clear cause. Code that catches NoScheduleFound also catches them.

class FixedShiftImpossible(NoScheduleFound):
    """A shift placed by hand on the Fixed tab can't be worked: the volunteer is not qualified
    for the post or not available then, the post is closed during (part of) it, or more
    people are fixed at a post than it needs.

    The message lists every such problem, with the fixed shift and the time range where it
    goes wrong.
    """


class NotEnoughQualified(NoScheduleFound):
    """A post needs more people at some time than there are qualified volunteers available.

    The message lists every such post and time range, with who is qualified and available,
    and separately who is qualified but not available then.
    """


class NotEnoughVolunteers(NoScheduleFound):
    """At some time all posts together need more people than there are volunteers available.

    The message lists every such time with the numbers needed and available.
    """


class NotEnoughHours(NoScheduleFound):
    """A post, or all posts together, need more hours than the volunteers can work.

    Per convention day or over the whole convention; what a volunteer can work is capped
    by their availability and their hour limits. The message says which kind it is and
    gives the hours needed and the hours the volunteers can work.
    """


class MealBreakDoesNotFit(NoScheduleFound):
    """A meal break doesn't fit: it is longer than its meal window, it leaves nobody room to
    work in the middle of a short window, or it leaves the qualified volunteers too little
    room to cover a post's demand inside the window.

    The message names the window and the length of the break, and what doesn't fit.
    """


class ForcedWorkBreaksARule(NoScheduleFound):
    """Work a volunteer can't avoid breaks a rule, e.g. the maximum work stretch, the meal
    break, being at two posts at once, or their hour limit.

    Forced work: a fixed shift, or a post that needs exactly as many people at a block as
    there are qualified and available volunteers, so all of them must work there then. The
    message names the volunteer, the post, when, and which rule is broken.
    """


class TimeLimitReached(Exception):
    """CP-SAT found no schedule within the time limit.

    Not a child of NoScheduleFound on purpose: after a timeout a schedule may still exist,
    the solver just didn't find one in time. The message names the limit.
    """


class NotATimeRange(ValueError):
    """A text that is not shaped like one time range "start-end" (see parse_time_range).

    A child of ValueError, so code that catches ValueError also catches it. Its own type lets
    a caller catch just this case and give its own message: parse_availability says the cell
    may also be "yes" or "no". Other mistakes in a range (an end before the start, a time
    that isn't valid) stay plain ValueErrors.
    """
