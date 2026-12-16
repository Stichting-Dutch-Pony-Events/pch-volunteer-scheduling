"""A short summary of a schedule: hours, fairness, event wishes, stretches, post switches.

summary_lines gives the lines; the command line prints them after a run and the Summary
tab of the output shows them too. Plain text, no openpyxl, so it is easy to test.
"""
from scheduler.model import Problem, Schedule


def summary_lines(problem: Problem, schedule: Schedule) -> list[str]:
    """The summary of this schedule, one line per subject, always in the same order.

    1. volunteers and hours of work in total; 2. hours per volunteer (lowest, highest,
    average; volunteers without work count as 0); 3. fair share (fair_share_targets): how
    many are within an hour of their share, how many more than an hour above or below, and
    who is furthest off; 4. who got no shift at all; 5. hours worked during wished events
    (a block in two wished events counts once, at the highest level); 6. work stretches
    (how many, shortest, longest, average, how many of exactly the minimum, how many longer
    than the preferred maximum); 7. post switches inside a work stretch.
    """
    raise NotImplementedError
