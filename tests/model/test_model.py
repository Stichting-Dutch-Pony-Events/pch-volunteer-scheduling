import pytest

from scheduler.model import (LIKE_TO_ATTEND, REALLY_WANT, Event, Post, Problem, Schedule,
                             Settings, Volunteer, runs_of_consecutive_blocks)


@pytest.mark.parametrize("setting, expected",
                         [("min_stretch_minutes", 60),
                          ("max_stretch_minutes", 180),
                          ("min_break_minutes", 30),
                          ("min_break_breakfast_minutes", 30),
                          ("min_break_lunch_minutes", 30),
                          ("min_break_dinner_minutes", 30),
                          ("preferred_max_stretch_minutes", 120)])
def test_default_settings_match_the_agreed_rules(setting: str, expected: int):
    """The defaults are the rules agreed with the volunteer manager.

    If this fails, a default was changed: check that this was intended.
    """
    # Arrange
    # (nothing to arrange: we look at a fresh Settings with all defaults)

    # Act
    default_settings = Settings()

    # Assert
    assert getattr(default_settings, setting) == expected


@pytest.mark.parametrize("weight, expected",
                         [("weight_skill_score_3", 0),
                          ("weight_skill_score_2", 2),
                          ("weight_skill_score_1", 6),
                          ("weight_off_round_time", 10),
                          ("weight_work_stretch", 20),
                          ("weight_over_preferred_stretch", 6),
                          ("weight_over_fair_share", 20),
                          ("weight_miss_really_want", 100),
                          ("weight_miss_like_to_attend", 20)])
def test_default_weights_match_the_workbook(weight: str, expected: int):
    """The default weights are the ones written in the workbooks."""
    # Arrange
    # (nothing to arrange: we look at a fresh Settings with all defaults)

    # Act
    default_settings = Settings()

    # Assert
    assert getattr(default_settings, weight) == expected


def test_settings_have_no_meal_windows_unless_given():
    """Without meal windows given, Settings has none (an empty tuple)."""
    # Arrange
    # (nothing to arrange: we look at a fresh Settings with all defaults)

    # Act
    settings = Settings()

    # Assert
    assert settings.meal_windows == ()


def test_unknown_soft_rule_name_raises_value_error():
    """A name in Settings.soft_rules that is not a soft rule raises ValueError."""
    # Arrange
    # (nothing to arrange: the misspelled name is given straight to Settings)

    # Act
    # (Act and Assert are in the same expression)

    # Assert
    with pytest.raises(ValueError, match="skil_score.*Known:"):
        Settings(soft_rules=frozenset({"skil_score"}))


def test_volunteer_has_no_hour_limits_unless_given():
    """A Volunteer made without hour limits has none (None = no limit)."""
    # Arrange
    # (nothing to arrange: we make a Volunteer without the two limit fields)

    # Act
    volunteer = Volunteer(name="Mock Mane", skills={"Tickets": 1}, available_blocks={0})

    # Assert
    assert (volunteer.max_minutes_per_day, volunteer.max_minutes_total) == (None, None)


def test_volunteer_has_no_team_unless_given():
    """A Volunteer made without a team has team "" (none)."""
    # Arrange
    # (Nothing to arrange: default volunteer call will be checked)

    # Act
    volunteer = Volunteer(name="Mock Mane", skills={}, available_blocks=set())

    # Assert
    assert volunteer.team == ""


def test_post_has_no_group_or_colour_unless_given():
    """A Post made with only a name has group "" and colour "" (no colour, white)."""
    # Arrange
    # (Nothing to arrange: default post call will be checked)

    # Act
    post = Post(name="Tickets")

    # Assert
    assert post.group == ""
    assert post.colour == ""


def test_problem_has_no_team_colours_unless_given():
    """A Problem made without team colours has an empty dict, its own for each Problem."""
    # Arrange
    # (nothing to arrange: we make two Problems without the team_colours field)

    # Act
    first = Problem(volunteers=[], posts=[], demand={})
    second = Problem(volunteers=[], posts=[], demand={})

    # Assert
    assert first.team_colours == {}
    assert first.team_colours is not second.team_colours   # not one shared dict


