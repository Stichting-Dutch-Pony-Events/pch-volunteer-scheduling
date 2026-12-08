import pytest

from scheduler.model import (Settings, all_blocks, block_of, day_and_time_of, day_of,
                             end_time_of, is_meal_time)

RULES = Settings(days=("Friday", "Saturday", "Sunday"))

# Saturday lunch 12:00-13:00: blocks 120-123 (Saturday 06:00 = block 96, 12:00 = 96 + 24).
MEAL_RULES = Settings(days=("Friday", "Saturday", "Sunday"),
                      meal_windows=(("Saturday lunch", 120, 124),))


def test_first_day_at_six_is_block_0():
    """06:00 on the first convention day is block 0."""
    # Arrange
    settings = Settings()

    # Act
    block = block_of("Friday", "06:00", settings)

    # Assert
    assert block == 0


def test_daytime_is_counted_in_blocks_from_six():
    """13:30 is 7.5 hours after 06:00, so 30 blocks of 15 minutes."""
    # Arrange
    settings = Settings()

    # Act
    block = block_of("Friday", "13:30", settings)

    # Assert
    assert block == 30


def test_second_day_at_six_is_block_96():
    """06:00 on the second day comes right after the 96 blocks of the first day."""
    # Arrange
    settings = Settings()

    # Act
    block = block_of("Saturday", "06:00", settings)

    # Assert
    assert block == 96


def test_night_time_belongs_to_the_previous_day():
    """Saturday 01:00 is the Saturday night: 96 + 19 hours after 06:00 = 172."""
    # Arrange
    settings = Settings()

    # Act
    block = block_of("Saturday", "01:00", settings)

    # Assert
    assert block == 172


def test_days_come_from_the_settings():
    """With days starting on Saturday, Saturday 06:00 is block 0."""
    # Arrange
    settings = Settings(days=("Saturday", "Sunday"))

    # Act
    block = block_of("Saturday", "06:00", settings)

    # Assert
    assert block == 0


def test_day_and_time_of_turns_a_block_back_into_day_and_time():
    """Block 30 is Friday 13:30."""
    # Arrange
    settings = Settings()

    # Act
    day_and_time = day_and_time_of(30, settings)

    # Assert
    assert day_and_time == ("Friday", "13:30")


def test_day_and_time_of_shows_night_blocks_under_the_previous_day():
    """Block 172 is shown as Saturday 01:00, not Sunday 01:00."""
    # Arrange
    settings = Settings()

    # Act
    day_and_time = day_and_time_of(172, settings)

    # Assert
    assert day_and_time == ("Saturday", "01:00")


def test_day_of_gives_the_convention_day_of_a_block():
    """Block 172 (Saturday night 01:00) belongs to Saturday."""
    # Arrange
    settings = Settings()

    # Act
    day = day_of(172, settings)

    # Assert
    assert day == "Saturday"


def test_end_time_is_the_time_of_the_block_after_the_range():
    """A range that stops just before block 8 ends at 08:00, the time of block 8."""
    # Arrange
    # (Nothing to arrange: RULES at the top has three days)

    # Act
    result = end_time_of(block_after_last=8, settings=RULES)

    # Assert
    assert result == "08:00"


def test_range_to_the_very_end_of_the_convention_ends_at_06_00():
    """With three days, block_after_last 288 does not exist; the range ends at 06:00."""
    # Arrange
    # (Nothing to arrange: RULES at the top has three days)

    # Act
    result = end_time_of(block_after_last=288, settings=RULES)

    # Assert
    assert result == "06:00"


def test_unknown_day_raises_value_error():
    """A day that is not in the settings gives a clear error."""
    # Arrange
    settings = Settings()

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while block_of runs.)

    # Assert
    with pytest.raises(ValueError):
        block_of("Monday", "10:00", settings)


# parametrize runs this test once for every time in the list; pytest reports each one
# as its own test, named after the text in ids (e.g. "...[hour too high]").
@pytest.mark.parametrize(
    "invalid_time",
    ["25:00", "24:00", "-1:00", "13:75", "13:60", "12:11", "1330", "12:30:00", "ab:cd", ""],
    ids=["hour too high", "hour 24", "negative hour", "minutes too high", "minutes 60",
         "not on a 15 min step", "no colon", "two colons", "not numbers", "empty"])
def test_invalid_time_raises_value_error(invalid_time):
    """A time that is not a valid HH:MM on a 15-minute step gives a clear error."""
    # Arrange
    settings = Settings()

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while block_of runs.)

    # Assert
    with pytest.raises(ValueError):
        block_of("Friday", invalid_time, settings)


