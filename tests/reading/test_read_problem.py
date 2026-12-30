from pathlib import Path

import openpyxl
import pytest
from openpyxl.workbook.workbook import Workbook

from scheduler.errors import WorkbookError
from scheduler.model import (LIKE_TO_ATTEND, REALLY_WANT, Event, FixedShift, Post, Problem,
                             Settings, Volunteer)
from scheduler.reading.workbook import read_problem
from scheduler.solving.solver import solve

# The reader switches every soft rule on; update this when a soft rule is added.
ALL_SOFT_RULES = frozenset({"event_wishes", "fair_spread", "fewer_stretches",
                            "preferred_max_stretch", "round_times", "skill_score"})

# The made-up workbook in tests/data, used by the end-to-end tests.
TEST_WORKBOOK = Path(__file__).parent.parent / "data" / "test_input.xlsx"

# What _good_workbook() should give. Friday = blocks 0-95, Saturday = 96-191.
GOOD_PROBLEM = Problem(
    volunteers=[
        Volunteer(name="Mock Mane", skills={"Tickets": 3},
                  available_blocks=set(range(0, 96)),               # all of Friday
                  max_minutes_per_day=480, max_minutes_total=960,   # the defaults
                  team="Ticketing",
                  wishes={"OPN": REALLY_WANT, "DRW": LIKE_TO_ATTEND}),
        Volunteer(name="Testy Hooves", skills={"Tickets": 1, "Infobooth": 3},
                  available_blocks=set(range(112, 128)),      # Saturday 10:00-14:00
                  max_minutes_per_day=480, max_minutes_total=960,
                  team="Infobooth",
                  wishes={"DRW": REALLY_WANT}),
    ],
    posts=[Post(name="Tickets", group="Ticketing", colour="C9DAF8"),
           Post(name="Infobooth", group="Infobooth", colour="D9EAD3")],
    demand={("Tickets", 32): 1, ("Tickets", 33): 1,           # Friday 14:00-15:00
            ("Tickets", 34): 1, ("Tickets", 35): 1,
            ("Infobooth", 112): 1, ("Infobooth", 113): 1,     # Saturday 10:00-11:00
            ("Infobooth", 114): 1, ("Infobooth", 115): 1},
    settings=Settings(min_stretch_minutes=60, max_stretch_minutes=180,
                      min_break_minutes=30, days=("Friday", "Saturday"),
                      default_max_minutes_per_day=480, default_max_minutes_total=960,
                      soft_rules=ALL_SOFT_RULES),
    team_colours={"Ticketing": "C9DAF8", "Infobooth": ""},
    events=[Event(code="OPN", name="Opening ceremony", first_block=36,       # Friday 15:00
                  block_after_last=40, room="Mane Hall"),
            Event(code="DRW", name="Drawing workshop", first_block=114,      # Saturday 10:30
                  block_after_last=118, room="Workshop")],
    fixed_shifts=[FixedShift(volunteer_name="Mock Mane", post="Tickets",      # Friday 14:00
                             first_block=32, block_after_last=36)])


def _add_sheet(workbook: Workbook, title: str, rows: list[tuple]) -> None:
    """Add a tab with this title to the workbook: the first row is the header."""
    sheet = workbook.create_sheet(title)
    for row in rows:
        sheet.append(row)