def test_wish_levels_are_1_for_like_to_attend_and_2_for_really_want():
    """The two wish levels are the numbers 1 and 2, so REALLY_WANT is the higher one."""
    # Arrange
    # (Nothing to arrange: the constants are checked as they are)

    # Act
    # (Nothing to act on: the constants are read in the assert)

    # Assert
    assert LIKE_TO_ATTEND == 1
    assert REALLY_WANT == 2


def test_event_has_no_room_unless_given():
    """An Event made without a room has room "" (not given)."""
    # Arrange
    # (Nothing to arrange: the default is checked)

    # Act
    event = Event(code="OPN", name="Opening ceremony", first_block=36, block_after_last=40)

    # Assert
    assert event.room == ""


def test_volunteer_has_no_wishes_unless_given():
    """A Volunteer made without wishes has an empty dict, its own for each Volunteer."""
    # Arrange
    # (Nothing to arrange: we make two Volunteers without the wishes field)

    # Act
    first = Volunteer(name="Mock Mane", skills={}, available_blocks=set())
    second = Volunteer(name="Testy Hooves", skills={}, available_blocks=set())

    # Assert
    assert first.wishes == {}
    assert first.wishes is not second.wishes   # not one shared dict


def test_problem_has_no_events_unless_given():
    """A Problem made without events has an empty list, its own for each Problem."""
    # Arrange
    # (Nothing to arrange: we make two Problems without the events field)

    # Act
    first = Problem(volunteers=[], posts=[], demand={})
    second = Problem(volunteers=[], posts=[], demand={})

    # Assert
    assert first.events == []
    assert first.events is not second.events   # not one shared list


def test_problem_has_no_fixed_shifts_unless_given():
    """A Problem made without fixed shifts has an empty list, its own for each Problem."""
    # Arrange
    # (Nothing to arrange: we make two Problems without the fixed_shifts field)

    # Act
    first = Problem(volunteers=[], posts=[], demand={})
    second = Problem(volunteers=[], posts=[], demand={})

    # Assert
    assert first.fixed_shifts == []
    assert first.fixed_shifts is not second.fixed_shifts   # not one shared list


def test_schedule_made_by_hand_is_not_proven_optimal_and_has_no_penalty():
    """A Schedule made without the solver's information: not proven optimal, no penalties."""
    # Arrange
    # (No arrange needed)

    # Act
    schedule = Schedule(assignments=set())

    # Assert
    assert schedule.proven_optimal is False
    assert schedule.penalty is None
    assert schedule.lowest_possible_penalty is None


def test_schedule_made_by_hand_has_no_search_progress():
    """A Schedule made without the solver has no search progress (an empty list)."""
    # Arrange
    # (No arrange needed)

    # Act
    schedule = Schedule(assignments=set())

    # Assert
    assert schedule.progress == []


def test_schedule_made_by_hand_has_no_penalty_per_rule():
    """A Schedule made without the solver has no penalty per rule (an empty dict)."""
    # Arrange
    # (No arrange needed)

    # Act
    schedule = Schedule(assignments=set())

    # Assert
    assert schedule.penalty_per_rule == {}


def test_consecutive_blocks_form_one_work_stretch():
    """Blocks 0-3 at one post form a single work stretch (0, 4)."""
    # Arrange
    assignments = set()
    for block in range(4):        # blocks 0-3: 1 hour at Tickets
        assignments.add(("Mock Mane", "Tickets", block))
    schedule = Schedule(assignments=assignments)

    # Act
    stretches = schedule.work_stretches_of("Mock Mane")

    # Assert
    assert stretches == [(0, 4)]


def test_a_gap_splits_work_into_two_stretches():
    """Blocks 0-3 and 6-9 with a gap in between form two work stretches."""
    # Arrange
    assignments = set()
    for block in range(4):        # blocks 0-3: 1 hour at Tickets
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(6, 10):    # blocks 6-9: after a 30 min gap, 1 hour at Tickets
        assignments.add(("Mock Mane", "Tickets", block))

    schedule = Schedule(assignments=assignments)

    # Act
    stretches = schedule.work_stretches_of("Mock Mane")

    # Assert
    assert stretches == [(0, 4), (6, 10)]


def test_switching_post_continues_the_same_stretch():
    """Moving straight from one post to another keeps it one work stretch."""
    # Arrange
    assignments = set()
    for block in range(4):        # blocks 0-3: 1 hour at Tickets
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(4, 7):     # blocks 4-6: straight on, 45 min at Infobooth
        assignments.add(("Mock Mane", "Infobooth", block))

    schedule = Schedule(assignments=assignments)

    # Act
    stretches = schedule.work_stretches_of("Mock Mane")

    # Assert
    assert stretches == [(0, 7)]