# With the default three days, blocks 0-287 exist. -1 would silently become the last day
# (Python's days[-1]); 288 is the first block after Sunday.
@pytest.mark.parametrize("block", [-1, 288], ids=["before the first day", "after the last day"])
def test_day_of_a_block_outside_the_convention_days_raises_value_error(block):
    """A block before the first day or after the last day gives a clear error."""
    # Arrange
    settings = Settings()

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while day_of runs.)

    # Assert
    with pytest.raises(ValueError):
        day_of(block, settings)


@pytest.mark.parametrize("block", [-1, 288], ids=["before the first day", "after the last day"])
def test_day_and_time_of_a_block_outside_the_convention_days_raises_value_error(block):
    """A block before the first day or after the last day gives a clear error."""
    # Arrange
    settings = Settings()

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while day_and_time_of runs.)

    # Assert
    with pytest.raises(ValueError):
        day_and_time_of(block, settings)


def test_all_blocks_covers_every_block_of_every_convention_day():
    """Three convention days of 96 blocks each give blocks 0 up to 287."""
    # Arrange
    settings = Settings(days=("Friday", "Saturday", "Sunday"))

    # Act
    blocks = all_blocks(settings)

    # Assert
    assert blocks == set(range(288))


def test_all_blocks_follows_the_days_in_the_settings():
    """With only Saturday and Sunday, there are 2 * 96 blocks: 0 up to 191."""
    # Arrange
    settings = Settings(days=("Saturday", "Sunday"))

    # Act
    blocks = all_blocks(settings)

    # Assert
    assert blocks == set(range(192))


# Meal time: is_meal_time(first_block, block_after_last, settings) says whether any block of
# a range (a row of a tab) is in a meal window. Most tests use MEAL_RULES (Saturday lunch
# 12:00-13:00 = blocks 120-123).

def test_no_meal_windows_is_never_meal_time():
    """Without meal windows, Saturday 12:00 is not meal time."""
    # Arrange
    # (Nothing to arrange: RULES has no meal windows.)

    # Act
    result = is_meal_time(120, 121, RULES)

    # Assert
    assert result is False


def test_block_inside_a_meal_window_is_meal_time():
    """Saturday 12:15, inside the lunch window, is meal time."""
    # Arrange
    # (Nothing to arrange: MEAL_RULES has the lunch window.)

    # Act
    result = is_meal_time(121, 122, MEAL_RULES)

    # Assert
    assert result is True


# 119 = 11:45, just before the window; 124 = 13:00, its end (not included, like range()).
@pytest.mark.parametrize("block", [119, 124], ids=["just before the start", "at the end"])
def test_block_outside_a_meal_window_is_not_meal_time(block: int):
    """A block just before the lunch window or at its (excluded) end is not meal time."""
    # Arrange
    # (Nothing to arrange: MEAL_RULES has the lunch window.)

    # Act
    result = is_meal_time(block, block + 1, MEAL_RULES)

    # Assert
    assert result is False


# 118-120 = 11:30-12:00 runs into the window with its last block (120); 123-125 = 12:45-13:15
# starts in it with its first block (123).
@pytest.mark.parametrize("first_block, block_after_last", [(118, 121), (123, 126)],
                         ids=["runs into the start", "runs past the end"])
def test_range_partly_in_a_meal_window_is_meal_time(first_block: int, block_after_last: int):
    """A range with only some of its blocks in the lunch window is meal time."""
    # Arrange
    # (Nothing to arrange: MEAL_RULES has the lunch window.)

    # Act
    result = is_meal_time(first_block, block_after_last, MEAL_RULES)

    # Assert
    assert result is True


def test_same_time_on_another_day_is_not_meal_time():
    """Sunday 12:00 is not meal time when only Saturday has a lunch window."""
    # Arrange
    # Sunday 06:00 = block 192, so Sunday 12:00 = 192 + 24 = 216.
    sunday_noon = 216

    # Act
    result = is_meal_time(sunday_noon, sunday_noon + 1, MEAL_RULES)

    # Assert
    assert result is False


def test_block_in_any_of_several_meal_windows_is_meal_time():
    """With a lunch and a dinner window, a block in the second one (dinner) is meal time."""
    # Arrange
    # Saturday dinner 18:00-19:00 = blocks 144-147.
    settings = Settings(days=("Friday", "Saturday", "Sunday"),
                        meal_windows=(("Saturday lunch", 120, 124),
                                      ("Saturday dinner", 144, 148)))

    # Act
    result = is_meal_time(145, 146, settings)

    # Assert
    assert result is True
