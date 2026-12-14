"""Tests of the functions that turn the text of one cell into a value (no sheets needed).

Whether a cell may be empty, and what an empty cell means, is up to the readers; those
rules are tested in test_read_settings.py and test_read_volunteers.py.
"""
import re

import pytest

from scheduler.errors import NotATimeRange
from scheduler.model import Settings
from scheduler.reading.cells import (parse_colour, parse_hour_limit, parse_minutes,
                                     parse_time_range, parse_whole_number)
from scheduler.reading.settings import parse_days

# The blocks depend on the days, so the tests pass them explicitly instead of relying on
# the defaults in model.py. Friday 14:00 = block 32, Saturday 01:00 (the night) = block 172.
RULES = Settings(min_stretch_minutes=60, max_stretch_minutes=180, min_break_minutes=30,
                 days=("Friday", "Saturday", "Sunday"))


# parse_whole_number

@pytest.mark.parametrize("text, minimum, expected", [("45", 0, 45), ("0", 0, 0), ("1", 1, 1)],
                         ids=["number", "zero at minimum 0", "one at minimum 1"])
def test_whole_number_text_is_read_as_a_number(text: str, minimum: int, expected: int):
    """A whole number of at least the minimum is read as that number."""
    # Arrange
    # (No arrangement required)

    # Act
    result = parse_whole_number("Test setting whole number", text, minimum)

    # Assert
    assert result == expected


@pytest.mark.parametrize("text", ["", "1.5", "six", "8h"],
                         ids=["empty", "decimal", "word", "unit"])
def test_text_that_is_not_a_whole_number_raises_value_error(text: str):
    """Text that is not a whole number raises ValueError naming the setting and the text."""
    # Arrange
    # (No arrangement required)

    # Act
    # (Act and assert on the same line)

    # Assert
    with pytest.raises(ValueError, match=f"Test setting whole number.*{re.escape(text)}"):
        parse_whole_number("Test setting whole number", text, 0)


@pytest.mark.parametrize("text, minimum", [("-1", 0), ("0", 1)],
                         ids=["negative at minimum 0", "zero at minimum 1"])
def test_whole_number_below_the_minimum_raises_value_error(text: str, minimum: int):
    """A whole number below the minimum raises ValueError naming the setting and the minimum."""
    # Arrange
    # (No arrangement required)

    # Act
    # (Act and assert on the same line)

    # Assert
    with pytest.raises(ValueError, match=f"Test setting whole number.*{text}.*minimum.*{minimum}"):
        parse_whole_number("Test setting whole number", text, minimum)


# parse_hour_limit

@pytest.mark.parametrize("text, max_hours, expected", [("8", 24, 480), ("24", 24, 1440)],
                         ids=["hours", "at the maximum"])
def test_hour_limit_is_read_in_minutes(text: str, max_hours: int, expected: int):
    """Whole hours from 1 up to the maximum are read as minutes."""
    # Arrange
    # (No arrangement required)

    # Act
    result = parse_hour_limit("Test setting hour limit", text, max_hours)

    # Assert
    assert result == expected


@pytest.mark.parametrize("text", ["none", "None", "NONE"],
                         ids=["lowercase", "capital", "all capitals"])
def test_none_means_no_hour_limit(text: str):
    """"none", in any case, gives None: no limit."""
    # Arrange
    # (No arrangement required)

    # Act
    result = parse_hour_limit("Test setting hour limit", text, 24)

    # Assert
    assert result is None


@pytest.mark.parametrize("text", ["", "7.5", "eight", "0", "-2", "25"],
                         ids=["empty", "decimal", "word", "zero", "negative", "above maximum"])
def test_invalid_hour_limit_raises_value_error(text: str):
    """An hour limit that is not a whole number from 1 up to the maximum raises ValueError."""
    # Arrange
    # (No arrangement required)

    # Act
    # (Act and assert on the same line)

    # Assert
    with pytest.raises(ValueError, match=f"Test setting hour limit.*{re.escape(text)}"):
        parse_hour_limit("Test setting hour limit", text, 24)


# parse_days

def test_days_are_split_on_commas_with_spaces_removed():
    """"Saturday ,Sunday" gives the days ("Saturday", "Sunday")."""
    # Arrange
    # (No arrangement required)

    # Act
    result = parse_days("Saturday ,Sunday")

    # Assert
    assert result == ("Saturday", "Sunday")