def _good_workbook() -> Workbook:
    """A small, complete and correct input workbook in memory (see GOOD_PROBLEM)."""
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)   # a new workbook starts with a tab "Sheet"
    _add_sheet(workbook, "Settings", [
        ("Setting", "Value"),
        ("Workbook format version", 5),
        ("Time step", 15),
        ("Day boundary", "06:00"),
        ("Days", "Friday, Saturday"),
        ("Minimum work stretch", 60),
        ("Maximum work stretch", 180),
        ("Minimum break", 30),
        ("Default maximum hours per day", 8),
        ("Default maximum hours total", 16)])
    _add_sheet(workbook, "Volunteers", [
        ("Nickname", "Team", "Friday", "Saturday", "Max hours per day", "Max hours total"),
        ("Mock Mane", "Ticketing", "yes", "no"),        # empty limits: the defaults
        ("Testy Hooves", "Infobooth", "no", "10:00-14:00")])
    _add_sheet(workbook, "Teams", [
        ("Team", "Colour"),
        ("Ticketing", "C9DAF8"),
        ("Infobooth", "")])                             # a team without a colour
    _add_sheet(workbook, "Posts", [
        ("Post", "Group", "Colour"),
        ("Tickets", "Ticketing", "C9DAF8"),
        ("Infobooth", "Infobooth", "D9EAD3")])
    _add_sheet(workbook, "Skills", [
        ("Nickname", "Team", "Tickets", "Infobooth"),
        ("Mock Mane", "Ticketing", 3, None),
        ("Testy Hooves", "Infobooth", 1, 3)])
    _add_sheet(workbook, "Events", [
        ("Code", "Name in form", "Room", "Day", "Start", "End"),
        ("OPN", "Opening ceremony", "Mane Hall", "Friday", "15:00", "16:00"),
        ("DRW", "Drawing workshop", "Workshop", "Saturday", "10:30", "11:30")])
    _add_sheet(workbook, "Wishes", [
        ("Nickname", "Event code", "Level"),
        ("Mock Mane", "OPN", "Really"),
        ("Mock Mane", "DRW", "Like"),
        ("Testy Hooves", "DRW", "Really")])
    _add_sheet(workbook, "Demand", [
        ("Day", "Time", "Tickets", "Infobooth"),
        ("Friday", "14:00", 1, None),
        ("Friday", "14:15", 1, None),
        ("Friday", "14:30", 1, None),
        ("Friday", "14:45", 1, None),
        ("Saturday", "10:00", None, 1),
        ("Saturday", "10:15", None, 1),
        ("Saturday", "10:30", None, 1),
        ("Saturday", "10:45", None, 1)])
    _add_sheet(workbook, "Fixed", [
        ("Nickname", "Post", "Day", "Start", "End", "Notes"),
        ("Mock Mane", "Tickets", "Friday", "14:00", "15:00", "Agreed in advance")])
    return workbook


def _save(workbook: Workbook, folder: Path, file_name: str = "input.xlsx") -> Path:
    """Save the workbook in folder (a test's tmp_path) and return the path of the file."""
    path = folder / file_name
    workbook.save(path)
    return path


def test_good_workbook_gives_the_matching_problem(tmp_path):
    """Volunteers get their skills and availability, together with posts, demand, settings."""
    # Arrange
    path = _save(_good_workbook(), tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    assert problem == GOOD_PROBLEM


def test_known_tabs_the_scheduler_does_not_use_yet_are_accepted(tmp_path):
    """The real workbook also has a ReadMe tab: it is no problem."""
    # Arrange
    workbook = _good_workbook()
    for title in ["ReadMe"]:
        workbook.create_sheet(title)
    path = _save(workbook, tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    assert problem == GOOD_PROBLEM


def test_unknown_tab_raises_workbook_error(tmp_path):
    """A tab the scheduler doesn't know, e.g. a typo or a scratch tab, is an error naming it."""
    # Arrange
    workbook = _good_workbook()
    workbook.create_sheet("Sheet2")
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Sheet2"):
        read_problem(path)


def test_file_that_is_not_xlsx_raises_workbook_error(tmp_path):
    """Only .xlsx files can be read; anything else says to save the workbook as .xlsx."""
    # Arrange
    path = _save(_good_workbook(), tmp_path, file_name="input.ods")

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="xlsx"):
        read_problem(path)


def test_file_that_does_not_exist_raises_workbook_error(tmp_path):
    """A path to a file that isn't there is an error naming the file."""
    # Arrange
    path = tmp_path / "input.xlsx"   # never saved

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="input.xlsx"):
        read_problem(path)


