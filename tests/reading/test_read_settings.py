from datetime import time

import openpyxl
import pytest
from openpyxl.worksheet.worksheet import Worksheet

from scheduler.errors import WorkbookError
from scheduler.model import Settings
from scheduler.reading.settings import read_settings


HEADER = ("Setting", "Value", "Unit", "Meaning")

# A complete, correct Settings tab. The values differ from the defaults in model.py, so a
# test can't pass by accident through those defaults.
GOOD_ROWS = [
    ("Workbook format version", 5),
    ("Time step", 15),
    ("Day boundary", "06:00"),
    ("Days", "Friday, Saturday"),
    ("Minimum work stretch", 45),
    ("Maximum work stretch", 150),
    ("Minimum break", 30),
    ("Breakfast break length", 15),
    ("Lunch break length", 45),
    ("Dinner break length", 60),
    ("Default maximum hours per day", 6),
    ("Default maximum hours total", 12),
    ("Weight: skill score 1", 5),
    ("Weight: skill score 2", 3),
    ("Weight: skill score 3", 1),
    ("Weight: start or end off the half hour", 7),
    ("Weight: work stretch", 19),
    ("Weight: work stretch longer than preferred", 5),
    ("Weight: work above fair share", 3),
    ("Weight: miss a REALLY-want event", 90),
    ("Weight: miss a like-to-attend event", 15),
    ("Preferred maximum work stretch", 105),
    ("Saturday lunch", "12:00-14:00"),
]

# The reader switches every soft rule on; update this when a soft rule is added.
ALL_SOFT_RULES = frozenset({"event_wishes", "fair_spread", "fewer_stretches",
                            "preferred_max_stretch", "round_times", "skill_score"})

# What GOOD_ROWS should give.
GOOD_SETTINGS = Settings(min_stretch_minutes=45, max_stretch_minutes=150,
                         min_break_minutes=30, days=("Friday", "Saturday"),
                         default_max_minutes_per_day=360, default_max_minutes_total=720,
                         preferred_max_stretch_minutes=105,
                         weight_skill_score_1=5, weight_skill_score_2=3, weight_skill_score_3=1,
                         weight_off_round_time=7, weight_work_stretch=19,
                         weight_over_preferred_stretch=5, weight_over_fair_share=3,
                         weight_miss_really_want=90, weight_miss_like_to_attend=15,
                         min_break_breakfast_minutes=15, min_break_lunch_minutes=45,
                         min_break_dinner_minutes=60,
                         meal_windows=(("Saturday lunch", 120, 128),),
                         soft_rules=ALL_SOFT_RULES)

# The settings that must be there with a value (missing or empty = error).
REQUIRED_SETTINGS = ["Workbook format version", "Time step", "Day boundary", "Days",
                     "Minimum work stretch", "Maximum work stretch", "Minimum break",
                     "Default maximum hours per day", "Default maximum hours total"]

# The optional settings: (row name, Settings field, default). Missing or empty = default.
# A new optional setting = one line here (plus its row in GOOD_ROWS and GOOD_SETTINGS).
OPTIONAL_SETTINGS = [("Weight: skill score 1", "weight_skill_score_1", 6),
                     ("Weight: skill score 2", "weight_skill_score_2", 2),
                     ("Weight: skill score 3", "weight_skill_score_3", 0),
                     ("Weight: start or end off the half hour", "weight_off_round_time", 10),
                     ("Weight: work stretch", "weight_work_stretch", 20),
                     ("Weight: work stretch longer than preferred",
                      "weight_over_preferred_stretch", 6),
                     ("Weight: work above fair share", "weight_over_fair_share", 20),
                     ("Weight: miss a REALLY-want event", "weight_miss_really_want", 100),
                     ("Weight: miss a like-to-attend event", "weight_miss_like_to_attend", 20),
                     ("Preferred maximum work stretch", "preferred_max_stretch_minutes", 120),
                     ("Breakfast break length", "min_break_breakfast_minutes", 30),
                     ("Lunch break length", "min_break_lunch_minutes", 30),
                     ("Dinner break length", "min_break_dinner_minutes", 30)]