def test_volunteer_without_assignments_has_no_stretches():
    """A volunteer who is not scheduled at all has no work stretches."""
    # Arrange
    schedule = Schedule(assignments=set())

    # Act
    stretches = schedule.work_stretches_of("Mock Mane")

    # Assert
    assert stretches == []


def test_consecutive_blocks_at_one_post_form_one_shift():
    """Blocks 0-3 at Tickets form a single shift ("Tickets", 0, 4)."""
    # Arrange
    assignments = set()
    for block in range(0, 4):
        assignments.add(("Mock Mane", "Tickets", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 0, 4)]


def test_a_gap_splits_work_at_one_post_into_two_shifts():
    """Blocks 0-3 and 6-9 at Tickets, with a gap in between, form two shifts."""
    # Arrange
    assignments = set()
    # The * unpacks each range into one list: [0, 1, 2, 3, 6, 7, 8, 9]
    for block in [*range(0, 4), *range(6, 10)]:
        assignments.add(("Mock Mane", "Tickets", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 0, 4), ("Tickets", 6, 10)]


def test_switching_post_starts_a_new_shift():
    """Tickets 0-3 and straight on Infobooth 4-7 form two shifts, without a gap."""
    # Arrange
    assignments = set()
    for block in range(0, 4):
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(4, 8):
        assignments.add(("Mock Mane", "Infobooth", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 0, 4), ("Infobooth", 4, 8)]


def test_shifts_at_different_posts_are_in_time_order():
    """Tickets 0-3, Infobooth 4-7, Tickets 8-11 come out in that order, not grouped per post."""
    # Arrange
    assignments = set()
    # The * unpacks each range into one list: [0, 1, 2, 3, 8, 9, 10, 11]
    for block in [*range(0, 4), *range(8, 12)]:
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(4, 8):
        assignments.add(("Mock Mane", "Infobooth", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 0, 4), ("Infobooth", 4, 8), ("Tickets", 8, 12)]


def test_shifts_of_other_volunteers_are_left_out():
    """Only the asked volunteer's shifts come out, not those of someone else."""
    # Arrange
    assignments = set()
    for block in range(0, 4):
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(4, 8):
        assignments.add(("Testy Hooves", "Infobooth", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 0, 4)]


def test_volunteer_without_assignments_has_no_shifts():
    """A volunteer who is not scheduled at all has no shifts."""
    # Arrange
    assignments = set()
    for block in range(0, 4):
        assignments.add(("Mock Mane", "Tickets", block))
    for block in range(4, 8):
        assignments.add(("Mock Mane", "Infobooth", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Testy Hooves")

    # Assert
    assert shifts == []


def test_a_shift_continues_across_the_day_boundary():
    """Saturday night 05:30 to Sunday 06:30 (blocks 190-193) at one post is one shift."""
    # Arrange
    assignments = set()
    for block in range(190, 194):
        assignments.add(("Mock Mane", "Tickets", block))

    schedule = Schedule(assignments=assignments)

    # Act
    shifts = schedule.shifts_of("Mock Mane")

    # Assert
    assert shifts == [("Tickets", 190, 194)]


def test_unsorted_blocks_are_split_into_runs_in_time_order():
    """Blocks given in any order still come out as runs sorted by time."""
    # Arrange
    blocks = [6, 0, 5, 1]         # blocks 0-1 and 5-6, shuffled

    # Act
    runs = runs_of_consecutive_blocks(blocks)

    # Assert
    assert runs == [(0, 2), (5, 7)]


def test_duplicate_blocks_count_once():
    """A block given twice does not split a run or make it longer."""
    # Arrange
    blocks = [0, 1, 1, 2]         # block 1 appears twice

    # Act
    runs = runs_of_consecutive_blocks(blocks)

    # Assert
    assert runs == [(0, 3)]


def test_single_block_is_a_run_of_one():
    """A single block forms a run that ends one block later."""
    # Arrange
    blocks = [3]

    # Act
    runs = runs_of_consecutive_blocks(blocks)

    # Assert
    assert runs == [(3, 4)]