def test_file_that_is_not_a_real_workbook_raises_workbook_error(tmp_path):
    """A damaged file, or another file renamed to .xlsx, is an error naming the file."""
    # Arrange
    path = tmp_path / "input.xlsx"
    path.write_bytes(b"this is not a workbook")

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="input.xlsx"):
        read_problem(path)


@pytest.mark.parametrize("tab", ["Settings", "Volunteers", "Teams", "Posts", "Skills",
                                 "Events", "Demand", "Wishes", "Fixed"])
def test_missing_tab_raises_workbook_error(tmp_path, tab):
    """Each required tab must be there; a missing one is an error naming it."""
    # Arrange
    workbook = _good_workbook()
    workbook.remove(workbook[tab])
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match=tab):
        read_problem(path)


def test_volunteer_without_a_skills_row_raises_workbook_error(tmp_path):
    """Every volunteer needs a row on the Skills tab."""
    # Arrange
    workbook = _good_workbook()
    workbook["Skills"].delete_rows(3)   # row 3 is Testy Hooves
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Skills.*Testy Hooves"):
        read_problem(path)


def test_name_on_skills_that_is_not_a_volunteer_raises_workbook_error(tmp_path):
    """A row on the Skills tab for someone who is not on the Volunteers tab is an error."""
    # Arrange
    workbook = _good_workbook()
    workbook["Skills"].append(("Dummy Dash", "Ticketing", 2, None))
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Dummy Dash"):
        read_problem(path)


def test_skills_column_that_is_not_a_post_raises_workbook_error(tmp_path):
    """A Skills column whose header is not on the Posts tab (e.g. a typo) is an error."""
    # Arrange
    workbook = _good_workbook()
    workbook["Skills"]["D1"] = "Infobooht"   # column D is Infobooth
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Skills.*Infobooht"):
        read_problem(path)


def test_post_without_a_skills_column_raises_workbook_error(tmp_path):
    """Every post on the Posts tab needs a column on the Skills tab."""
    # Arrange
    workbook = _good_workbook()
    workbook["Skills"].delete_cols(4)   # column 4 (D) is Infobooth
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Skills.*Infobooth"):
        read_problem(path)


def test_demand_column_that_is_not_a_post_raises_workbook_error(tmp_path):
    """A Demand column whose header is not on the Posts tab (e.g. a typo) is an error."""
    # Arrange
    workbook = _good_workbook()
    workbook["Demand"]["D1"] = "Infobooht"   # column D is Infobooth
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Demand.*Infobooht"):
        read_problem(path)


def test_post_without_a_demand_column_raises_workbook_error(tmp_path):
    """Every post on the Posts tab needs a column on the Demand tab."""
    # Arrange
    workbook = _good_workbook()
    workbook["Demand"].delete_cols(4)   # column 4 (D) is Infobooth
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Demand.*Infobooth"):
        read_problem(path)


def test_the_test_workbook_can_be_read():
    """The made-up workbook in tests/data reads without errors (spot checks)."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    assert len(problem.volunteers) == 5
    post_names = []                  # only the names matter here, not group or colour
    for post in problem.posts:
        post_names.append(post.name)
    assert post_names == ["Tickets", "Infobooth", "Security - Downstairs"]
    assert problem.settings.days == ("Friday", "Saturday", "Sunday")


def test_the_test_workbook_has_meal_windows():
    """The meal rows of the test workbook are read; its empty Friday dinner gives no window."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    assert problem.settings.meal_windows == (("Saturday lunch", 120, 128),
                                             ("Saturday dinner", 144, 148),
                                             ("Sunday lunch", 216, 224))


def test_the_test_workbook_gives_a_schedule():
    """From workbook to schedule: the whole chain runs and the solver finds a schedule."""
    # Arrange
    problem = read_problem(TEST_WORKBOOK)

    # Act
    schedule = solve(problem)

    # Assert
    assert len(schedule.assignments) > 0