def _settings_sheet(rows: list[tuple], header: tuple[str, ...] = HEADER) -> Worksheet:
    """A new in-memory sheet called Settings: the header in row 1, then one row per setting."""
    workbook = openpyxl.Workbook()
    sheet = workbook.active          # a new workbook always has one sheet
    sheet.title = "Settings"         # so the error messages can name the tab
    sheet.append(header)
    for row in rows:
        sheet.append(row)
    return sheet


def _rows_with(name: str, value: object, rows: list[tuple] = GOOD_ROWS) -> list[tuple]:
    """A copy of rows (default GOOD_ROWS) in which the setting with this name has another
    value. Pass the result back in as rows to change a second setting."""
    new_rows = []
    for setting, good_value in rows:
        if setting == name:
            new_rows.append((setting, value))
        else:
            new_rows.append((setting, good_value))
    return new_rows


def _rows_without(name: str, rows: list[tuple] = GOOD_ROWS) -> list[tuple]:
    """A copy of rows (default GOOD_ROWS) without the setting with this name."""
    new_rows = []
    for setting, good_value in rows:
        if setting != name:
            new_rows.append((setting, good_value))
    return new_rows


# --- Reading the tab ---

def test_settings_tab_is_read_into_settings():
    """A complete, correct Settings tab gives the matching Settings."""
    # Arrange
    sheet = _settings_sheet(GOOD_ROWS)

    # Act
    result = read_settings(sheet)

    # Assert
    assert result == GOOD_SETTINGS


def test_order_of_the_rows_does_not_matter():
    """The settings are found by name, wherever their row is."""
    # Arrange
    rows = list(reversed(GOOD_ROWS))   # a new list, last row first
    sheet = _settings_sheet(rows)

    # Act
    result = read_settings(sheet)

    # Assert
    assert result == GOOD_SETTINGS


def test_rows_without_a_setting_name_are_skipped():
    """An empty row between the settings is no problem."""
    # Arrange
    rows = GOOD_ROWS[0:2] + [(None, None)] + GOOD_ROWS[2:]   # slicing and + make a new list
    sheet = _settings_sheet(rows)

    # Act
    result = read_settings(sheet)

    # Assert
    assert result == GOOD_SETTINGS


def test_missing_value_column_raises_workbook_error():
    """A Settings tab without a Value column is an error."""
    # Arrange
    sheet = _settings_sheet(GOOD_ROWS, header=("Setting", "Amount", "Unit", "Meaning"))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Settings.*Value"):
        read_settings(sheet)


def test_the_same_setting_twice_raises_workbook_error():
    """Two rows with the same setting are an error: it is unclear which value is meant."""
    # Arrange
    rows = GOOD_ROWS + [("Minimum break", 30)]   # a second Minimum break row
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Minimum break"):
        read_settings(sheet)


# --- Setting names and presence ---

def test_known_settings_the_scheduler_does_not_use_yet_are_accepted():
    """A known setting the scheduler doesn't use yet is accepted (and ignored for now)."""
    # Arrange
    rows = GOOD_ROWS + [("Shift start step", 30)]   # + makes a new list
    sheet = _settings_sheet(rows)

    # Act
    result = read_settings(sheet)

    # Assert
    assert result == GOOD_SETTINGS


def test_unknown_setting_raises_workbook_error():
    """A setting name the scheduler doesn't know, e.g. a typo, is an error naming it."""
    # Arrange
    rows = GOOD_ROWS + [("Minimum brake", 30)]   # a typo of "Minimum break"
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Minimum brake"):
        read_settings(sheet)


@pytest.mark.parametrize("missing_setting", REQUIRED_SETTINGS)
def test_missing_setting_raises_workbook_error(missing_setting: str):
    """Leaving out a required setting is an error naming that setting."""
    # Arrange
    sheet = _settings_sheet(_rows_without(missing_setting))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match=missing_setting):
        read_settings(sheet)


@pytest.mark.parametrize("empty_setting", REQUIRED_SETTINGS)
def test_required_setting_with_an_empty_value_raises_workbook_error(empty_setting: str):
    """A required setting with an empty Value cell is an error naming that setting."""
    # Arrange
    rows = _rows_with(empty_setting, None)
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"Settings:.*{empty_setting}"):
        read_settings(sheet)


