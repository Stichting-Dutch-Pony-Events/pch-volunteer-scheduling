"""Layout helpers shared by the output tabs (column widths, later maybe more).

Plain functions without openpyxl, so they can be tested without writing a file.
"""


def column_width(texts: list[str], minimum: int, maximum: int, padding: int) -> float:
    """The width of a column that holds these texts.

    The length of the longest text plus padding, but never less than minimum and never
    more than maximum. No texts at all gives the minimum. No defaults: each sheet passes
    its own widths (e.g. the Individual schedules tab: MIN_COLUMN_WIDTH,
    MAX_COLUMN_WIDTH, COLUMN_PADDING).
    """
    if minimum < 0:
        raise ValueError(f"minimum ({minimum}) may not be negative.")
    if maximum < 0:
        raise ValueError(f"maximum ({minimum}) may not be negative.")
    if padding < 0:
        raise ValueError(f"padding ({minimum}) may not be negative.")

    if maximum < minimum:
        raise ValueError(f"maximum ({maximum}) is smaller than minimum ({minimum})")

    longest = max((len(text) for text in texts), default=0)

    return min(max(longest + padding, minimum), maximum)