def test_read_problem_gives_each_volunteer_their_hour_limits():
    """In the test workbook, Testy Hooves has their own limits (4 per day, none in total)."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    volunteers = {}
    for volunteer in problem.volunteers:
        volunteers[volunteer.name] = volunteer
    assert volunteers["Testy Hooves"].max_minutes_per_day == 240    # 4 hours
    assert volunteers["Testy Hooves"].max_minutes_total is None     # "none" = no limit
    assert volunteers["Mock Mane"].max_minutes_per_day == 480       # empty: the defaults
    assert volunteers["Mock Mane"].max_minutes_total == 960         # (8 and 16 hours)


def test_groups_colours_and_teams_are_read_from_the_test_workbook():
    """In the test workbook Tickets has group Ticketing and colour C9DAF8; Mock Mane is in
    team Ticketing."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    posts = {}
    for post in problem.posts:
        posts[post.name] = post
    volunteers = {}
    for volunteer in problem.volunteers:
        volunteers[volunteer.name] = volunteer

    assert posts["Tickets"].group == "Ticketing"
    assert posts["Tickets"].colour == "C9DAF8"
    assert volunteers["Mock Mane"].team == "Ticketing"


def test_team_on_volunteers_that_is_not_on_teams_raises_workbook_error(tmp_path: Path):
    """A team on Volunteers that is not on the Teams tab (e.g. a typo) is an error naming
    the volunteer and the team."""
    # Arrange
    workbook = _good_workbook()
    workbook["Volunteers"].cell(row=3, column=2).value = "Infobooht"   # Testy Hooves, Team
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Testy Hooves.*Infobooht"):
        read_problem(path)