@pytest.mark.parametrize("missing_setting, field, default", OPTIONAL_SETTINGS)
def test_missing_optional_setting_gets_the_default(missing_setting: str, field: str,
                                                   default: int):
    """An optional setting that is left out gets its default."""
    # Arrange
    rows = _rows_without(missing_setting)
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert getattr(settings, field) == default


@pytest.mark.parametrize("empty_setting, field, default", OPTIONAL_SETTINGS)
def test_empty_optional_setting_gets_the_default(empty_setting: str, field: str, default: int):
    """An optional setting with an empty Value cell gets its default."""
    rows = _rows_with(empty_setting, None)
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert getattr(settings, field) == default


# --- Settings with one allowed value ---

def test_other_workbook_format_version_raises_workbook_error():
    """A workbook made for another layout (another format version) is an error."""
    # Arrange
    sheet = _settings_sheet(_rows_with("Workbook format version", 1))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Workbook format version"):
        read_settings(sheet)


def test_time_step_other_than_15_raises_workbook_error():
    """For now the scheduler only supports 15-minute blocks."""
    # Arrange
    sheet = _settings_sheet(_rows_with("Time step", 30))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Time step"):
        read_settings(sheet)


def test_day_boundary_other_than_06_00_raises_workbook_error():
    """For now the scheduler only supports convention days that start at 06:00."""
    # Arrange
    sheet = _settings_sheet(_rows_with("Day boundary", "05:00"))

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Day boundary"):
        read_settings(sheet)


def test_day_boundary_typed_as_an_excel_time_is_accepted():
    """A Day boundary typed into Excel as the time 06:00 counts the same as the text "06:00"."""
    # Arrange
    sheet = _settings_sheet(_rows_with("Day boundary", time(6, 0)))

    # Act
    result = read_settings(sheet)

    # Assert
    assert result == GOOD_SETTINGS


# --- Values ---
# What exactly is a valid value is tested in test_parse_values.py; this test checks
# that the reader uses the right parse function for each kind of setting and turns
# its ValueError into a WorkbookError naming the tab and the setting.

@pytest.mark.parametrize("setting, value", [
    ("Minimum break", "six"),
    ("Time step", "fifteen"),
    ("Days", "Friday, Friday"),
    ("Default maximum hours per day", "eight"),
    ("Weight: skill score 1", -1),
    ("Saturday lunch", "14:00-12:00"),
    ("Lunch break length", "20")],
    ids=["whole number", "setting with one allowed value", "days", "hour limit",
         "optional whole number", "meal window", "minutes"])
def test_invalid_value_raises_workbook_error_naming_the_setting(setting: str, value: object):
    """An invalid value of any kind raises WorkbookError starting with the tab and setting."""
    # Arrange
    rows = _rows_with(setting, value)
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"Settings,.*{setting}"):
        read_settings(sheet)


# --- Default hour limits ---

def test_default_hour_limits_are_read_in_minutes():
    """Default maximum hours per day 6 and total 12 become 360 and 720 minutes."""
    # Arrange
    sheet = _settings_sheet(GOOD_ROWS)

    # Act
    result = read_settings(sheet)

    # Assert
    assert result.default_max_minutes_per_day == 360
    assert result.default_max_minutes_total == 720


@pytest.mark.parametrize("setting, field", [
    ("Default maximum hours per day", "default_max_minutes_per_day"),
    ("Default maximum hours total", "default_max_minutes_total")])
def test_none_as_default_hour_limit_means_no_limit(setting, field):
    """A default hour limit of "none" means no limit (None)."""
    # Arrange
    rows = _rows_with(setting, "none")
    sheet = _settings_sheet(rows)

    # Act
    result = read_settings(sheet)

    # Assert
    assert getattr(result, field) is None


def test_default_daily_limit_over_24_hours_raises_workbook_error():
    """A default maximum of more than 24 hours per day is an error (probably a typo)."""
    # Arrange
    # Total "none", so the check "per day at most the total" can't be the one that fires.
    rows = _rows_with("Default maximum hours per day", 25)
    rows = _rows_with("Default maximum hours total", "none", rows=rows)
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Settings.*Default maximum hours per day.*24"):
        read_settings(sheet)


