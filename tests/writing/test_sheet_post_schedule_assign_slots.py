from scheduler.model import Schedule
from scheduler.writing.sheet_post_schedule import assign_slots


def _works(name: str, post: str, first_block: int, block_after_last: int) -> set[tuple]:
    """The assignments for one volunteer at one post, from first_block up to block_after_last.

    Uses the same convention as range(): block_after_last itself is not included.
    Example: _works("Mock Mane", "Tickets", 0, 4) is Mock Mane at Tickets in blocks 0-3.
    """
    assignments = set()
    for block in range(first_block, block_after_last):
        assignments.add((name, post, block))
    return assignments


def test_one_volunteer_gets_slot_1():
    """A single volunteer at a post sits in slot 1 for every block they work."""
    # Arrange
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 4))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Mock Mane"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_newcomers_in_the_same_block_get_slots_in_name_order():
    """Two volunteers who start together get slots 1 and 2 in name order."""
    # Arrange
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 4)
                        | _works("Testy Hooves", "Tickets", 0, 4))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Mock Mane"
        expected_result[("Tickets", 2, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_volunteer_keeps_their_slot_for_the_whole_shift():
    """Someone who keeps working at a post stays in the same slot, whoever comes and goes."""
    # Arrange
    # Mock Mane works blocks 0-7; next to them Testy Hooves (0-3) is followed by Dummy Dash
    # (4-7), who takes over slot 2.
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 8)
                        | _works("Testy Hooves", "Tickets", 0, 4)
                        | _works("Dummy Dash", "Tickets", 4, 8))

    expected_result = {}
    for block in range(0, 8):
        expected_result[("Tickets", 1, block)] = "Mock Mane"
    for block in range(0, 4):
        expected_result[("Tickets", 2, block)] = "Testy Hooves"
    for block in range(4, 8):
        expected_result[("Tickets", 2, block)] = "Dummy Dash"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_stayer_moves_down_to_the_free_slot_when_the_post_needs_fewer_people():
    """When the post needs fewer people, a stayer above the new number moves down."""
    # Arrange
    # Tickets needs 3 in blocks 0-3, then 2. Mock Mane (slot 2) leaves after block 3,
    # Testy Hooves (slot 3) stays: from block 4 on Testy Hooves is in slot 2, so slot 3
    # (no longer needed, light grey on the tab) is empty. Before the drop Testy Hooves
    # stays in slot 3 (no moving back in time).
    schedule = Schedule(assignments=_works("Dummy Dash", "Tickets", 0, 8)
                        | _works("Mock Mane", "Tickets", 0, 4)
                        | _works("Testy Hooves", "Tickets", 0, 8))

    expected_result = {}
    for block in range(0, 8):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
    for block in range(0, 4):
        expected_result[("Tickets", 2, block)] = "Mock Mane"
        expected_result[("Tickets", 3, block)] = "Testy Hooves"
    for block in range(4, 8):
        expected_result[("Tickets", 2, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_stayers_within_the_new_number_keep_their_slots():
    """When the post needs fewer people, stayers already within the new number don't move."""
    # Arrange
    # Tickets needs 3 in blocks 0-3, then 2. Testy Hooves (slot 3) leaves after block 3;
    # Dummy Dash (slot 1) and Mock Mane (slot 2) stay where they are.
    schedule = Schedule(assignments=_works("Dummy Dash", "Tickets", 0, 8)
                        | _works("Mock Mane", "Tickets", 0, 8)
                        | _works("Testy Hooves", "Tickets", 0, 4))

    expected_result = {}
    for block in range(0, 8):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
        expected_result[("Tickets", 2, block)] = "Mock Mane"
    for block in range(0, 4):
        expected_result[("Tickets", 3, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_stayers_that_move_down_keep_their_order():
    """Several stayers that move down keep their order: the lower slot moves to the lower."""
    # Arrange
    # Tickets needs 4 in blocks 0-3, then 2. Dummy Dash (slot 1) and Mock Mane (slot 2)
    # leave after block 3; from block 4 on Sample Sparkle (slot 3) is in slot 1 and Testy
    # Hooves (slot 4) in slot 2.
    schedule = Schedule(assignments=_works("Dummy Dash", "Tickets", 0, 4)
                        | _works("Mock Mane", "Tickets", 0, 4)
                        | _works("Sample Sparkle", "Tickets", 0, 8)
                        | _works("Testy Hooves", "Tickets", 0, 8))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
        expected_result[("Tickets", 2, block)] = "Mock Mane"
        expected_result[("Tickets", 3, block)] = "Sample Sparkle"
        expected_result[("Tickets", 4, block)] = "Testy Hooves"
    for block in range(4, 8):
        expected_result[("Tickets", 1, block)] = "Sample Sparkle"
        expected_result[("Tickets", 2, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_stayers_move_down_before_newcomers_get_a_slot():
    """At a drop, the stayers move down first; a newcomer then gets the lowest slot left."""
    # Arrange
    # Tickets needs 3 in blocks 0-3, then 2. Dummy Dash (slot 1) and Mock Mane (slot 2)
    # leave after block 3, Testy Hooves (slot 3) stays and Placeholder Pip starts in block
    # 4: Testy Hooves moves to slot 1, Placeholder Pip gets slot 2.
    schedule = Schedule(assignments=_works("Dummy Dash", "Tickets", 0, 4)
                        | _works("Mock Mane", "Tickets", 0, 4)
                        | _works("Testy Hooves", "Tickets", 0, 8)
                        | _works("Placeholder Pip", "Tickets", 4, 8))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
        expected_result[("Tickets", 2, block)] = "Mock Mane"
        expected_result[("Tickets", 3, block)] = "Testy Hooves"
    for block in range(4, 8):
        expected_result[("Tickets", 1, block)] = "Testy Hooves"
        expected_result[("Tickets", 2, block)] = "Placeholder Pip"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_newcomer_gets_the_lowest_free_slot():
    """A volunteer who starts while others are working gets the lowest free slot."""
    # Arrange
    # Mock Mane (slot 1) leaves after block 3; Dummy Dash starts in block 4 and fills the
    # gap in slot 1, while Testy Hooves stays in slot 2.
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 4)
                        | _works("Testy Hooves", "Tickets", 0, 8)
                        | _works("Dummy Dash", "Tickets", 4, 8))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Mock Mane"
    for block in range(4, 8):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
    for block in range(0, 8):
        expected_result[("Tickets", 2, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_each_post_has_its_own_slots():
    """Slots are counted per post: two volunteers at two posts are both in slot 1."""
    # Arrange
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 4)
                        | _works("Testy Hooves", "Infobooth", 0, 4))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Mock Mane"
        expected_result[("Infobooth", 1, block)] = "Testy Hooves"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_switching_post_makes_the_volunteer_a_newcomer_at_the_new_post():
    """After switching post, a volunteer gets a slot at the new post like any newcomer."""
    # Arrange
    # Mock Mane works Tickets in blocks 0-3 in slot 2 (next to Dummy Dash in slot 1), then
    # Infobooth in 4-7 (one work stretch): at Infobooth Mock Mane is new and gets slot 1.
    # Tickets closes when both leave, so nobody stays behind (see the tests of a drop).
    schedule = Schedule(assignments=_works("Dummy Dash", "Tickets", 0, 4)
                        | _works("Mock Mane", "Tickets", 0, 4)
                        | _works("Mock Mane", "Infobooth", 4, 8))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
        expected_result[("Tickets", 2, block)] = "Mock Mane"
    for block in range(4, 8):
        expected_result[("Infobooth", 1, block)] = "Mock Mane"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_after_a_break_a_volunteer_is_a_newcomer_again():
    """Coming back after a break counts as new, so the slot can differ from before."""
    # Arrange
    # Mock Mane works blocks 0-3, has a break in 4-5 and comes back in 6-9. By then
    # Dummy Dash has taken slot 1 and Testy Hooves still has slot 2, so Mock Mane gets 3.
    # All three work until block 9, so nobody stays behind after a drop.
    schedule = Schedule(assignments=_works("Mock Mane", "Tickets", 0, 4)
                        | _works("Mock Mane", "Tickets", 6, 10)
                        | _works("Testy Hooves", "Tickets", 0, 10)
                        | _works("Dummy Dash", "Tickets", 4, 10))

    expected_result = {}
    for block in range(0, 4):
        expected_result[("Tickets", 1, block)] = "Mock Mane"
    for block in range(4, 10):
        expected_result[("Tickets", 1, block)] = "Dummy Dash"
    for block in range(0, 10):
        expected_result[("Tickets", 2, block)] = "Testy Hooves"
    for block in range(6, 10):
        expected_result[("Tickets", 3, block)] = "Mock Mane"

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == expected_result


def test_empty_schedule_gives_no_slots():
    """A schedule without assignments gives an empty result."""
    # Arrange
    schedule = Schedule(assignments=set())

    # Act
    result = assign_slots(schedule)

    # Assert
    assert result == {}