def test_volunteer_without_a_team_is_fine(tmp_path: Path):
    """An empty Team cell on Volunteers needs no row on the Teams tab."""
    # Arrange
    workbook = _good_workbook()
    workbook["Volunteers"].cell(row=2, column=2).value = None         # Mock Mane, Team
    path = _save(workbook, tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    volunteers = {}
    for volunteer in problem.volunteers:
        volunteers[volunteer.name] = volunteer
    assert volunteers["Mock Mane"].team == ""


def test_team_colours_are_read_from_the_test_workbook():
    """The test workbook's Teams tab gives every team its colour; Gopher has none ("")."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    assert problem.team_colours == {"Ticketing": "C9DAF8", "Infobooth": "D9EAD3",
                                    "Security": "F4CCCC", "Gopher": ""}


def test_wish_for_a_nickname_that_is_not_on_volunteers_raises_workbook_error(tmp_path: Path):
    """A wish for a nickname that is not on Volunteers is an error naming the Wishes tab and
    the nickname."""
    # Arrange
    workbook = _good_workbook()
    workbook["Wishes"].cell(row=2, column=1).value = "Mock Maen"      # a typo for Mock Mane
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Wishes.*Mock Maen"):
        read_problem(path)


def test_nickname_on_wishes_must_match_volunteers_exactly(tmp_path: Path):
    """Case counts: "mock mane" is not the volunteer "Mock Mane"."""
    # Arrange
    workbook = _good_workbook()
    workbook["Wishes"].cell(row=2, column=1).value = "mock mane"
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Wishes.*mock mane"):
        read_problem(path)


@pytest.mark.parametrize("code", ["XYZ", "opn"])
def test_wish_for_an_event_that_is_not_on_events_raises_workbook_error(
        tmp_path: Path, code: str):
    """A wish for an event code that is not on Events (a typo, or small letters) is an error
    naming the Wishes tab, the volunteer and the code."""
    # Arrange
    workbook = _good_workbook()
    workbook["Wishes"].cell(row=2, column=2).value = code             # Mock Mane's first wish
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match=f"Wishes.*Mock Mane.*{code}"):
        read_problem(path)


def test_volunteer_without_wishes_has_no_wishes(tmp_path: Path):
    """A volunteer who is not on the Wishes tab gets an empty dict of wishes."""
    # Arrange
    workbook = _good_workbook()
    workbook["Wishes"].delete_rows(2, 3)                              # remove all three wishes
    path = _save(workbook, tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    for volunteer in problem.volunteers:
        assert volunteer.wishes == {}


def test_events_and_wishes_tabs_with_only_a_header_are_fine(tmp_path: Path):
    """A convention without events or wishes: both tabs hold only their header row."""
    # Arrange
    workbook = _good_workbook()
    workbook["Wishes"].delete_rows(2, 3)
    workbook["Events"].delete_rows(2, 2)
    path = _save(workbook, tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    assert problem.events == []


def test_events_and_wishes_are_read_from_the_test_workbook():
    """The test workbook's three events and three wishes (one per kind of level) arrive."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    codes = []
    for event in problem.events:
        codes.append(event.code)
    assert codes == ["OPN", "DRW", "MUS"]

    music_night = problem.events[2]
    assert music_night.first_block == 160        # Saturday 22:00
    assert music_night.block_after_last == 176   # Saturday 02:00 (the night)

    wishes = {}
    for volunteer in problem.volunteers:
        if volunteer.wishes != {}:
            wishes[volunteer.name] = volunteer.wishes
    assert wishes == {"Mock Mane": {"OPN": REALLY_WANT},
                      "Testy Hooves": {"DRW": LIKE_TO_ATTEND},
                      "Sample Sparkle": {"MUS": REALLY_WANT}}


def test_fixed_shift_for_a_nickname_that_is_not_on_volunteers_raises_workbook_error(
        tmp_path: Path):
    """A fixed shift for a nickname that is not on Volunteers is an error naming the Fixed tab
    and the nickname."""
    # Arrange
    workbook = _good_workbook()
    workbook["Fixed"].cell(row=2, column=1).value = "Mock Maen"       # a typo for Mock Mane
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Fixed.*Mock Maen"):
        read_problem(path)


def test_nickname_on_fixed_must_match_volunteers_exactly(tmp_path: Path):
    """Case counts: "mock mane" on the Fixed tab is not the volunteer "Mock Mane"."""
    # Arrange
    workbook = _good_workbook()
    workbook["Fixed"].cell(row=2, column=1).value = "mock mane"
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Fixed.*mock mane"):
        read_problem(path)


def test_fixed_shift_at_a_post_that_is_not_on_posts_raises_workbook_error(tmp_path: Path):
    """A fixed shift at a post that is not on Posts is an error naming the Fixed tab, the
    volunteer and the post."""
    # Arrange
    workbook = _good_workbook()
    workbook["Fixed"].cell(row=2, column=2).value = "Tickts"          # a typo for Tickets
    path = _save(workbook, tmp_path)

    # Act
    # (Act and Assert are combined, pytest.raises checks the exception while the call runs.)

    # Assert
    with pytest.raises(WorkbookError, match="Fixed.*Mock Mane.*Tickts"):
        read_problem(path)


def test_fixed_tab_with_only_a_header_is_fine(tmp_path: Path):
    """A convention without fixed shifts: the Fixed tab holds only its header row."""
    # Arrange
    workbook = _good_workbook()
    workbook["Fixed"].delete_rows(2, 1)                               # remove the one shift
    path = _save(workbook, tmp_path)

    # Act
    problem = read_problem(path)

    # Assert
    assert problem.fixed_shifts == []


def test_fixed_shifts_are_read_from_the_test_workbook():
    """The test workbook's two fixed shifts arrive: Mock Mane at Tickets on Friday
    14:00-15:00, Placeholder Pip at Infobooth on Saturday 10:00-11:00."""
    # Arrange
    # (Nothing to arrange: the test workbook is TEST_WORKBOOK.)

    # Act
    problem = read_problem(TEST_WORKBOOK)

    # Assert
    # Friday 14:00 = block 32; Saturday 10:00 = 96 + 16 = block 112.
    assert problem.fixed_shifts == [FixedShift(volunteer_name="Mock Mane", post="Tickets",
                                               first_block=32, block_after_last=36),
                                    FixedShift(volunteer_name="Placeholder Pip",
                                               post="Infobooth", first_block=112,
                                               block_after_last=116)]