def test_default_total_limit_over_24_hours_per_day_raises_workbook_error():
    """A default total of more than 24 hours times the number of days is an error."""
    # Arrange
    # GOOD_ROWS has 2 days, so at most 48 hours: 49 is just over.
    rows = _rows_with("Default maximum hours total", 49)
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Settings.*Default maximum hours total.*48"):
        read_settings(sheet)


def test_default_daily_limit_above_the_default_total_raises_workbook_error():
    """A default per day higher than the default total is an error naming both settings."""
    # Arrange
    rows = _rows_with("Default maximum hours per day", 13)  # more than the total of 12
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    match = "Default maximum hours per day.*Default maximum hours total"
    with pytest.raises(WorkbookError, match=match):
        read_settings(sheet)


# --- Work stretch and break minutes ---
# All four must fit the 15-minute time step (a value off the grid would silently be rounded
# down by the rules); the work stretches must be at least 15 minutes, the minimum break may
# be 0 (no minimum). GOOD_ROWS: minimum 45, maximum 150, preferred maximum 105, break 30.

@pytest.mark.parametrize("setting", ["Minimum work stretch", "Maximum work stretch",
                                     "Preferred maximum work stretch", "Minimum break"])
def test_minutes_off_the_15_minute_grid_raise_workbook_error(setting: str):
    """Minutes that are not a multiple of 15 raise WorkbookError naming the setting."""
    # Arrange
    rows = _rows_with(setting, 50)  # between 45 and 60, so on the right side of every check
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match=f"Settings, {setting}.*multiple of 15 minutes"):
        read_settings(sheet)


@pytest.mark.parametrize("setting", ["Minimum work stretch", "Maximum work stretch",
                                     "Preferred maximum work stretch"])
def test_work_stretch_of_zero_minutes_raises_workbook_error(setting: str):
    """A work stretch setting of 0 minutes raises WorkbookError naming the setting."""
    # Arrange
    rows = _rows_with(setting, 0)
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError,
                       match=f"Settings, {setting}.*less than the minimum of 15"):
        read_settings(sheet)


def test_minimum_break_of_zero_is_allowed():
    """A minimum break of 0 minutes is read as 0 (no minimum break)."""
    # Arrange
    rows = _rows_with("Minimum break", 0)
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.min_break_minutes == 0


def test_minimum_work_stretch_above_the_maximum_raises_workbook_error():
    """A minimum work stretch longer than the maximum is an error naming both settings."""
    # Arrange
    rows = _rows_with("Minimum work stretch", 165)  # more than the maximum of 150
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Minimum work stretch.*Maximum work stretch"):
        read_settings(sheet)


def test_minimum_work_stretch_equal_to_the_maximum_is_fine():
    """A minimum work stretch as long as the maximum is allowed (the edge)."""
    # Arrange
    rows = _rows_with("Minimum work stretch", 150)  # the maximum is 150 too
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.min_stretch_minutes == 150


def test_preferred_maximum_above_the_maximum_work_stretch_raises_workbook_error():
    """A preferred maximum longer than the maximum work stretch is an error naming both."""
    # Arrange
    rows = _rows_with("Preferred maximum work stretch", 165)  # more than the maximum of 150
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError,
                       match="Preferred maximum work stretch.*Maximum work stretch"):
        read_settings(sheet)


def test_preferred_maximum_equal_to_the_maximum_work_stretch_is_fine():
    """A preferred maximum as long as the maximum work stretch is allowed (the edge)."""
    # Arrange
    rows = _rows_with("Preferred maximum work stretch", 150)  # the maximum is 150 too
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.preferred_max_stretch_minutes == 150


def test_missing_preferred_maximum_is_not_checked_against_the_maximum():
    """Without a Preferred maximum row its default is used, even above the maximum."""
    # Arrange
    # Maximum work stretch 90 and no preferred maximum: the default (120) is longer, but
    # nobody typed it, so it is no error (the penalty then simply never applies).
    rows = _rows_without("Preferred maximum work stretch")
    rows = _rows_with("Maximum work stretch", 90, rows)
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.preferred_max_stretch_minutes == 120