def test_the_same_day_twice_raises_value_error():
    """"Friday, Friday" raises ValueError naming the day."""
    # Arrange
    # (No arrangement required)

    # Act
    # (Act and assert on the same line)

    # Assert
    with pytest.raises(ValueError, match="Friday"):
        parse_days("Friday, Friday")


@pytest.mark.parametrize("text", ["Friday, , Saturday", "Friday, Saturday,"],
                         ids=["between commas", "comma at the end"])
def test_empty_day_name_raises_value_error(text: str):
    """An empty day name, between two commas or after the last one, raises ValueError."""
    # Arrange
    # (No arrangement required)

    # Act
    # (Act and assert on the same line)

    # Assert
    with pytest.raises(ValueError, match="empty"):
        parse_days(text)


# parse_colour

def test_colour_in_capitals_is_kept_as_it_is():
    """Six hex digits in capitals are returned unchanged."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_colour("Colour", "C9DAF8")

    # Assert
    assert result == "C9DAF8"


@pytest.mark.parametrize("text", ["c9daf8", "C9daF8"],
                         ids=["small letters", "mixed"])
def test_colour_in_small_letters_is_stored_in_capitals(text: str):
    """Hex digits in small letters (or mixed) are returned in capitals."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_colour("Colour", text)

    # Assert
    assert result == "C9DAF8"


@pytest.mark.parametrize("text", ["#C9DAF8", "#c9daf8"],
                         ids=["capitals", "small letters"])
def test_leading_hash_is_dropped(text: str):
    """One "#" in front of the hex digits is left out of the result."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_colour("Colour", text)

    # Assert
    assert result == "C9DAF8"


def test_empty_text_means_no_colour():
    """An empty text gives "" (no colour, white)."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_colour("Colour", "")

    # Assert
    assert result == ""


@pytest.mark.parametrize("text", ["C9DAF", "C9DAF8A", "FFC9DAF8", "G9DAF8", "##C9DAF8", "#",
                                  "C9 DAF8", "blue"],
                         ids=["5 digits", "7 digits", "8 digits (AARRGGBB)", "not hex",
                              "two hashes", "hash alone", "space inside", "colour name"])
def test_invalid_colour_raises_value_error(text: str):
    """Anything but empty or six hex digits (with at most one "#") raises ValueError."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert done in the same step)

    # Assert
    with pytest.raises(ValueError):
        parse_colour("Colour", text)


def test_invalid_colour_message_names_the_column_and_the_value():
    """The message of an invalid colour names the setting or column and the value."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert done in the same step)

    # Assert
    with pytest.raises(ValueError, match="Team colour.*blue"):
        parse_colour("Team colour", "blue")


# parse_time_range
# Saturday is the second day: block 96 = Saturday 06:00, 120 = 12:00, 128 = 14:00.

def test_time_range_gives_its_first_block_and_the_block_after_the_last():
    """Saturday "12:00-14:00" gives (120, 128): the end is not included."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_time_range(name="Test", text="12:00-14:00",
                              day="Saturday", settings=RULES)

    # Assert
    assert result == (120, 128)


def test_time_range_past_midnight_belongs_to_its_convention_day():
    """Saturday "23:00-01:00" gives (164, 172): Saturday night, not Saturday morning."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_time_range(name="Test", text="23:00-01:00",
                              day="Saturday", settings=RULES)

    # Assert
    assert result == (164, 172)


def test_time_range_ending_at_06_00_runs_to_the_end_of_the_day():
    """Saturday "22:00-06:00" gives (160, 192): an end of 06:00 is the end of the day."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_time_range(name="Test", text="22:00-06:00",
                              day="Saturday", settings=RULES)

    # Assert
    assert result == (160, 192)


def test_time_range_from_06_00_to_06_00_is_the_whole_day():
    """Saturday "06:00-06:00" gives (96, 192), the whole convention day."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_time_range(name="Test", text="06:00-06:00",
                              day="Saturday", settings=RULES)

    # Assert
    assert result == (96, 192)


def test_spaces_around_the_times_are_ignored():
    """Saturday " 12:00 - 14:00 " gives (120, 128), the same as without spaces."""
    # Arrange
    # (No arrangement is needed)

    # Act
    result = parse_time_range(name="Test", text=" 12:00 - 14:00 ",
                              day="Saturday", settings=RULES)

    # Assert
    assert result == (120, 128)