# --- Meal windows ---
# Optional rows "<day> breakfast", "<day> lunch" and "<day> dinner" (case sensitive), each a
# time range, read into Settings.meal_windows as (row name, first block, block after the
# last), in the order of the rows. GOOD_ROWS has the days Friday and Saturday and one meal
# row, "Saturday lunch"; the tests below replace it with the meal rows they need.
# Friday 18:00 = block 48, Saturday 06:00 = block 96, Saturday 12:00 = block 120.

def test_meal_rows_are_read_into_meal_windows():
    """Every meal row becomes a window: breakfast, lunch and dinner, on any of the days."""
    # Arrange
    rows = _rows_without("Saturday lunch") + [("Friday dinner", "18:00-19:00"),
                                              ("Saturday breakfast", "08:00-09:00"),
                                              ("Saturday lunch", "12:00-14:00")]
    sheet = _settings_sheet(rows)

    expected = (("Friday dinner", 48, 52),
                ("Saturday breakfast", 104, 108),
                ("Saturday lunch", 120, 128))

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.meal_windows == expected


def test_meal_windows_keep_the_order_of_the_rows():
    """The windows come in the order of their rows on the tab, not sorted by day or time."""
    # Arrange
    rows = _rows_without("Saturday lunch") + [("Saturday lunch", "12:00-14:00"),
                                              ("Friday dinner", "18:00-19:00")]
    sheet = _settings_sheet(rows)

    expected = (("Saturday lunch", 120, 128),
                ("Friday dinner", 48, 52))

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.meal_windows == expected


def test_without_meal_rows_there_are_no_meal_windows():
    """Meal rows are optional: without any, there are no meal windows."""
    # Arrange
    rows = _rows_without("Saturday lunch")
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.meal_windows == ()


def test_empty_meal_row_gives_no_window():
    """A meal row with an empty Value means no meal window for that meal."""
    # Arrange
    rows = _rows_with("Saturday lunch", None)     # None = an empty cell
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.meal_windows == ()


def test_meal_row_with_an_unknown_day_raises_workbook_error_naming_it():
    """A meal row whose day is not one of the Days (a typo) is an error naming the setting."""
    # Arrange
    rows = _rows_without("Saturday lunch") + [("Satruday lunch", "12:00-14:00")]
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match="Settings, Satruday lunch.*not one of the Days"):
        read_settings(sheet)


def test_meal_row_with_another_meal_is_an_unknown_setting():
    """Only breakfast, lunch and dinner are meals: "Saturday brunch" is an unknown setting."""
    # Arrange
    rows = GOOD_ROWS + [("Saturday brunch", "10:00-11:00")]
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match="unknown setting.*Saturday brunch"):
        read_settings(sheet)


def test_meal_name_is_case_sensitive():
    """Like every setting name, the meal is case sensitive: "Saturday Lunch" is unknown."""
    # Arrange
    rows = _rows_without("Saturday lunch") + [("Saturday Lunch", "12:00-14:00")]
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match="unknown setting.*Saturday Lunch"):
        read_settings(sheet)


@pytest.mark.parametrize("old_setting", ["Lunch window start", "Lunch window end",
                                         "Dinner window start", "Dinner window end"])
def test_old_meal_window_rows_are_unknown_settings(old_setting: str):
    """The meal window rows of workbook format version 4 are gone: now an unknown setting."""
    # Arrange
    rows = GOOD_ROWS + [(old_setting, "12:00")]
    sheet = _settings_sheet(rows)

    # Act
    # (Act and Assert in the same line)

    # Assert
    with pytest.raises(WorkbookError, match=f"unknown setting.*{old_setting}"):
        read_settings(sheet)


# --- Meal break lengths ---

def test_break_length_of_zero_means_no_break():
    """A break length of 0 is read as 0 (no meal break), not as the default."""
    # Arrange
    rows = _rows_with("Lunch break length", 0)
    sheet = _settings_sheet(rows)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.min_break_lunch_minutes == 0


# --- Soft rules ---

def test_every_soft_rule_is_switched_on():
    """The reader switches every soft rule on (a switch per rule in the workbook is later)."""
    # Arrange
    sheet = _settings_sheet(GOOD_ROWS)

    # Act
    settings = read_settings(sheet)

    # Assert
    assert settings.soft_rules == ALL_SOFT_RULES