@pytest.mark.parametrize("text", ["", "yes", "12:00", "12:00-14:00-16:00", "14:00-12:00",
                                  "12:00-12:00", "12:10-14:00", "noon-14:00"],
                         ids=["empty", "yes", "one_time", "two_ranges", "end_before_start",
                              "empty_range", "off_the_grid", "not_a_time"])
def test_invalid_time_range_raises_value_error(text: str):
    """Text that is not one valid range on the 15-minute grid raises ValueError."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(ValueError):
        parse_time_range(name="Test", text=text, day="Saturday", settings=RULES)


def test_unknown_day_raises_value_error():
    """A day that is not one of the convention days (e.g. "Satruday") raises ValueError."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(ValueError):
        parse_time_range(name="Test", text="12:00-13:00", day="Satruday", settings=RULES)


def test_invalid_time_range_message_names_the_setting_and_the_value():
    """The message names the setting and the text, e.g. "Saturday lunch" and "14:00-12:00"."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(ValueError, match="Saturday lunch.*14:00-12:00"):
        parse_time_range(name="Saturday lunch", text="14:00-12:00", day="Saturday", settings=RULES)


# The shape of a range: a text that isn't shaped like "start-end" raises NotATimeRange (a
# kind of ValueError), so parse_availability can catch just that case and give its own
# message; the other mistakes stay plain ValueErrors.

@pytest.mark.parametrize("text", ["", "yes", "12:00", "12:00-14:00-16:00"],
                         ids=["empty", "yes", "one_time", "two_ranges"])
def test_text_not_shaped_like_a_range_raises_not_a_time_range(text: str):
    """Text without exactly one "-" between two parts raises NotATimeRange."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(NotATimeRange):
        parse_time_range(name="Test", text=text, day="Saturday", settings=RULES)


def test_range_with_its_end_before_its_start_raises_a_plain_value_error():
    """"14:00-12:00" is shaped like a range, so its error is a ValueError, not NotATimeRange."""
    # Arrange
    # (No arrangement is needed)

    # Act
    # pytest.raises(...) as raised keeps the exception, so the Assert can look at its type.
    with pytest.raises(ValueError) as raised:
        parse_time_range(name="Test", text="14:00-12:00", day="Saturday", settings=RULES)

    # Assert
    assert not isinstance(raised.value, NotATimeRange)


def test_not_a_time_range_is_a_kind_of_value_error():
    """NotATimeRange is a child of ValueError, so code that catches ValueError catches it too."""
    # Arrange
    # (No arrangement is needed)

    # Act
    is_value_error = issubclass(NotATimeRange, ValueError)

    # Assert
    assert is_value_error


# parse_minutes

@pytest.mark.parametrize("text, expected", [("0", 0), ("15", 15), ("30", 30), ("90", 90)])
def test_minutes_on_the_grid_are_read(text: str, expected: int):
    """Minutes that are a multiple of 15 (0 included) are read as that number."""
    # Arrange
    # (No further arranging is needed)

    # Act
    result = parse_minutes("Lunch break length", text, 0)

    # Assert
    assert result == expected


@pytest.mark.parametrize("text", ["20", "10", "50"])
def test_minutes_off_the_grid_raise_value_error(text: str):
    """Minutes that are not a multiple of 15 raise ValueError."""
    # Arrange
    # (No further arranging is needed)

    # Act
    # (Act and Assert are on the same line)

    # Assert
    with pytest.raises(ValueError):
        parse_minutes("Lunch break length", text, 0)


@pytest.mark.parametrize("text", ["half an hour", "-15", "15.5", ""],
                         ids=["words", "below the minimum", "decimal", "empty"])
def test_minutes_below_minimum_or_not_a_whole_number_raise_value_error(text: str):
    """Minutes below the minimum or not a whole number raise ValueError, like any number."""
    # Arrange
    # (No further arranging is needed)

    # Act
    # (Act and Assert are on the same line)

    # Assert
    with pytest.raises(ValueError):
        parse_minutes("Lunch break length", text, 0)


def test_minutes_off_the_grid_message_names_the_setting_and_says_15():
    """The message names the setting, the value and the time step of 15 minutes."""
    # Arrange
    # (No further arranging is needed)

    # Act
    # (Act and Assert are on the same line)

    # Assert
    with pytest.raises(ValueError, match="Lunch break length.*20.*15"):
        parse_minutes("Lunch break length", "20", 0)
